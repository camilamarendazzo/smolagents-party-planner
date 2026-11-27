"""Phase 1 check: does Vercel stream a plain Python function's output live?"""

import time
from http.server import BaseHTTPRequestHandler


class handler(BaseHTTPRequestHandler):  # noqa: N801 (name required by Vercel)
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        for second in range(1, 11):
            self.wfile.write(f"tick {second}/10\n".encode())
            self.wfile.flush()
            time.sleep(1)
