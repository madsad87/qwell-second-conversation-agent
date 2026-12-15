"""STOPGAP data layer so the agent can run end to end tonight. Anil's real data layer replaces this file:
implement the same methods (see AGENT_INTERFACE.md) and pass it to Service instead of StopgapData.

Reads the mock API over HTTP and the pack's CSV files; keeps its own state in one JSON file (opt-outs, drafts,
approvals, tasks, decisions, audit). Standard library only.
"""
from __future__ import annotations

import csv
import json
import os
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[2]
MOCK_API_URL = os.environ.get("MOCK_API_URL", "http://127.0.0.1:8787").rstrip("/")
PACK = Path(os.environ.get("STARTER_PACK_DIR", ROOT.parent / "starter-pack"))
STATE_PATH = Path(os.environ.get("QWELL_AGENT_STATE", ROOT / "backend" / "state.json"))


def _http(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(MOCK_API_URL + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, (json.loads(raw) if raw else None)


def _empty():
    return {"opt_outs": {}, "drafts": {}, "approvals": {}, "tasks": {}, "decisions": {}, "audit": {}, "outbox": {}, "next_draft": 1}


class StopgapData:
    def __init__(self, state_path: Path = STATE_PATH):
        self.lock = threading.RLock()
        self.state_path = Path(state_path)
        self.s = json.loads(self.state_path.read_text()) if self.state_path.is_file() else _empty()
        self._businesses = None

    # --- persistence
    def _save(self):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.s, indent=2))
        tmp.replace(self.state_path)

    def reset_state(self):
        with self.lock:
            self.s = _empty()
            if self.state_path.is_file():
                self.state_path.unlink()

    # --- reads
    def get_clock(self):
        return {"now": _http("GET", "/clock")[1]["now"]}

    def _load_businesses(self):
        if self._businesses is None:
            dnc = {r["entity_id"] for r in csv.DictReader(open(PACK / "data/fundraising/do_not_contact.csv", encoding="utf-8"))
                   if r["entity_type"] == "business"}
            biz = {}
            for rel in ("data/shared/businesses.csv", "data/fundraising/track2/prospects_extra.csv"):
                for r in csv.DictReader(open(PACK / rel, encoding="utf-8")):
                    biz[r["business_id"]] = {"business_id": r["business_id"], "name": r["name"], "public_email": r.get("public_email"),
                                             "city": r.get("city"), "partner_status": r.get("partner_status"),
                                             "on_dnc_list": r["business_id"] in dnc}
            self._businesses = biz
        return self._businesses

    def get_business(self, bid):
        return self._load_businesses()[bid]

    def list_notes(self, as_of, business_id=None):
        notes = _http("GET", "/fundraising/prospect-notes")[1]["notes"]  # not clock-filtered; the agent filters
        return [n for n in notes if business_id in (None, n["business_id"])]

    def get_local_opt_out(self, bid):
        return self.s["opt_outs"].get(bid)

    def get_draft(self, draft_id):
        return self.s["drafts"].get(str(draft_id))

    def get_draft_for(self, rid, trigger):
        return next((d for d in self.s["drafts"].values() if (d["relationship_id"], d["trigger_source_id"]) == (rid, trigger)), None)

    def latest_draft(self, rid):
        mine = [d for d in self.s["drafts"].values() if d["relationship_id"] == rid]
        return mine[-1] if mine else None

    def get_relationship(self, rid):
        return self.s["decisions"].get(rid)

    def audit_history(self, rid):
        return [dict(at=a["at"], event=a["event"], by=a["by"], detail=a.get("detail")) for a in self.s["audit"].values() if a["rid"] == rid]

    def outbox_record(self, rid):
        return self.s["outbox"].get(rid)

    def count_records(self):
        return {k: len(self.s[k]) for k in ("drafts", "approvals", "tasks", "opt_outs", "audit", "decisions")}

    # --- pause flag, kept in the state file so it survives a restart; reset_state clears it
    def get_paused(self):
        return bool(self.s.get("paused"))

    def set_paused(self, value):
        with self.lock:
            self.s["paused"] = bool(value)
            self._save()

    # --- idempotent writes
    def record_opt_out(self, bid, source_id, quote, noted_at, by):
        with self.lock:
            if bid in self.s["opt_outs"]:
                return False
            self.s["opt_outs"][bid] = {"source_id": source_id, "quote": quote, "noted_at": noted_at, "by": by}
            self._save()
            return True

    def save_decision(self, decision):
        with self.lock:
            self.s["decisions"][decision["relationship_id"]] = decision
            self._save()

    def save_draft(self, rid, trigger, to, subject, body, generated_by):
        with self.lock:
            existing = self.get_draft_for(rid, trigger)
            if existing:
                return existing["draft_id"]
            did = self.s["next_draft"]
            self.s["next_draft"] += 1
            self.s["drafts"][str(did)] = {"draft_id": did, "relationship_id": rid, "trigger_source_id": trigger, "to": to,
                                          "subject": subject, "body": body, "generated_by": generated_by, "status": "draft"}
            self._save()
            return did

    def update_draft(self, draft_id, subject=None, body=None):
        with self.lock:
            d = self.s["drafts"][str(draft_id)]
            if subject is not None:
                d["subject"] = subject
            if body is not None:
                d["body"] = body
            self._save()

    def set_draft_status(self, draft_id, status):
        with self.lock:
            self.s["drafts"][str(draft_id)]["status"] = status
            self._save()

    def save_task(self, rid, source_id, action, owner, due):
        with self.lock:
            self.s["tasks"][f"{rid}|{source_id}"] = {"action": action, "owner": owner, "due_date": due}
            self._save()

    def record_approval(self, draft_id, by):
        with self.lock:
            self.s["approvals"].setdefault(str(draft_id), {"approved_by": by})
            self._save()
            return draft_id

    def append_audit(self, rid, event, by, detail=None, dedupe_key=None):
        with self.lock:
            key = dedupe_key or f"{rid}|{event}|{detail}"
            if key not in self.s["audit"]:
                self.s["audit"][key] = {"rid": rid, "at": self.get_clock()["now"], "event": event, "by": by, "detail": detail}
                self._save()

    def post_outbox(self, draft_id, purpose="direct_reply"):
        with self.lock:
            d = self.s["drafts"][str(draft_id)]
            rid = d["relationship_id"]
            if d["status"] == "approved" and rid in self.s["outbox"]:  # never record the same draft twice
                o = self.s["outbox"][rid]
                return {"status": o["status"], "outbox_id": o["id"], "warnings": o.get("warnings", [])}
            status, res = _http("POST", "/outbox", {"to": d["to"], "channel": "email", "purpose": purpose,
                                                    "related_id": d["trigger_source_id"], "subject": d["subject"], "body": d["body"]})
            if status == 201:
                self.s["outbox"][rid] = {"id": res["id"], "status": res["status"], "at": res.get("at"), "warnings": res.get("warnings", [])}
                d["status"] = "approved"
                self._save()
                return {"status": res["status"], "outbox_id": res["id"], "warnings": res.get("warnings", [])}
            return {"status": "suppressed", "reason": (res or {}).get("detail") or (res or {}).get("reason") or f"HTTP {status}"}
