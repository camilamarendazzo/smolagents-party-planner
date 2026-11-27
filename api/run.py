"""Run a predefined scenario and stream its Thought → Action → Observation steps.

Usage: /api/run?agent=code|tool|multi&scenario=<id from /api/scenarios>
Response: one JSON event per line, e.g. {"type": "thought", "agent": "manager", ...}
"""

import json
import queue
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

# Make the project's packages importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openai import RateLimitError
from smolagents import (
    ActionStep,
    CodeAgent,
    FinalAnswerStep,
    LogLevel,
    ToolCall,
    ToolCallingAgent,
)

from agents import build_agent, build_manager
from models import build_model
from scenarios import AGENT_TYPES, scenarios_for

AGENT_CLASSES = {"code": CodeAgent, "tool": ToolCallingAgent}
BUSY = "The demo has reached its free usage limit for now. Please try again later."
DONE = object()


class Stream:
    """Turns agent steps into JSON events on a queue read by the HTTP handler."""

    def __init__(self) -> None:
        self.events: queue.Queue = queue.Queue()

    def emit(self, type_: str, agent: str = "", **data) -> None:
        self.events.put(json.dumps({"type": type_, "agent": agent, **data}, default=str))

    def thought(self, agent: str, model_output: str | None) -> None:
        # CodeAgent replies "Thought: ... <code>...</code>"; ToolCallingAgent only calls
        text = (model_output or "").split("<code>")[0].split("```")[0]
        self.emit("thought", agent, text=text.strip().removeprefix("Thought:").strip())

    def action(self, agent: str, call: ToolCall) -> None:
        if call.name == "python_interpreter":
            self.emit("action", agent, kind="code", text=str(call.arguments))
        else:
            self.emit("action", agent, kind="tool", tool=call.name, args=call.arguments)

    def observation(self, agent: str, step: ActionStep) -> None:
        if step.error:
            self.emit("error", agent, text=_public_error(step.error))
        elif not step.is_final_answer and step.observations:
            self.emit("observation", agent, text=_clean(step.observations))

    def full_step(self, agent: str, step: ActionStep) -> None:
        """A helper's step, reported once it has finished."""
        self.emit("step", agent, number=step.step_number)
        self.thought(agent, step.model_output)
        for call in step.tool_calls or []:
            self.action(agent, call)
        self.observation(agent, step)


def _short(text, limit: int = 600) -> str:
    text = str(text).strip()
    return text if len(text) <= limit else text[:limit] + " ..."


def _clean(observation: str) -> str:
    """Keep what the code printed or the tool returned, without smolagents' labels."""
    logs, _, last = observation.partition("Last output from code snippet:")
    logs, last = logs.removeprefix("Execution logs:").strip(), last.strip()
    logs = re.sub(r"Here is the final answer from your managed agent '\w+':\n", "", logs)
    if last and last != "None" and last not in logs:
        logs = f"{logs}\nReturned: {last}".strip()
    return _short(logs)


def _announce_starts(helpers: list, stream: Stream) -> None:
    """Emit a 'delegate' event the moment the manager calls a helper agent."""
    for helper in helpers:

        def run_and_announce(task, *args, _helper=helper, _run=helper.run, **kwargs):
            # The task arrives wrapped in the report template: keep the part between ---
            parts = task.split("---")
            stream.emit("delegate", _helper.name, task=(parts[1] if len(parts) > 2 else task).strip())
            return _run(task, *args, **kwargs)

        helper.run = run_and_announce


def _public_error(error) -> str:
    """Error text safe to show visitors: no raw provider messages or account ids."""
    text = str(error)
    if "Error code: 429" in text:
        return "The model's free-tier rate limit was reached during this step."
    return _short(re.sub(r"org_\w+", "org_***", text), 400)


def _is_rate_limit(exc: BaseException | None) -> bool:
    while exc is not None:  # smolagents wraps provider errors in its own exceptions
        if isinstance(exc, RateLimitError):
            return True
        exc = exc.__cause__
    return False


def _capture_replies(model) -> list[str]:
    """Remember the model's latest reply, to show a step's Thought before it runs."""
    latest = [""]
    generate = model.generate

    def generate_and_remember(*args, **kwargs):
        message = generate(*args, **kwargs)
        latest[0] = message.content or ""
        return message

    model.generate = generate_and_remember
    return latest


def _run(agent_key: str, prompt: str, stream: Stream) -> None:
    """Helpers report finished steps via callbacks; the top agent streams live."""
    try:
        model = build_model()
        latest_reply = _capture_replies(model)
        if agent_key == "multi":
            agent = build_manager(model)
        else:
            agent = build_agent(AGENT_CLASSES[agent_key], model)
        helpers = list(agent.managed_agents.values())
        for each in [agent, *helpers]:
            each.logger.level = LogLevel.OFF  # The page shows its own output
        _announce_starts(helpers, stream)
        for helper in helpers:
            # smolagents calls step callbacks as callback(step, agent=<the agent>)
            helper.step_callbacks.register(
                ActionStep, lambda step, agent: stream.full_step(agent.name, step)
            )
        name, shown_step = ("manager" if helpers else "agent"), 0
        for event in agent.run(prompt, stream=True):
            if isinstance(event, ToolCall):  # Shown before the action runs
                if agent.step_number != shown_step:
                    shown_step = agent.step_number
                    stream.emit("step", name, number=shown_step)
                    stream.thought(name, latest_reply[0])
                stream.action(name, event)
            elif isinstance(event, ActionStep):
                stream.observation(name, event)
            elif isinstance(event, FinalAnswerStep):
                stream.emit("final", name, text=str(event.output))
    except Exception as exc:  # noqa: BLE001 (any failure is reported to the page)
        stream.emit("fatal", text=BUSY if _is_rate_limit(exc) else _public_error(exc))
    finally:
        stream.events.put(DONE)


class handler(BaseHTTPRequestHandler):  # Vercel requires this exact name
    def do_GET(self):
        params = parse_qs(urlparse(self.path).query)
        agent_key = params.get("agent", [""])[0]
        scenario_id = params.get("scenario", [""])[0]
        valid = agent_key in AGENT_TYPES
        entry = scenarios_for(agent_key).get(scenario_id) if valid else None
        if entry is None:
            self.send_error(400, "Unknown agent or scenario")
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        stream, prompt = Stream(), entry[1].prompt
        stream.emit("task", text=prompt)
        threading.Thread(target=_run, args=(agent_key, prompt, stream), daemon=True).start()
        while (event := stream.events.get()) is not DONE:
            self.wfile.write(f"{event}\n".encode())
            self.wfile.flush()
