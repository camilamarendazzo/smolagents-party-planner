"""List the agent types and predefined scenarios the web demo can run, as JSON."""

import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

# Make the project's modules importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scenarios import AGENT_TYPES, scenarios_for  # noqa: E402


def _catalog() -> dict:
    return {
        key: {
            "label": label,
            "scenarios": [
                {"id": sid, "group": group, "description": s.description, "prompt": s.prompt}
                for sid, (group, s) in scenarios_for(key).items()
            ],
        }
        for key, label in AGENT_TYPES.items()
    }


class handler(BaseHTTPRequestHandler):  # noqa: N801 (name required by Vercel)
    def do_GET(self):
        body = json.dumps(_catalog()).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
