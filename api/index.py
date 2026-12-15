"""Vercel serverless entry: dashboard API (app/server.py) behind /api/*.

State lives in /tmp (ephemeral per instance — fine for demo). The starter-pack
mock API doesn't exist on Vercel, so a small in-process stand-in answers the
calls the dashboard makes: scenario clock fixed at event morning, contact
preferences permissive except fixture-suppressed, outbox records locally.
Local dev still uses the real mock API via app/server.py.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import server as dashboard  # noqa: E402

CLOCK = "2026-12-14T10:00:00-06:00"
_outbox = []


class DemoMock(dashboard.Upstream):
    def __init__(self):
        super().__init__("demo://in-process")

    def request(self, method, path, body=None):
        p = path.split("?")[0]
        if p == "/clock":
            return 200, {"now": CLOCK}
        if p == "/fundraising/prospect-notes":
            return 200, {"notes": []}
        if p == "/contact-preferences":
            return 200, {"entities": [{"do_not_contact": False, "preferences": []}]}
        if p == "/outbox" and method == "POST":
            item = {"id": f"demo-{len(_outbox)+1}", "status": "recorded_not_sent", "at": CLOCK, "warnings": []}
            _outbox.append({**item, **(body or {})})
            return 201, item
        if p == "/outbox":
            return 200, {"items": _outbox}
        if p in ("/outbox/reset", "/clock/reset", "/clock/advance"):
            if p == "/outbox/reset":
                _outbox.clear()
            return 200, {"ok": True, "now": CLOCK}
        if p == "/story/alex/profile":
            sample = ROOT / "samples" / "alex-profile-2026-12-14.json"
            if sample.is_file():
                return 200, json.loads(sample.read_text(encoding="utf-8"))
        return 404, {"error": "not_in_demo_mock", "path": p}


_app = dashboard.App(DemoMock(), None,
                     dashboard.Store(dashboard.FIXTURE_PATH, Path("/tmp/qwell-state.json")))
handler = dashboard.make_handler(_app, ROOT / "web" / "dist")
