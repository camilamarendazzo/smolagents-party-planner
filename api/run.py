"""Phase 1 prototype: run one fixed multi-agent scenario and stream every step."""

import queue
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path

# Make the project's packages (agents, tools, models...) importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from smolagents import ActionStep  # noqa: E402

from agents import build_manager  # noqa: E402
from models import build_model  # noqa: E402
from scenarios import MULTI_AGENT_SCENARIOS  # noqa: E402

SCENARIO = MULTI_AGENT_SCENARIOS[1]  # Guests and playlist size: short, no web search
DONE = object()


def _describe(step: ActionStep, agent) -> str:
    """One console-style block per step: who acted, and what it did."""
    lines = [f"[{agent.name or 'manager'}] step {step.step_number}"]
    for call in step.tool_calls or []:
        if call.name == "python_interpreter":
            lines += [f"    {line}" for line in str(call.arguments).splitlines()]
        else:
            lines.append(f"    tool {call.name}: {call.arguments}")
    if step.error:
        lines.append(f"    error: {str(step.error)[:200]}")
    return "\n".join(lines) + "\n"


def _run(lines: queue.Queue) -> None:
    """Run the scenario, pushing each step's description to the queue."""
    try:
        manager = build_manager(build_model())
        for agent in [manager, *manager.managed_agents.values()]:
            agent.step_callbacks.register(
                ActionStep, lambda step, agent=agent: lines.put(_describe(step, agent))
            )
        answer = manager.run(SCENARIO.prompt)
        lines.put(f"\nFINAL ANSWER:\n{answer}\n")
    except Exception as exc:  # Report any failure to the page instead of crashing
        lines.put(f"\nRun failed: {type(exc).__name__}: {exc}\n")
    finally:
        lines.put(DONE)


class handler(BaseHTTPRequestHandler):  # noqa: N801 (name required by Vercel)
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        lines: queue.Queue = queue.Queue()
        threading.Thread(target=_run, args=(lines,), daemon=True).start()
        self._write(f"Task: {SCENARIO.prompt}\n\n")
        while (line := lines.get()) is not DONE:
            self._write(line)

    def _write(self, text: str) -> None:
        self.wfile.write(text.encode())
        self.wfile.flush()
