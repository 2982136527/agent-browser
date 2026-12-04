"""Integration smoke tests for the local HTTP API skeleton."""

import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentbrowser.api.server import BrowserAPI, build_server
from agentbrowser.core.config import AppConfig


class TestAPI(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        config = AppConfig()
        config.profile_root = Path(self.tmp.name) / "profiles"
        self.api = BrowserAPI(config)
        self.server = build_server(config_path=None, host="127.0.0.1", port=0)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.tmp.cleanup()

    def _get(self, path: str) -> dict:
        import urllib.request

        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, body: dict | None = None) -> dict:
        import urllib.request

        data = json.dumps(body or {}).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data, method="POST"
        )
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def test_health(self) -> None:
        payload = self._get("/api/health")
        self.assertEqual(payload["status"], "ok")

    def test_session_lifecycle_via_http(self) -> None:
        created = self._post("/api/sessions")
        session_id = created["session_id"]
        listed = self._get("/api/sessions")
        self.assertEqual(len(listed["sessions"]), 1)

        cleared = self._post(f"/api/sessions/{session_id}/storage")
        self.assertIn("session_id", cleared)

        destroyed = self._post(f"/api/sessions/{session_id}/destroy")
        self.assertEqual(destroyed["destroyed"], session_id)
        listed = self._get("/api/sessions")
        self.assertEqual(len(listed["sessions"]), 0)

    def test_kernel_placeholder_returns_501_payload(self) -> None:
        import urllib.error

        created = self._post("/api/sessions")
        session_id = created["session_id"]
        try:
            self._post(f"/api/sessions/{session_id}/evaluate")
            self.fail("expected HTTP 501")
        except urllib.error.HTTPError as err:
            payload = json.loads(err.read().decode("utf-8"))
            self.assertEqual(err.code, 501)
            self.assertEqual(payload["status"], "not_implemented")


if __name__ == "__main__":
    unittest.main()
