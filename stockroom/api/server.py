"""StockRoom's HTTP API: JSON routes under /api, static files for the dashboard elsewhere.

Standard library only. Every route names the lowest role allowed to call it, and the
role check happens here, on the server, before the handler runs.
"""
import json
import re
import sqlite3
import threading
from dataclasses import dataclass
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

ROLES = {"staff": 1, "manager": 2}


@dataclass
class Route:
    method: str
    pattern: str
    handler: Callable
    role: str | None  # None means public; "staff" or "manager" otherwise


def make_handler(conn: sqlite3.Connection, routes: list[Route], static_dir: Path | None):
    lock = threading.Lock()  # one sqlite connection, serialized

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=str(static_dir or "."), **kw)

        def log_message(self, *args):  # keep test output quiet
            pass

        def _send(self, status: int, body) -> None:
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _user(self) -> tuple[str, str] | None:
            token = self.headers.get("Authorization", "").removeprefix("Bearer ").strip()
            with lock:
                row = conn.execute("SELECT name, role FROM users WHERE token = ?", (token,)).fetchone()
            return row

        def _dispatch(self, method: str) -> bool:
            path = self.path.split("?")[0]
            for r in routes:
                m = re.fullmatch(r.pattern, path)
                if r.method != method or not m:
                    continue
                user = self._user()
                if r.role and (user is None or ROLES[user[1]] < ROLES[r.role]):
                    self._send(401 if user is None else 403, {"error": f"requires role {r.role}"})
                    return True
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}") if length else {}
                try:
                    with lock:
                        status, out = r.handler(conn, user, m, body)
                except (sqlite3.Error, KeyError, ValueError) as e:
                    status, out = 500, {"error": f"{type(e).__name__}: {e}"}
                self._send(status, out)
                return True
            return False

        def do_GET(self):
            if not self._dispatch("GET"):
                if self.path.startswith("/api/"):
                    self._send(404, {"error": "no such route"})
                else:
                    super().do_GET()

        def do_POST(self):
            if not self._dispatch("POST"):
                self._send(404, {"error": "no such route"})

    return Handler


def serve(conn, routes, static_dir=None, port=0) -> ThreadingHTTPServer:
    """Start the server on a background thread and return it; port 0 picks a free port."""
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(conn, routes, static_dir))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
