"""Exercise the actual HTTP boundary in an isolated working directory."""
import json
import os
import tempfile
import threading
import unittest
from http.client import HTTPConnection

import server
from operations import DEFAULTS


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.addClassCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        cls.http = server.ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.addClassCleanup(cls.http.server_close)
        cls.addClassCleanup(cls.http.shutdown)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()

    def request(self, path, data=None, expected=200):
        conn = HTTPConnection(*self.http.server_address, timeout=5)
        try:
            conn.request("GET" if data is None else "POST", path,
                         None if data is None else json.dumps(data),
                         {"Content-Type": "application/json"})
            response = conn.getresponse()
            body = response.read()
            self.assertEqual(response.status, expected, body)
            return json.loads(body) if path != "/" else body
        finally:
            conn.close()

    def run_app(self, status=200, **changes):
        return self.request("/api/run", DEFAULTS | changes, status)

    def test_health(self):
        self.assertEqual(self.request("/health"), {"status": "ok"})
        self.assertIn(b"<form>", self.request("/"))
        self.assertIn("last_ms", self.request("/metrics"))

    def test_validation(self):
        self.request("/api/run", {}, 400)
        self.request("/api/run", {"body": "x" * 9000}, 413)
        self.request("/missing", expected=404)

    def test_operation(self):
        self.assertEqual(self.run_app()["inserted"], 1)
        self.assertEqual(self.run_app()["inserted"], 0)
        token = self.run_app(action="claim")["lease"]["token"]
        self.assertEqual(self.run_app(action="finish", token=token)["counts"], {"done": 1})
        self.run_app(422, action="other")
