"""HTTP service layer for the dashboard (app/server.py forwards here when QWELL_BACKEND_URL is set).

Routes:  GET /decisions   POST /decisions/{id}/approve   POST /decisions/{id}/hold   POST /chat   POST /reset   GET /health
All decisions come from pipeline.process_business, so every guardrail runs on every request.
Run:  python3 backend/service.py --port 8090   then   QWELL_BACKEND_URL=http://127.0.0.1:8090 python3 app/server.py
"""
from __future__ import annotations

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import chat as chat_mod
from . import people
from .drafting import make_drafter
from .pipeline import approve_draft, process_business
from .routing import notes_as_of

PASSED_CHECKS = ["Not on the do-not-contact list and no opt-out recorded", "Says it is from QWELL and how to opt out",
                 "Every number and date comes from the quoted evidence", "No attachment or tax ID claimed"]


class Service:
    def __init__(self, data, drafter=None):
        self.data = data
        self.drafter = drafter or make_drafter()
        self.lock = threading.RLock()

    # -- reads
    def decisions(self):
        with self.lock:
            clock = self.data.get_clock()["now"]
            all_notes = self.data.list_notes(clock)
            visible = notes_as_of(all_notes, clock)
            out = []
            for bid in sorted({n["business_id"] for n in visible}):
                process_business(self.data, bid, self.drafter)
                out.append(self._present(bid, visible))
            if people.supported(self.data):  # Alex (P-ALEX) needs the data layer's gifts, preferences and story
                out.extend(people.present_all(self.data, clock))
            payload = {"source": "agent", "as_of": clock, "mock_api_reachable": True, "decisions": out}
            if hasattr(self.data, "get_operational_metrics"):
                payload["metrics"] = self.data.get_operational_metrics(clock)
            return payload

    def _present(self, bid, visible_notes):
        d = dict(self.data.get_relationship(bid))
        biz = self.data.get_business(bid)
        by_id = {n["note_id"]: n for n in visible_notes}
        d["subtitle"] = " · ".join(x for x in (biz.get("city"), (biz.get("partner_status") or "").replace("_", " ")) if x)
        d["evidence"] = [dict(e, at=by_id[e["source_id"]]["at"], from_role=by_id[e["source_id"]].get("from_role"),
                              public_source=by_id[e["source_id"]].get("source_id")) for e in d["evidence"] if e["source_id"] in by_id]
        d["audit_history"] = self.data.audit_history(bid)
        draft = self.data.latest_draft(bid)
        if draft and d["routing"] == "ready_for_review":
            d["draft"] = {"subject": draft["subject"], "body": draft["body"], "checks": PASSED_CHECKS}
            d["outreach"] = {"to": draft["to"], "channel": "email", "purpose": "direct_reply", "related_id": draft["trigger_source_id"]}
            d["approval_status"] = draft["status"] if draft["status"] in ("approved", "held") else d["approval_status"]
        if self.data.outbox_record(bid):
            d["outbox"] = self.data.outbox_record(bid)
        return d

    # -- writes
    def approve(self, rid, body):
        with self.lock:
            if rid in people.PEOPLE and people.supported(self.data):
                return people.approve(self.data, rid, body)
            draft = self.data.latest_draft(rid)
            if not draft:
                return 409, {"refused": True, "reason": "not_draft_eligible",
                             "message": "This relationship has no draft to approve. A person decides first."}
            if draft["status"] == "approved" and self.data.outbox_record(rid):
                return 200, {"idempotent": True, "outbox": self.data.outbox_record(rid),
                             "message": "Already approved. Nothing new was recorded."}
            subject, text = (body.get("subject") or "").strip(), (body.get("body") or "").strip()
            original = (draft["subject"], draft["body"])
            if subject or text:
                self.data.update_draft(draft["draft_id"], subject or None, text or None)
            result = approve_draft(self.data, draft["draft_id"])
            if result["status"] == "blocked":
                self.data.update_draft(draft["draft_id"], *original)  # a rejected edit must not stick
                reason = result["reason"]
                code = "placeholder_left" if "placeholder" in reason else (
                    "preference_changed" if "ontact" in reason or "ptedout" in reason or "pted out" in reason else "blocked_by_guardrail")
                return 409, {"refused": True, "reason": code, "message": reason}
            return 201, {"outbox": self.data.outbox_record(rid)}

    def hold(self, rid, body):
        with self.lock:
            draft = self.data.latest_draft(rid)
            if not draft:
                return 404, {"error": "not_found"}
            if draft["status"] == "approved":
                return 409, {"error": "already_approved"}
            self.data.set_draft_status(draft["draft_id"], "held")
            note = (body.get("note") or "").strip() or None
            self.data.append_audit(rid, "held", "person", note, dedupe_key=f"{rid}|held|{draft['draft_id']}")
            return 200, {"approval_status": "held"}

    def chat(self, body):
        return chat_mod.answer(body.get("question", ""), self.decisions()["decisions"])

    def reset(self):
        with self.lock:
            self.data.reset_state()
            return {"ok": True}


def make_handler(service: Service):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, status, payload):
            raw = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                return json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return {}

        def do_GET(self):
            try:
                if self.path == "/health":
                    return self._send(200, {"ok": True})
                if self.path == "/decisions":
                    return self._send(200, service.decisions())
                self._send(404, {"error": "no_such_endpoint"})
            except Exception as e:  # fail closed and loud, never a half answer
                self._send(502, {"error": "agent_error", "message": str(e)})

        def do_POST(self):
            try:
                body = self._body()
                m = re.fullmatch(r"/decisions/([^/]+)/(approve|hold)", self.path)
                if m:
                    fn = service.approve if m.group(2) == "approve" else service.hold
                    return self._send(*fn(m.group(1), body))
                if self.path == "/chat":
                    return self._send(200, service.chat(body))
                if self.path == "/reset":
                    return self._send(200, service.reset())
                self._send(404, {"error": "no_such_endpoint"})
            except Exception as e:
                self._send(502, {"error": "agent_error", "message": str(e)})

    return H


def serve(service, port=8090):
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(service))
    print(f"QWELL agent service on http://127.0.0.1:{port}  (drafter: {service.drafter.generated_by})")
    srv.serve_forever()
