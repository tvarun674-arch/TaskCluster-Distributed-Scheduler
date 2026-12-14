"""Local operator console. Bind only to a trusted, private interface."""
import json
import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

import operations as app

PAGE = Path(__file__).with_name("index.html").read_bytes()
lock = Lock()
stats = dict(requests=0, rejected=0, last_ms=0)


class Handler(BaseHTTPRequestHandler):
    def respond(self, code, data):
        html = isinstance(data, bytes)
        body = data if html else json.dumps(data, allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self.respond(200, PAGE)
        if self.path == "/health":
            return self.respond(200, {"status": "ok"})
        if self.path == "/metrics":
            with lock:
                data = stats.copy()
            return self.respond(200, data)
        self.respond(404, {"error": "Unknown endpoint"})

    def do_POST(self):
        if self.path != "/api/run":
            return self.respond(404, {"error": "Unknown endpoint"})
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, {"error": "Send application/json"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192:
                return self.respond(413, {"error": "Expected 1–8192 bytes"})
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or set(payload) != set(app.DEFAULTS):
                raise ValueError("Expected fields: " + ", ".join(app.DEFAULTS))
            if any(not isinstance(v, str) or not v.strip() or len(v) > 512 for v in payload.values()):
                raise ValueError("Each field needs 1–512 characters")
        except (ValueError, RecursionError):
            return self.respond(400, {"error": "Invalid JSON or missing fields"})
        start = time.perf_counter()
        with lock:
            try:
                result = app.execute(**{k: v.strip() for k, v in payload.items()})
                code = 200
            except (ValueError, OverflowError) as exc:
                code = 422
                result = {"error": str(exc)}
            except Exception:
                self.log_error("Operation failed")
                code, result = 500, {"error": "Operation failed"}
            stats["requests"] += 1
            stats["rejected"] += int(code != 200)
            stats["last_ms"] = round((time.perf_counter() - start) * 1000, 2)
        self.respond(code, result)


if __name__ == "__main__":
    address = (os.getenv("HOST", "127.0.0.1"), int(os.getenv("PORT", "8080")))
    print("Listening on http://%s:%d" % address, flush=True)
    ThreadingHTTPServer(address, Handler).serve_forever()
