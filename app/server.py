"""QWELL Conversation Agent: dashboard API (front-end lane).

A small JSON API the React dashboard (``web/``) talks to, and the server for
its production build in ``web/dist``. Python 3.9+ standard library only, like
the starter pack. In development, ``cd web; npm run dev`` starts this API and
the Vite dev server together.

    python app/server.py                    # API on http://127.0.0.1:8080
    python app/server.py --port 9000

Settings come from the environment, then ``.env.local``, then ``.env`` at the
repo root (keys are never sent to the browser):

    MOCK_API_URL        starter-pack mock API (default http://127.0.0.1:8787)
    QWELL_BACKEND_URL   the service layer, once it exists. When set,
                        /api/decisions, approve/hold and /api/chat are passed
                        straight to it and the fixture below is not used.

Until the service layer lands, decision objects come from
``app/data/decisions.fixture.json`` (CONTRACT.md shape) and approvals are kept
in ``app/.state/state.json``. Each business is re-routed by the agent layer's
own rules (``backend/qwell_agent``, see ``agent_sync.py``) on the live prospect
notes, and the stricter routing wins. The approve route fails closed: it
refuses anything that is not ready for review and draft eligible, runs the
agent's draft rules, re-checks contact preferences right before recording, and
is idempotent (approving twice records one outbox item).
"""

from __future__ import annotations

import argparse
import copy
import json
import mimetypes
import os
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_sync  # noqa: E402

APP_DIR = Path(__file__).resolve().parent
REPO_DIR = APP_DIR.parent
STATIC_DIR = REPO_DIR / "web" / "dist"  # the React build (cd web; npm run build)
FIXTURE_PATH = APP_DIR / "data" / "decisions.fixture.json"
COST_REPORT_PATH = APP_DIR / "data" / "cost_report.json"  # written by app/measure_cost.py
DEFAULT_STATE_PATH = APP_DIR / ".state" / "state.json"

PURPOSES = {"fundraising_appeals", "program_updates", "volunteer_asks", "event_invites"}
BLOCKING_STATUSES = {"opted_out", "paused"}
# The only mock API writes the browser may make directly. Outbox writes go through approve.
MOCK_POST_ALLOWED = {"/clock/advance", "/clock/reset", "/outbox/reset"}


def load_env_files() -> None:
    """Fill os.environ from .env.local then .env without overriding real env vars."""
    for name in (".env.local", ".env"):
        path = REPO_DIR / name
        if not path.is_file():
            continue
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and value and key not in os.environ:
                os.environ[key] = value


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class Upstream:
    """Minimal JSON client for the mock API or the service layer."""

    def __init__(self, base: str, timeout: float = 10.0):
        self.base = base.rstrip("/")
        self.timeout = timeout

    def request(self, method: str, path: str, body: dict | None = None):
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.base + path, data=data, method=method)
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as err:
            raw = err.read()
            try:
                payload = json.loads(raw) if raw else None
            except ValueError:
                payload = {"error": raw.decode("utf-8", "replace")}
            return err.code, payload


class Store:
    """Fixture decisions plus the local record of what the director did."""

    def __init__(self, fixture_path: Path, state_path: Path):
        self.fixture_path = fixture_path
        self.state_path = state_path
        self.lock = threading.Lock()

    def fixture(self) -> list[dict]:
        return json.loads(self.fixture_path.read_text(encoding="utf-8"))["decisions"]

    def state(self) -> dict:
        if self.state_path.is_file():
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        return {"decisions": {}}

    def save(self, state: dict) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        tmp.replace(self.state_path)

    def reset(self) -> None:
        with self.lock:
            if self.state_path.is_file():
                self.state_path.unlink()

    def decisions(self, clock_now: str | None) -> list[dict]:
        """Decision objects as of the scenario clock, with local changes applied."""
        state = self.state()["decisions"]
        cutoff = parse_time(clock_now) if clock_now else None
        out = []
        for base in self.fixture():
            d = copy.deepcopy(base)
            visible_from = d.pop("visible_from", None)
            if cutoff and visible_from and parse_time(visible_from) > cutoff:
                continue
            if cutoff:
                d["evidence"] = [e for e in d.get("evidence", []) if parse_time(e["at"]) <= cutoff]
            local = state.get(d["relationship_id"])
            if local:
                d["approval_status"] = local.get("approval_status", d.get("approval_status"))
                d["audit_history"] = d.get("audit_history", []) + local.get("audit", [])
                if local.get("outbox"):
                    d["outbox"] = local["outbox"]
                if local.get("draft"):
                    d["draft"] = {**d.get("draft", {}), **local["draft"]}
            out.append(d)
        return out

    def find(self, relationship_id: str) -> dict | None:
        for d in self.fixture():
            if d["relationship_id"] == relationship_id:
                return d
        return None

    def record(self, relationship_id: str, **changes) -> dict:
        state = self.state()
        entry = state["decisions"].setdefault(relationship_id, {"audit": []})
        audit = changes.pop("audit_event", None)
        entry.update(changes)
        if audit:
            entry["audit"].append(audit)
        self.save(state)
        return entry


