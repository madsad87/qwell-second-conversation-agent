"""In-memory stand-in for Anil's data layer. Implements the AGENT_INTERFACE.md functions the agent calls,
including the idempotency rules, so the agent can be tested without the mock API or a database."""
import json
from pathlib import Path

FIX = Path(__file__).parent / "fixtures"


class FakeData:
    def __init__(self, clock="2026-12-14T10:00:00-06:00"):
        self.clock = clock
        self.notes = json.loads((FIX / "notes.json").read_text())
        self.businesses = json.loads((FIX / "businesses.json").read_text())
        self.opt_outs, self.drafts, self.approvals, self.tasks, self.decisions = {}, {}, {}, {}, {}
        self.audit, self.outbox, self.records = {}, [], {}

    # reads
    def get_clock(self):
        return {"now": self.clock}

    def get_business(self, bid):
        return self.businesses[bid]

    def list_notes(self, as_of, business_id=None):  # real layer returns clock-filtered; agent filters again anyway
        return [n for n in self.notes if business_id in (None, n["business_id"])]

    def get_local_opt_out(self, bid):
        return self.opt_outs.get(bid)

    def get_draft_for(self, rid, trigger):
        return next((d for d in self.drafts.values() if (d["relationship_id"], d["trigger_source_id"]) == (rid, trigger)), None)

    def get_draft(self, draft_id):
        return self.drafts.get(draft_id)

    def get_relationship(self, rid):
        return self.decisions.get(rid)

    # idempotent writes
    def record_opt_out(self, bid, source_id, quote, noted_at, by):
        if bid in self.opt_outs:
            return False
        self.opt_outs[bid] = {"source_id": source_id, "quote": quote, "noted_at": noted_at, "by": by}
        return True

    def save_decision(self, decision):
        self.decisions[decision["relationship_id"]] = decision

    def save_draft(self, rid, trigger, to, subject, body, generated_by):
        existing = self.get_draft_for(rid, trigger)
        if existing:
            return existing["draft_id"]
        did = len(self.drafts) + 1
        self.drafts[did] = {"draft_id": did, "relationship_id": rid, "trigger_source_id": trigger, "to": to,
                            "subject": subject, "body": body, "generated_by": generated_by, "status": "draft"}
        return did

    def update_draft(self, draft_id, subject=None, body=None):
        self.drafts[draft_id].update({k: v for k, v in (("subject", subject), ("body", body)) if v is not None})

    def save_task(self, rid, source_id, action, owner, due):
        self.tasks[(rid, source_id)] = {"action": action, "owner": owner, "due_date": due}

    def record_approval(self, draft_id, by):
        self.approvals.setdefault(draft_id, {"approved_by": by})
        self.drafts[draft_id]["status"] = "approved"
        return draft_id

    def append_audit(self, rid, event, by, detail=None, dedupe_key=None):
        self.audit.setdefault(dedupe_key or f"{rid}|{event}|{detail}", {"rid": rid, "event": event, "by": by, "detail": detail})

    def post_outbox(self, draft_id, purpose="direct_reply"):
        d = self.drafts[draft_id]
        if any(o["draft_id"] == draft_id for o in self.outbox):  # same draft never recorded twice
            return {"status": "recorded_not_sent", "outbox_id": "dup", "warnings": []}
        self.outbox.append({"draft_id": draft_id, "to": d["to"], "purpose": purpose})
        oid = f"OB-{len(self.outbox):04d}"
        self.records[d["relationship_id"]] = {"id": oid, "status": "recorded_not_sent", "warnings": []}
        d["status"] = "approved"
        return {"status": "recorded_not_sent", "outbox_id": oid, "warnings": []}

    # helpers the Service layer uses (stopgap_data has the same ones)
    def latest_draft(self, rid):
        mine = [d for d in self.drafts.values() if d["relationship_id"] == rid]
        return mine[-1] if mine else None

    def set_draft_status(self, draft_id, status):
        self.drafts[draft_id]["status"] = status

    def audit_history(self, rid):
        return [dict(at=self.clock, event=a["event"], by=a["by"], detail=a["detail"]) for a in self.audit.values() if a["rid"] == rid]

    def outbox_record(self, rid):
        return self.records.get(rid)

    def count_records(self):
        return {"drafts": len(self.drafts), "approvals": len(self.approvals), "tasks": len(self.tasks),
                "opt_outs": len(self.opt_outs), "audit": len(self.audit), "decisions": len(self.decisions)}

    def get_paused(self):
        return getattr(self, "paused", False)

    def set_paused(self, value):
        self.paused = bool(value)

    def reset_state(self):
        self.__init__(self.clock)
        self.paused = False
