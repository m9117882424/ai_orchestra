"""Start the loopback-only pilot with python3 -m pilot.web. Telegram is optional."""
import argparse
import json
import os
import sqlite3
import threading
import time
import webbrowser
from collections import deque
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from uuid import UUID

from demo.check import DATA, MANIFEST_SHA256, read_verified
from .console import Console, SESSION_TIME
from .telegram import Telegram
from .executor import Executor

ASSETS = Path(__file__).parent / "assets"
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/app.css": ("app.css", "text/css")}
MAX_BODY = 8192


class LocalServer(ThreadingHTTPServer):
    def __init__(self, db, port=0, codex_for=None):
        self.console = Console(db)
        self.telegram = Telegram(self.console)
        self.executor = Executor(self.console, codex_for)
        self.logins = deque()
        self.lock = threading.Lock()
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = f"http://{self.host}"
        self.cookie_name = f"orchestra_{self.server_port}"

    def serve_forever(self, poll_interval=0.5):
        self.executor.launch()
        super().serve_forever(poll_interval)

    def server_close(self):
        self.telegram.close()
        self.executor.close()
        super().server_close()

    def permit_attempt(self):
        with self.lock:
            now = time.monotonic()
            while self.logins and self.logins[0] < now - 60:
                self.logins.popleft()
            if len(self.logins) >= 20:
                return False
            self.logins.append(now)
            return True


class Handler(BaseHTTPRequestHandler):
    server_version = "Orchestra"
    sys_version = ""
    timeout = 10

    def log_message(self, *args):
        pass  # No request strings or credentials in logs.

    def respond(self, status, value, mime="application/json", session=None, filename=None):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; connect-src 'self'; object-src 'none'; "
                         "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        if session is not None:
            self.send_header("Set-Cookie", f"{self.server.cookie_name}={session}; Path=/; "
                             f"Max-Age={SESSION_TIME if session else 0}; HttpOnly; SameSite=Strict")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self, write):
        if self.headers.get_all("Host") != [self.server.host]:
            return self.respond(403, {"error": "host"})
        if self.headers.get("Origin", self.server.origin) != self.server.origin:
            return self.respond(403, {"error": "origin"})
        if write and (self.headers.get_all("Origin") != [self.server.origin] or
                      self.headers.get_content_type() != "application/json" or
                      self.headers.get("X-Orchestra") != "local" or
                      self.headers.get("Transfer-Encoding")):
            return self.respond(403, {"error": "origin"})
        cookie = SimpleCookie(self.headers.get("Cookie", "")).get(self.server.cookie_name)
        token = cookie.value if cookie else ""
        try:
            if write:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    return self.respond(413, {"error": "size"})
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError("body")
                return self.post(token, data)
            return self.get(token)
        except PermissionError as exc:
            reason = str(exc)
            if reason == "session" or (not token and self.path not in ("/api/login", "/api/enroll")):
                return self.respond(401, {"error": "session"}, session="")
            reason = {"budget": "budget", "API not permitted for this role": "api_denied",
                      "Personal subscription unavailable": "no_subscription",
                      "Insufficient demo slots. No fallback": "slots"}.get(reason, "denied")
            return self.respond(403, {"error": reason})
        except (ValueError, TypeError, RecursionError) as exc:
            if str(exc) in ("telegram", "webhook", "bot_busy", "brief", "stale"):
                return self.respond(409 if str(exc) == "stale" else 400, {"error": str(exc)})
            if str(exc) == "Report integrity check failed":
                return self.respond(409, {"error": "integrity"})
            if str(exc) == "Request ID already used for different inputs":
                return self.respond(409, {"error": "replay"})
            return self.respond(400, {"error": "invalid"})
        except LookupError:
            return self.respond(404, {"error": "missing"})
        except sqlite3.IntegrityError:
            return self.respond(409, {"error": "exists"})
        except (sqlite3.Error, OSError):
            return self.respond(503, {"error": "unavailable"})

    def get(self, token):
        if self.path in STATIC:
            name, mime = STATIC[self.path]
            return self.respond(200, (ASSETS / name).read_bytes(), mime)
        if self.path == "/api/dashboard":
            result = self.server.console.dashboard(token)
            manifest = read_verified(DATA / "manifest.json", MANIFEST_SHA256)
            result["telegram"] = self.server.telegram.status(token)
            result["dataset"] = MANIFEST_SHA256
            result["examples"] = [i["sha"] for i in manifest["examples"]]
            return self.respond(200, result)
        if self.path.startswith("/api/dialogue/"):
            task = str(UUID(self.path.removeprefix("/api/dialogue/")))
            return self.respond(200, self.server.executor.conversation(token, task))
        if self.path.startswith("/api/reports/"):
            tail = self.path.removeprefix("/api/reports/")
            task_id = str(UUID(tail.removesuffix(".md")))
            result = self.server.console.get(token, task_id)
            if tail.endswith(".md"):
                return self.respond(200, result["report"].encode(), "text/markdown",
                                    filename=f"orchestra-{task_id}.md")
            return self.respond(200, result)
        return self.respond(404, {"error": "missing"})

    def post(self, token, data):
        cb = self.server.console
        if self.path in ("/api/login", "/api/enroll"):
            if not self.server.permit_attempt():
                return self.respond(429, {"error": "rate"})
            fn = cb.login if self.path == "/api/login" else cb.enroll
            result = fn(**data)
            if token:
                cb.logout(token)
            return self.respond(200, {}, session=result)
        if self.path == "/api/logout":
            cb.logout(token)
            return self.respond(200, {}, session="")
        tg = self.server.telegram
        routes = {"/api/executor": self.server.executor.start,
                  "/api/dialogue": cb.respond, "/api/telegram/connect": tg.connect,
                  "/api/telegram/disconnect": tg.disconnect, "/api/telegram/code": tg.code,
                  "/api/telegram/confirm": tg.confirm, "/api/telegram/unlink": tg.unlink,
                  "/api/people": cb.manage, "/api/teams": cb.department, "/api/limits": cb.limits,
                  "/api/policies": cb.set_policy, "/api/subscription": cb.simulate_subscription,
                  "/api/tasks": cb.submit}
        if self.path not in routes:
            return self.respond(404, {"error": "missing"})
        result = routes[self.path](token, **data)
        if self.path == "/api/tasks":
            result = {"id": result}
        return self.respond(200, result or {})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8877)
    parser.add_argument("--new-company", action="store_true",
                        help="Issue one additional local company setup code")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--codex-for", nargs=2, metavar=("COMPANY", "LOGIN"),
                        help="Offer this operator account a read-only ChatGPT Codex review on POSIX")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Use a port between 1024 and 65535")
    os.umask(0o077)
    folder = Path.home() / ".ai-orchestra-pilot"
    folder.mkdir(mode=0o700, exist_ok=True)
    try:
        local = LocalServer(folder / "workspace.sqlite3", args.port, args.codex_for)
    except ValueError as exc:
        parser.error(str(exc))
    with local as server:
        startup = server.origin + "/"
        code = server.console.setup_code(args.new_company)
        if code:
            startup += "#setup=" + code
            print("Личная ссылка на 15 минут. Не пересылайте. / Private setup link, valid 15 min.")
        print(startup, flush=True)
        if not args.no_browser:
            webbrowser.open(startup)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