class App:
    def __init__(self, mock: Upstream, backend: Upstream | None, store: Store):
        self.mock = mock
        self.backend = backend
        self.store = store
        self.agent = agent_sync.load_agent()

    # -- reads ---------------------------------------------------------------
    def clock_now(self) -> str | None:
        status, body = self.mock.request("GET", "/clock")
        if status == 200 and isinstance(body, dict):
            return body.get("now")
        return None

    def prospect_notes(self) -> list[dict] | None:
        status, body = self.mock.request("GET", "/fundraising/prospect-notes")
        if status == 200 and isinstance(body, dict) and isinstance(body.get("notes"), list):
            return body["notes"]
        return None

    def check_with_agent(self, decision: dict, notes: list[dict] | None, now: str) -> dict:
        """Re-route a business with the agent's rules; without notes or rules, fail closed."""
        if not decision.get("business"):
            return decision
        if notes is None or self.agent is None:
            decision["draft_eligible"] = False
            decision["agent_check"] = {"unavailable": True}
            return decision
        return agent_sync.reconcile(decision, agent_sync.agent_route(self.agent, decision, notes, now))

    def backend_paused(self) -> bool:
        """The agent's pause also covers the people the dashboard handles itself. Unknown counts as paused."""
        status, body = self.backend.request("GET", "/health")
        return status != 200 or not isinstance(body, dict) or bool(body.get("paused"))

    def local_people_ids(self) -> set[str]:
        """Fixture people (Alex) the agent service doesn't serve yet; the dashboard keeps handling them."""
        return {d["relationship_id"] for d in self.store.fixture() if not d.get("business")}

    def handled_locally(self, rid: str) -> bool:
        """A fixture person stays on the dashboard only while the agent service doesn't serve them."""
        if rid not in self.local_people_ids():
            return False
        status, body = self.backend.request("GET", "/decisions")
        served = body.get("decisions") if status == 200 and isinstance(body, dict) else None
        return not (isinstance(served, list) and any(d.get("relationship_id") == rid for d in served))

    def list_decisions(self):
        if self.backend:
            status, body = self.backend.request("GET", "/decisions")
            if status == 200 and isinstance(body, dict) and isinstance(body.get("decisions"), list):
                served = {d.get("relationship_id") for d in body["decisions"]}
                now = self.clock_now()
                extra = [dict(d, source="dashboard") for d in self.store.decisions(now)
                         if d["relationship_id"] in self.local_people_ids() - served]
                body = dict(body, decisions=body["decisions"] + extra)
            return status, body
        now = self.clock_now()
        decisions = self.store.decisions(now)
        agent_checked = False
        if now is not None:
            notes = self.prospect_notes()
            decisions = [self.check_with_agent(d, notes, now) for d in decisions]
            agent_checked = notes is not None and self.agent is not None
        else:  # no clock means no re-check: nothing stays approvable (fail closed)
            decisions = [self.check_with_agent(d, None, "") for d in decisions]
        return 200, {
            "source": "fixture",
            "as_of": now,
            "mock_api_reachable": now is not None,
            "agent_checked": agent_checked,
            "decisions": decisions,
        }

    # -- writes --------------------------------------------------------------
    def approve(self, rid: str, body: dict):
        if self.backend and not self.handled_locally(rid):
            return self.backend.request("POST", f"/decisions/{rid}/approve", body)
        if self.backend and self.backend_paused():
            return 409, {"refused": True, "reason": "paused",
                         "message": "The agent is paused, so nothing was recorded. Resume it first."}
        with self.store.lock:
            return self._approve_locked(rid, body)

    def _approve_locked(self, rid: str, body: dict):
        base = self.store.find(rid)
        if not base:
            return 404, {"error": "not_found"}
        now = self.clock_now()
        if now is None:
            return 503, {"error": "mock_api_unreachable",
                         "message": "Can't reach the mock API, so nothing was recorded."}
        vf = base.get("visible_from")
        if vf and parse_time(vf) > parse_time(now):
            return 404, {"error": "not_found"}
        local = self.store.state()["decisions"].get(rid, {})
        if local.get("approval_status") == "approved" and local.get("outbox"):
            return 200, {"idempotent": True, "outbox": local["outbox"],
                         "message": "Already approved. Nothing new was recorded."}
        # Recompute routing from fresh notes right before approval (EDGE_CASES.md).
        base = self.check_with_agent(copy.deepcopy(base), self.prospect_notes(), now)
        if (base.get("agent_check") or {}).get("unavailable"):
            return 503, {"error": "recheck_unavailable",
                         "message": "Couldn't re-check this relationship just now, so nothing was recorded. Try again."}
        if base.get("routing") != "ready_for_review" or not base.get("draft_eligible"):
            return 409, {"refused": True, "reason": "not_draft_eligible",
                         "message": "This relationship has no draft to approve. A person decides first."}
        outreach = base.get("outreach") or {}
        subject = (body.get("subject") or base.get("draft", {}).get("subject") or "").strip()
        text = (body.get("body") or base.get("draft", {}).get("body") or "").strip()
        if not text:
            return 400, {"error": "empty_body"}
        if re.search(r"\[[^\]]*\]", subject + text):
            return 409, {"refused": True, "reason": "placeholder_left",
                         "message": "The draft still has a [placeholder]. Fill it in or remove it first."}
        problems = agent_sync.draft_problems(self.agent, base, subject, text)
        if problems:
            return 409, {"refused": True, "reason": "draft_rule_broken", "problems": problems,
                         "message": agent_sync.explain(problems)}
        clock = now

        # Re-check permissions immediately before approval (EDGE_CASES.md).
        purpose = outreach.get("purpose")
        if purpose in PURPOSES and outreach.get("to"):
            q = urllib.parse.urlencode({"email": outreach["to"], "purpose": purpose})
            status, prefs = self.mock.request("GET", f"/contact-preferences?{q}")
            if status != 200:
                # Fail closed: no confirmed preference record, no write.
                return 409, {"refused": True, "reason": "preferences_unavailable",
                             "message": "Couldn't confirm contact preferences right now. Nothing was recorded."}
            blocked = blocking_reason(prefs, purpose)
            if blocked:
                self.store.record(rid, audit_event={"at": clock, "event": "suppressed",
                                                    "by": "system", "detail": blocked})
                return 409, {"refused": True, "reason": "preference_changed", "message": blocked}

        status, result = self.mock.request("POST", "/outbox", {
            "to": outreach.get("to"),
            "channel": outreach.get("channel", "email"),
            "purpose": purpose,
            "related_id": outreach.get("related_id"),
            "subject": subject,
            "body": text,
        })
        if status == 201:
            edited = text != base.get("draft", {}).get("body", "").strip() or \
                subject != base.get("draft", {}).get("subject", "").strip()
            self.store.record(
                rid,
                approval_status="approved",
                outbox={"id": result.get("id"), "status": result.get("status"),
                        "at": result.get("at"), "warnings": result.get("warnings", [])},
                draft={"subject": subject, "body": text},
                audit_event={"at": result.get("at") or clock, "event": "approved", "by": "person",
                             "detail": f"Recorded in mock outbox as {result.get('id')}"
                                       + (" (edited before approval)" if edited else "")},
            )
            return 201, {"outbox": result}
        if status == 409:
            self.store.record(rid, audit_event={"at": clock, "event": "suppressed", "by": "system",
                                                "detail": (result or {}).get("reason", "refused by outbox")})
        return status, result

    def hold(self, rid: str, body: dict):
        if self.backend and not self.handled_locally(rid):
            return self.backend.request("POST", f"/decisions/{rid}/hold", body)
        if not self.store.find(rid):
            return 404, {"error": "not_found"}
        with self.store.lock:
            local = self.store.state()["decisions"].get(rid, {})
            if local.get("approval_status") == "approved":
                return 409, {"error": "already_approved"}
            self.store.record(rid, approval_status="held",
                              audit_event={"at": self.clock_now() or now_iso(), "event": "held", "by": "person",
                                           "detail": (body.get("note") or "").strip() or None})
        return 200, {"approval_status": "held"}

    def reset(self):
        self.store.reset()
        outbox = self.mock.request("POST", "/outbox/reset", {})
        clock = self.mock.request("POST", "/clock/reset", {})
        result = {"ok": True, "outbox_reset": outbox[0] == 200, "clock_reset": clock[0] == 200}
        if self.backend:  # the agent keeps its own drafts, approvals and opt-outs
            result["backend_reset"] = self.backend.request("POST", "/reset", {})[0] == 200
        return 200, result

    def chat(self, body: dict):
        if self.backend:
            return self.backend.request("POST", "/chat", body)
        _, payload = self.list_decisions()
        return 200, grounded_answer(body.get("question", ""), payload.get("decisions", []))

    NO_BACKEND = {"error": "no_backend", "message": "Set QWELL_BACKEND_URL to the agent service to use this."}

    def forward(self, method: str, path: str, body: dict | None = None):
        """Agent-service-only routes (/process, /pause, /resume)."""
        return self.backend.request(method, path, body) if self.backend else (503, self.NO_BACKEND)

    def export(self, query: str):
        """GET /export on the agent service, passed through as-is (JSON or CSV). Returns (status, ctype, bytes)."""
        if not self.backend:
            return 503, "application/json", json.dumps(self.NO_BACKEND).encode("utf-8")
        fmt = (urllib.parse.parse_qs(query).get("format") or ["json"])[0]
        req = urllib.request.Request(self.backend.base + "/export?" + urllib.parse.urlencode({"format": fmt}))
        try:
            with urllib.request.urlopen(req, timeout=self.backend.timeout) as resp:
                return resp.status, resp.headers.get("Content-Type", "application/json"), resp.read()
        except urllib.error.HTTPError as err:
            return err.code, err.headers.get("Content-Type", "application/json"), err.read()


