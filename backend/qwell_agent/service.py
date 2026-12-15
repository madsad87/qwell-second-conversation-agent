"""HTTP service layer for the dashboard (app/server.py forwards here when QWELL_BACKEND_URL is set).

Routes:  GET /decisions   POST /decisions/{id}/approve   POST /decisions/{id}/hold   POST /chat   POST /reset   GET /health
         POST /process   GET /export[?format=csv]   POST /pause   POST /resume
All decisions come from pipeline.process_business, so every guardrail runs on every request.
While paused, nothing is created (no drafts, tasks, opt-outs, approvals); reads show the last stored decisions.
Run:  python3 backend/service.py --port 8090   then   QWELL_BACKEND_URL=http://127.0.0.1:8090 python3 app/server.py
"""
from __future__ import annotations

import csv
import io
import json
import re
import threading
import urllib.parse
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import chat as chat_mod
from . import people
from .drafting import make_drafter
from .claude_chat import make_chat
from .pipeline import approve_draft, process_business
from .routing import notes_as_of, route_business

PASSED_CHECKS = ["Not on the do-not-contact list and no opt-out recorded", "Says it is from QWELL and how to opt out",
                 "Every number and date comes from the quoted evidence", "No attachment or tax ID claimed"]
ROUTINGS = ("ready_for_review", "needs_judgment", "scheduled_later", "suppressed")
COUNTED = ("drafts", "approvals", "tasks", "opt_outs")  # what POST /process reports as created vs already existing
EXPORT_FIELDS = ("relationship_id", "name", "type", "stage", "routing", "decision_reason", "evidence_sources",
                 "public_sources", "contact_permissions", "next_action", "owner", "due_date", "approval_status")
PAUSED = {"refused": True, "reason": "paused",
          "message": "QWELL is paused. Resume it first; nothing was created or recorded."}


