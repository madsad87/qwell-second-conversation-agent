"""Service functions named exactly as the future MCP tools in MCP_ROADMAP.md. Plain Python, no MCP server.

Each takes the running `Service` first and returns a JSON-serialisable dict. They read the same CONTRACT.md decision
objects the dashboard and chat use, return evidence (quote, date, source) with every answer, and cannot get past
the guardrails: nothing here approves or sends; only a person approves outreach (POST /decisions/{id}/approve).
"""
from __future__ import annotations

from . import chat as chat_mod
from . import guardrails

OPEN = ("ready_for_review", "needs_judgment")  # routings that wait on a person


def _decisions(service):
    return service.decisions()


def _find(service, relationship_id):
    result = _decisions(service)
    d = next((x for x in result["decisions"] if x["relationship_id"] == relationship_id), None)
    return result, d


def _not_found(relationship_id):
    return {"error": "not_found", "relationship_id": relationship_id, "evidence": []}


def _summary(d):
    return {k: d.get(k) for k in ("relationship_id", "name", "type", "stage", "routing", "decision_reason",
                                  "next_action", "owner", "due_date", "approval_status", "evidence")}


def get_director_briefing(service):
    result = _decisions(service)
    ds, clock = result["decisions"], result["as_of"]
    pending = [d for d in ds if d["routing"] in OPEN and d.get("approval_status") not in ("approved", "held")]
    due = chat_mod.due_before_friday(ds, clock)
    return {"as_of": clock, "paused": service.is_paused(),
            "needs_you": {r: [d["name"] for d in pending if d["routing"] == r] for r in OPEN},
            "due_before_friday": due["answer"],
            "suppressed": [{"name": d["name"], "why": d["decision_reason"]} for d in ds if d["routing"] == "suppressed"],
            "metrics": get_operational_metrics(service),
            "evidence": [e for d in pending for e in (d.get("evidence") or [])[-1:]]}


def list_pending_decisions(service, routing=None):
    ds = _decisions(service)["decisions"]
    items = [_summary(d) for d in ds if d["routing"] in OPEN and d.get("approval_status") not in ("approved",)
             and (routing is None or d["routing"] == routing)]
    return {"count": len(items), "decisions": items}


def get_relationship(service, relationship_id):
    _, d = _find(service, relationship_id)
    return d if d else _not_found(relationship_id)


def get_relationship_history(service, relationship_id):
    _, d = _find(service, relationship_id)
    if not d:
        return _not_found(relationship_id)
    return {"relationship_id": relationship_id, "name": d.get("name"), "audit_history": d.get("audit_history") or [],
            "outbox": d.get("outbox"), "evidence": d.get("evidence") or []}


def get_supporting_evidence(service, relationship_id):
    _, d = _find(service, relationship_id)
    if not d:
        return _not_found(relationship_id)
    return {"relationship_id": relationship_id, "name": d.get("name"), "evidence": d.get("evidence") or []}


def list_upcoming_followups(service, before=None):
    """Open follow-ups with a due date, soonest first; `before` (YYYY-MM-DD) keeps those due on or before it."""
    ds = _decisions(service)["decisions"]
    items = sorted((_summary(d) for d in ds if d.get("due_date") and d["routing"] != "suppressed"
                    and d.get("approval_status") != "approved" and (before is None or d["due_date"][:10] <= before)),
                   key=lambda d: d["due_date"])
    return {"count": len(items), "followups": items}


def explain_suppression(service, relationship_id):
    _, d = _find(service, relationship_id)
    if not d:
        return _not_found(relationship_id)
    if d["routing"] != "suppressed":
        return {"relationship_id": relationship_id, "suppressed": False, "routing": d["routing"],
                "why": d.get("decision_reason"), "evidence": d.get("evidence") or []}
    return {"relationship_id": relationship_id, "suppressed": True, "why": d.get("decision_reason"),
            "opt_out": service.data.get_local_opt_out(relationship_id), "evidence": d.get("evidence") or []}