def blocking_reason(prefs: dict, purpose: str) -> str | None:
    """Shape: {"entities": [{"do_not_contact": bool, "preferences": [{"purpose", "status", "updated_at"}]}]}."""
    entities = prefs.get("entities", []) if isinstance(prefs, dict) else []
    for entity in entities:
        if entity.get("do_not_contact"):
            return "On the do-not-contact list."
        for pref in entity.get("preferences", []):
            if pref.get("purpose") == purpose and pref.get("status") in BLOCKING_STATUSES:
                since = pref.get("updated_at")
                return (f"{purpose.replace('_', ' ').capitalize()} is {pref['status'].replace('_', ' ')}"
                        + (f" since {since[:10]}." if since else "."))
    return None


ROUTING_WORDS = {
    "ready_for_review": "ready for your review",
    "needs_judgment": "need your judgment",
    "scheduled_later": "scheduled for later",
    "suppressed": "suppressed",
}


def grounded_answer(question: str, decisions: list[dict]) -> dict:
    """Small deterministic stand-in for the chat endpoint: answers only from decision objects."""
    q = question.lower()
    named = [d for d in decisions if re.search(rf"\b{re.escape(d['name'].lower().split(' ')[0])}\b", q)]
    if named:
        d = named[0]
        ev = d.get("evidence", [])
        return {
            "answer": f"{d['name']}: {d['decision_reason']} Next: {d.get('next_action') or 'nothing to send'}"
                      + (f", owner {d['owner']}" if d.get("owner") else "")
                      + (f", by {d['due_date']}." if d.get("due_date") else "."),
            "evidence": ev[:2],
            "relationship_id": d["relationship_id"],
        }
    if any(w in q for w in ("today", "who needs", "need me", "attention", "queue")):
        parts = []
        for key, words in ROUTING_WORDS.items():
            names = [d["name"] for d in decisions
                     if d["routing"] == key and d.get("approval_status") not in ("approved", "held")]
            if names:
                parts.append(f"{len(names)} {words} ({', '.join(names)})")
        return {"answer": "; ".join(parts) + "." if parts else "Nothing in the queue at this scenario time.",
                "evidence": []}
    return {"answer": "I can answer from today's queue: ask who needs you today, or about one relationship "
                      "by name (for example, why was Cedar suppressed?). Fuller chat arrives with the service layer.",
            "evidence": []}


