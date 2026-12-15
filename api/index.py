"""Vercel entry point: the dashboard API (app/server.py) plus the starter-pack mock API, in one function.

The mock API (vendored, synthetic data only, answer keys excluded) runs on a loopback port inside
this function instance, so the dashboard API talks to it exactly as it does locally on :8787.
Dashboard state lives in /tmp, the only writable path on Vercel. State is per warm instance, so a
cold start resets the demo. Nothing is ever sent: the outbox is the mock API's recorded_not_sent list.
"""
from __future__ import annotations

import os
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("qwell_dashboard_server", ROOT / "app" / "server.py")
dashboard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dashboard)  # app/server.py, unchanged

_lock = threading.Lock()
_handler_cls = None


def _start_mock() -> str:
    """Start the vendored mock API on a free loopback port, unless MOCK_API_URL points elsewhere."""
    if os.environ.get("MOCK_API_URL"):
        return os.environ["MOCK_API_URL"]
    spec = importlib.util.spec_from_file_location(
        "qwell_mock_api", ROOT / "deploy" / "starter" / "mock-api" / "server.py")
    mock = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mock)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), mock.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}"


def _dashboard_handler():
    global _handler_cls
    with _lock:
        if _handler_cls is None:
            mock_url = _start_mock()
            backend_url = os.environ.get("QWELL_BACKEND_URL") or None
            app = dashboard.App(dashboard.Upstream(mock_url),
                                dashboard.Upstream(backend_url) if backend_url else None,
                                dashboard.Store(dashboard.FIXTURE_PATH, Path("/tmp/qwell-state.json")))
            _handler_cls = dashboard.make_handler(app, dashboard.STATIC_DIR)
        return _handler_cls


class handler(dashboard.BaseHTTPRequestHandler):  # Vercel's Python runtime looks for `handler`
    def _dispatch(self, method: str):
        inner = _dashboard_handler()
        # Reuse the dashboard handler's routing on this request/connection.
        self.__class__ = type("VercelHandler", (inner,), {})
        if self.path.startswith("/api/index"):
            self.path = "/api/" + self.path[len("/api/index"):].lstrip("/")
        return getattr(inner, "do_" + method)(self)

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")