def get_contact_permissions(service, relationship_id):
    _, d = _find(service, relationship_id)
    if not d:
        return _not_found(relationship_id)
    return {"relationship_id": relationship_id, "contact_permissions": d.get("contact_permissions") or {},
            "suppressed": d["routing"] == "suppressed", "opt_out": service.data.get_local_opt_out(relationship_id),
            "evidence": d.get("evidence") or []}


def create_draft(service, relationship_id):
    """Prepares (or returns the existing) draft through the normal pipeline. Never approves or sends."""
    if service.is_paused():
        return {"refused": True, "reason": "paused", "relationship_id": relationship_id, "evidence": []}
    _, d = _find(service, relationship_id)  # running the pipeline drafts every eligible relationship once
    if not d:
        return _not_found(relationship_id)
    if not d.get("draft"):
        return {"refused": True, "reason": "not_draft_eligible", "routing": d["routing"],
                "why": d.get("decision_reason"), "relationship_id": relationship_id, "evidence": d.get("evidence") or []}
    return {"relationship_id": relationship_id, "draft": d["draft"], "approval_status": d.get("approval_status"),
            "note": "Prepared only. A person approves it in the dashboard.", "evidence": d.get("evidence") or []}


def update_draft(service, relationship_id, subject=None, body=None):
    """Edits a draft that is waiting for review. The edit must pass the same draft rules approval checks."""
    _, d = _find(service, relationship_id)
    if not d:
        return _not_found(relationship_id)
    draft = service.data.latest_draft(relationship_id)
    if not draft or not d.get("draft"):
        return {"refused": True, "reason": "not_draft_eligible", "relationship_id": relationship_id,
                "evidence": d.get("evidence") or []}
    if draft["status"] == "approved":
        return {"refused": True, "reason": "already_approved", "relationship_id": relationship_id,
                "evidence": d.get("evidence") or []}
    new_subject, new_body = (subject or draft["subject"]).strip(), (body or draft["body"]).strip()
    problems = guardrails.validate_draft(new_body, new_subject, guardrails.allowed_facts(d))
    if problems:
        return {"refused": True, "reason": "draft_rule_broken", "problems": problems,
                "relationship_id": relationship_id, "evidence": d.get("evidence") or []}
    with service.lock:
        service.data.update_draft(draft["draft_id"], subject and new_subject, body and new_body)
    return {"relationship_id": relationship_id, "draft": {"subject": new_subject, "body": new_body},
            "evidence": d.get("evidence") or []}


def export_relationships(service, format="json"):
    as_of, rows = service.export_rows()
    if format == "csv":
        return {"as_of": as_of, "format": "csv", "csv": service.export("csv")[2].decode("utf-8")}
    return {"as_of": as_of, "count": len(rows), "rows": rows}


def get_operational_metrics(service):
    """Measured from stored state, never hard-coded. Duplicate-gift counts wait on the data layer."""
    ds = _decisions(service)["decisions"]
    counts = service.data.count_records()
    return {"relationships_processed": len(ds),
            "outreach_suppressed": sum(d["routing"] == "suppressed" for d in ds),
            "drafts_prepared": counts.get("drafts", 0),
            "approvals_recorded": counts.get("approvals", 0),
            "tasks": counts.get("tasks", 0),
            "opt_outs_recorded": counts.get("opt_outs", 0),
            "decisions_needing_human": sum(d["routing"] == "needs_judgment" for d in ds),
            "duplicates_prevented": None,
            "duplicates_prevented_note": "Not measured yet: needs the data layer's gift de-duplication."}


TOOLS = {f.__name__: f for f in (
    get_director_briefing, list_pending_decisions, get_relationship, get_relationship_history, get_supporting_evidence,
    list_upcoming_followups, explain_suppression, get_contact_permissions, create_draft, update_draft,
    export_relationships, get_operational_metrics)}