NO_BUILD_PAGE = """<!doctype html><meta charset="utf-8"><title>QWELL dashboard API</title>
<body style="font-family:system-ui;max-width:40em;margin:4em auto;line-height:1.5">
<h1>QWELL dashboard API is running</h1>
<p>The React dashboard isn't built yet. For development run <code>cd web; npm install; npm run dev</code>
and open <a href="http://127.0.0.1:5173">http://127.0.0.1:5173</a>. To serve it from here, run
<code>npm run build</code> in <code>web/</code> and reload.</p></body>"""


def make_handler(app: App, static_dir: Path):
    class Handler(BaseHTTPRequestHandler):
        server_version = "QWELLDashboard/0.1"

        def log_message(self, fmt, *args):  # keep the console quiet
            pass

        def _send_json(self, status: int, payload) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _body(self) -> dict:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return {}
            if not length:
                return {}
            try:
                data = json.loads(self.rfile.read(length))
                return data if isinstance(data, dict) else {}
            except ValueError:
                return {}

        def _static(self, path: str) -> None:
            rel = path.lstrip("/") or "index.html"
            target = (static_dir / rel).resolve()
            if static_dir.resolve() not in target.parents and target != static_dir.resolve():
                return self._send_json(404, {"error": "not_found"})
            if not target.is_file():
                target = static_dir / "index.html"
            if not target.is_file():
                raw = NO_BUILD_PAGE.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            raw = target.read_bytes()
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith("javascript"):
                ctype += "; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _route(self, method: str) -> None:
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path
            if not path.startswith("/api/"):
                if method != "GET":
                    return self._send_json(405, {"error": "method_not_allowed"})
                return self._static(path)
            body = self._body() if method == "POST" else {}
            if path.startswith("/api/mock/"):
                parts = [p for p in path[len("/api/mock"):].split("/") if p not in ("", ".")]
                if ".." in parts:
                    return self._send_json(400, {"error": "bad_path"})
                sub_path = "/" + "/".join(parts)
                sub = sub_path + (f"?{parsed.query}" if parsed.query else "")
                if method == "POST" and sub_path.lower() not in MOCK_POST_ALLOWED:
                    # Outbox writes go through /api/decisions/{id}/approve only.
                    return self._send_json(403, {"error": "use_approve_route"})
                return self._send_json(*app.mock.request(method, sub, body if method == "POST" else None))
            if path == "/api/decisions" and method == "GET":
                return self._send_json(*app.list_decisions())
            m = re.fullmatch(r"/api/decisions/([\w-]+)/(approve|hold)", path)
            if m and method == "POST":
                rid, action = m.groups()
                return self._send_json(*(app.approve(rid, body) if action == "approve" else app.hold(rid, body)))
            if path == "/api/chat" and method == "POST":
                return self._send_json(*app.chat(body))
            if path == "/api/reset" and method == "POST":
                return self._send_json(*app.reset())
            if path in ("/api/process", "/api/pause", "/api/resume") and method == "POST":
                return self._send_json(*app.forward("POST", path[len("/api"):], body))
            if path == "/api/export" and method == "GET":
                status, ctype, raw = app.export(parsed.query)
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                if ctype.startswith("text/csv"):
                    self.send_header("Content-Disposition", 'attachment; filename="qwell-relationships.csv"')
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                return self.wfile.write(raw)
            if path == "/api/cost" and method == "GET":
                if not COST_REPORT_PATH.is_file():
                    return self._send_json(404, {"error": "not_measured",
                                                 "message": "Run app/measure_cost.py to measure Claude drafting cost."})
                return self._send_json(200, json.loads(COST_REPORT_PATH.read_text(encoding="utf-8")))
            if path == "/api/health":
                return self._send_json(200, {"ok": True, "mock_api": app.mock.base,
                                             "backend": app.backend.base if app.backend else None})
            return self._send_json(404, {"error": "no_such_endpoint"})

        def do_GET(self):
            self._route("GET")

        def do_POST(self):
            self._route("POST")

    return Handler


def build_server(port: int, mock_url: str, backend_url: str | None,
                 state_path: Path = DEFAULT_STATE_PATH, host: str = "127.0.0.1",
                 static_dir: Path = STATIC_DIR) -> ThreadingHTTPServer:
    app = App(Upstream(mock_url), Upstream(backend_url) if backend_url else None,
              Store(FIXTURE_PATH, state_path))
    return ThreadingHTTPServer((host, port), make_handler(app, static_dir))


def main(argv=None) -> int:
    load_env_files()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8080)))
    args = parser.parse_args(argv)
    mock_url = os.environ.get("MOCK_API_URL", "http://127.0.0.1:8787")
    backend_url = os.environ.get("QWELL_BACKEND_URL") or None
    server = build_server(args.port, mock_url, backend_url)
    print(f"QWELL dashboard API on http://127.0.0.1:{args.port}  (mock API {mock_url}"
          + (f", service layer {backend_url}" if backend_url else ", fixture decisions") + ")")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
