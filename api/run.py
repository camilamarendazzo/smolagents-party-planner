"""Run a predefined scenario and stream every agent step as plain text.

Usage: /api/run?agent=code|tool|multi&scenario=<id from /api/scenarios>
"""

import queue
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

# Make the project's packages importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from openai import RateLimitError  # noqa: E402
from smolagents import ActionStep, CodeAgent, FinalAnswerStep, LogLevel  # noqa: E402
from smolagents import ToolCall, ToolCallingAgent  # noqa: E402

from agents import build_agent, build_manager  # noqa: E402
from models import build_model  # noqa: E402
from scenarios import AGENT_TYPES, scenarios_for  # noqa: E402

AGENT_CLASSES = {"code": CodeAgent, "tool": ToolCallingAgent}
BUSY = "The demo is busy (free-tier rate limit reached). Please try again in a minute."
DONE = object()


def _short(text, limit: int = 300) -> str:
    text = str(text).strip()
    return text if len(text) <= limit else text[:limit] + " ..."


def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(f"{prefix}{line}" for line in text.splitlines())


def _call(call: ToolCall) -> str:
    """The code a CodeAgent runs, or the tool a ToolCallingAgent calls."""
    if call.name == "python_interpreter":
        return _indent(str(call.arguments))
    return f"    {call.name}({call.arguments})"


def _result(step: ActionStep) -> str:
    """What a finished step returned, or why it failed (final answers are shown apart)."""
    if step.error:
        return _indent(f"error: {_short(step.error, 200)}") + "\n"
    if step.is_final_answer or not step.observations:
        return ""
    return _indent("→ " + _short(step.observations), "      ")[2:] + "\n"


def _is_rate_limit(exc: BaseException | None) -> bool:
    while exc is not None:  # smolagents wraps provider errors in its own exceptions
        if isinstance(exc, RateLimitError):
            return True
        exc = exc.__cause__
    return False


def _run(agent_key: str, prompt: str, lines: queue.Queue) -> None:
    """Run the agent; helpers report through callbacks, the top agent through its stream."""
    try:
        model = build_model()
        if agent_key == "multi":
            agent = build_manager(model)
        else:
            agent = build_agent(AGENT_CLASSES[agent_key], model)
        helpers = list(agent.managed_agents.values())
        for each in [agent, *helpers]:
            each.logger.level = LogLevel.OFF  # The page shows its own output
        for helper in helpers:
            # smolagents calls step callbacks as callback(step, agent=<the agent>)
            helper.step_callbacks.register(
                ActionStep,
                lambda step, agent: lines.put(
                    f"[{agent.name}] step {step.step_number}\n"
                    + "".join(_call(c) + "\n" for c in step.tool_calls or [])
                    + _result(step)
                ),
            )
        name = "manager" if helpers else "agent"
        for event in agent.run(prompt, stream=True):
            if isinstance(event, ToolCall):  # Shown before it runs
                lines.put(f"[{name}] step {agent.step_number}\n{_call(event)}\n")
            elif isinstance(event, ActionStep):
                lines.put(_result(event))
            elif isinstance(event, FinalAnswerStep):
                lines.put(f"\nFINAL ANSWER:\n{event.output}\n")
    except Exception as exc:  # Report failures to the page instead of crashing
        lines.put(f"\n{BUSY if _is_rate_limit(exc) else f'Run failed: {_short(exc)}'}\n")
    finally:
        lines.put(DONE)


class handler(BaseHTTPRequestHandler):  # noqa: N801 (name required by Vercel)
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
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        lines: queue.Queue = queue.Queue()
        prompt = entry[1].prompt
        threading.Thread(target=_run, args=(agent_key, prompt, lines), daemon=True).start()
        self._write(f"Task: {prompt}\n\n")
        while (line := lines.get()) is not DONE:
            self._write(line)

    def _write(self, text: str) -> None:
        if text:
            self.wfile.write(text.encode())
            self.wfile.flush()
