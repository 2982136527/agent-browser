"""Local HTTP automation API skeleton.

Routes mirror the planned Agent interface in ``docs/agent-api.md``. Handlers
that depend on a live browser kernel (DOM inspection, script execution,
screenshots) return a ``not_implemented`` status until the Chromium layer is
wired up. Session lifecycle and storage cleanup are backed by the real
SessionManager implementation.

The server uses only the Python standard library (http.server) so the
skeleton runs without third-party dependencies.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from ..core.config import AppConfig, load_config
from ..storage.session import SessionManager


class BrowserAPI:
    """Application object wiring config, sessions, and HTTP handlers."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.sessions = SessionManager(config)

    # --- Session endpoints -------------------------------------------------

    def create_session(self) -> Dict[str, Any]:
        session = self.sessions.create_session()
        return {
            "session_id": session.session_id,
            "profile_dir": str(session.profile_dir),
            "created_at": session.created_at,
        }

    def destroy_session(self, session_id: str) -> Dict[str, Any]:
        self.sessions.destroy_session(session_id)
        return {"destroyed": session_id}

    def list_sessions(self) -> Dict[str, Any]:
        items = []
        for session in self.sessions.list_sessions():
            items.append(
                {
                    "session_id": session.session_id,
                    "profile_dir": str(session.profile_dir),
                    "url": session.url,
                    "disk_bytes": self.sessions.profile_disk_bytes(session.session_id),
                    "destroyed": session.destroyed,
                }
            )
        return {"sessions": items}

    def clear_storage(self, session_id: str) -> Dict[str, Any]:
        cleaned = self.sessions.clear_site_storage(session_id)
        return {"session_id": session_id, "cleaned": cleaned}

    # --- Placeholder kernel-backed handlers ------------------------------

    def navigate(self, session_id: str, url: str) -> Dict[str, Any]:
        session = self.sessions.get(session_id)
        if session is None:
            return {"error": "unknown session", "status": 404}
        session.url = url
        return {"session_id": session_id, "url": url, "status": "ok"}

    def kernel_placeholder(self, action: str) -> Dict[str, Any]:
        return {
            "action": action,
            "status": "not_implemented",
            "note": "Requires Chromium/Blink kernel integration; see docs/agent-api.md",
        }


class Handler(BaseHTTPRequestHandler):
    api: BrowserAPI  # set on server instance

    def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802 (stdlib naming)
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path == "/api/sessions":
            self._send_json(self.api.list_sessions())
        elif path == "/api/health":
            self._send_json({"status": "ok", "service": "agent-browser"})
        else:
            self._send_json({"error": "not found", "path": path}, status=404)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/") or "/"
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b""
        body: Dict[str, Any] = json.loads(raw.decode("utf-8")) if raw else {}

        if path == "/api/sessions":
            self._send_json(self.api.create_session())
        elif path.startswith("/api/sessions/"):
            parts = path.split("/")
            session_id = parts[3] if len(parts) > 3 else ""
            action = parts[4] if len(parts) > 4 else ""
            if action == "destroy":
                self._send_json(self.api.destroy_session(session_id))
            elif action == "storage":
                self._send_json(self.api.clear_storage(session_id))
            elif action == "navigate":
                self._send_json(self.api.navigate(session_id, body.get("url", "")))
            else:
                self._send_json(self.api.kernel_placeholder(action or "session"), status=501)
        else:
            self._send_json({"error": "not found", "path": path}, status=404)

    def log_message(self, format: str, *args: Any) -> None:
        # Keep server logs quiet; tests assert on JSON responses.
        return


def build_server(config_path: Optional[str] = None, host: str = "127.0.0.1", port: int = 8765) -> HTTPServer:
    config = load_config(config_path)
    api = BrowserAPI(config)
    httpd = HTTPServer((host, port), Handler)
    Handler.api = api  # type: ignore[attr-defined]
    return httpd


if __name__ == "__main__":
    import sys

    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    server = build_server(port=port)
    print(f"agent-browser API listening on http://127.0.0.1:{port}")
    server.serve_forever()