class Service:
    def __init__(self, data, drafter=None, chat=None):
        self.data = data
        self.drafter = drafter or make_drafter()
        self.claude_chat = chat if chat is not None else make_chat()  # None = rule-based answers
        self.lock = threading.RLock()

    # -- reads
    def decisions(self):
        with self.lock:
            if self.is_paused():
                return self._decisions_read_only()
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

    def _present(self, bid, visible_notes, decision=None):
        d = dict(decision or self.data.get_relationship(bid))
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
            if self.is_paused():
                return 409, dict(PAUSED)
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
        with self.lock:
            result = self.decisions()
            notes = notes_as_of(self.data.list_notes(result["as_of"]), result["as_of"])
        # Claude is called outside the lock so a slow answer never blocks the queue.
        return chat_mod.answer(body.get("question", ""), result["decisions"], notes=notes, clock=result["as_of"],
                               claude=self.claude_chat)

    def reset(self):
        with self.lock:
            self.data.reset_state()
            self._paused = False  # only used when the data layer cannot persist the flag itself
            return {"ok": True}

    # -- pause control: persisted by the data layer (StopgapData keeps it in its state file) so it survives a restart
    def is_paused(self):
        get = getattr(self.data, "get_paused", None)
        return bool(get()) if get else getattr(self, "_paused", False)

    def _set_paused(self, value):
        setter = getattr(self.data, "set_paused", None)
        if setter:
            setter(value)
        else:
            self._paused = value

    def pause(self):
        with self.lock:
            was = self.is_paused()
            self._set_paused(True)
            return {"paused": True, "changed": not was}

    def resume(self):
        with self.lock:
            was = self.is_paused()
            self._set_paused(False)
            return {"paused": False, "changed": was}

    def health(self):
        return {"ok": True, "paused": self.is_paused()}

    def _decisions_read_only(self):
        """While paused: show the last stored decision (or a pure, unsaved routing) and write nothing."""
        clock = self.data.get_clock()["now"]
        visible = notes_as_of(self.data.list_notes(clock), clock)
        out = []
        for bid in sorted({n["business_id"] for n in visible}):
            decision = self.data.get_relationship(bid) or route_business(
                self.data.get_business(bid), visible, clock, self.data.get_local_opt_out(bid))
            out.append(self._present(bid, visible, decision))
        if people.supported(self.data):
            out.extend(people.present_all(self.data, clock, write=False))
        return {"source": "agent", "as_of": clock, "mock_api_reachable": True, "paused": True, "decisions": out}

    # -- reprocess + export
    def _counts(self):
        counts = self.data.count_records()
        return {k: int(counts.get(k, 0)) for k in COUNTED}

    def process(self):
        """Reprocess everything at the current clock. Safe to repeat: the second run creates nothing."""
        with self.lock:
            if self.is_paused():
                return 409, dict(PAUSED, created=dict.fromkeys(COUNTED, 0))
            before = self._counts()
            result = self.decisions()
            after = self._counts()
            routing = Counter(d["routing"] for d in result["decisions"])
            return 200, {"as_of": result["as_of"], "relationships_processed": len(result["decisions"]),
                         "routing": {k: routing.get(k, 0) for k in ROUTINGS},
                         "created": {k: after[k] - before[k] for k in COUNTED}, "already_existing": before}

    def export_rows(self):
        with self.lock:
            result = self.decisions()
        rows = []
        for d in result["decisions"]:
            ev = d.get("evidence") or []
            rows.append({
                "relationship_id": d["relationship_id"], "name": d.get("name"), "type": d.get("type"),
                "stage": d.get("stage"), "routing": d.get("routing"), "decision_reason": d.get("decision_reason"),
                "evidence_sources": [f"{e.get('source_id')} ({e.get('date')})" for e in ev],
                "public_sources": sorted({e["public_source"] for e in ev if e.get("public_source")}),
                "contact_permissions": d.get("contact_permissions") or {},
                "next_action": d.get("next_action"), "owner": d.get("owner"), "due_date": d.get("due_date"),
                "approval_status": d.get("approval_status")})
        return result["as_of"], rows

    def export(self, fmt="json"):
        """Returns (status, content_type, bytes). One row per relationship, all values read from state."""
        fmt = (fmt or "json").lower()
        if fmt not in ("json", "csv"):
            return 400, "application/json", json.dumps({"error": "bad_format", "allowed": ["json", "csv"]}).encode()
        as_of, rows = self.export_rows()
        if fmt == "json":
            return 200, "application/json", json.dumps({"as_of": as_of, "count": len(rows), "rows": rows}).encode()
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=EXPORT_FIELDS, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, evidence_sources="; ".join(r["evidence_sources"]),
                            public_sources="; ".join(r["public_sources"]),
                            contact_permissions="; ".join(f"{k}={v}" for k, v in r["contact_permissions"].items())))
        return 200, "text/csv; charset=utf-8", buf.getvalue().encode("utf-8")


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

        def _send_raw(self, status, ctype, raw, filename=None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            try:
                parts = urllib.parse.urlsplit(self.path)
                if parts.path == "/export":
                    fmt = (urllib.parse.parse_qs(parts.query).get("format") or ["json"])[0]
                    status, ctype, raw = service.export(fmt)
                    return self._send_raw(status, ctype, raw, "qwell-relationships.csv" if ctype.startswith("text/csv") else None)
                if self.path == "/health":
                    return self._send(200, service.health())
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
                if self.path == "/process":
                    return self._send(*service.process())
                if self.path in ("/pause", "/resume"):
                    return self._send(200, service.pause() if self.path == "/pause" else service.resume())
                self._send(404, {"error": "no_such_endpoint"})
            except Exception as e:
                self._send(502, {"error": "agent_error", "message": str(e)})

    return H


def serve(service, port=8090):
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(service))
    print(f"QWELL agent service on http://127.0.0.1:{port}  (drafter: {service.drafter.generated_by})")
    srv.serve_forever()
