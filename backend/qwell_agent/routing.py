"""Routing: notes (+ local opt-out, do-not-contact) in, one CONTRACT.md decision object out.

Precedence (first match wins): suppressed > needs_judgment > scheduled_for_later > ready_for_review.
Anything unclear fails closed to needs_judgment. Notes after the scenario clock are ignored.
"""
from __future__ import annotations

import datetime as dt
from typing import List, Optional

from .classify import classify_note, note_date
from .guardrails import PURPOSES, contact_blocked

DIRECTOR = "Executive Director"
MIN_SPONSOR_TIER_NOTE = "Sponsorship terms are decided by the Executive Director"


def notes_as_of(notes: List[dict], clock_iso: str) -> List[dict]:
    """The prospect-notes endpoint is NOT clock-filtered, so every consumer filters here."""
    now = dt.datetime.fromisoformat(clock_iso)
    return sorted((n for n in notes if dt.datetime.fromisoformat(n["at"]) <= now), key=lambda n: n["at"])


def evidence_for(note: dict) -> dict:
    return {"quote": note["text"], "date": note["at"][:10], "source_id": note["note_id"]}


def local_opt_out_from(notes: List[dict]) -> Optional[dict]:
    """The opt-out this system must record itself (the mock outbox will not know about it)."""
    for n in notes:
        if classify_note(n)["category"] == "opt_out":
            return {"source_id": n["note_id"], "quote": n["text"], "noted_at": n["at"]}
    return None


def route_business(business: dict, notes: List[dict], clock_iso: str, stored_opt_out: Optional[dict] = None) -> dict:
    notes = notes_as_of([n for n in notes if n["business_id"] == business["business_id"]], clock_iso)
    opt_out = stored_opt_out or local_opt_out_from(notes)
    on_dnc = bool(business.get("on_dnc_list"))
    classified = [(n, classify_note(n)) for n in notes]

    base = {
        "relationship_id": business["business_id"], "type": "business", "name": business["name"],
        "stage": "introduced", "routing": "needs_judgment", "decision_reason": "", "evidence": [],
        "contact_permissions": {p: "no_record" for p in PURPOSES}, "next_action": None,
        "owner": DIRECTOR, "due_date": None, "draft_eligible": False, "approval_status": "none",
        "audit_history": [],
    }

    blocked, why = contact_blocked(opt_out, on_dnc)
    if blocked:
        trigger = [n for n, c in classified if c["category"] == "opt_out"] or notes[-1:]
        return {**base, "stage": "suppressed", "routing": "suppressed",
                "decision_reason": why + "; no message generated",
                "evidence": [evidence_for(n) for n in trigger],
                "contact_permissions": {p: "opted_out" for p in PURPOSES}, "next_action": "None. Do not contact."}

    if not classified:
        return {**base, "decision_reason": "No notes on or before the scenario clock"}

    human = [(n, c) for n, c in classified if c["needs_human"]]
    if human:
        n, c = human[-1]
        stage = "terms" if c["category"] == "request_for_terms" else "curious"
        return {**base, "stage": stage, "decision_reason": c["reason"],
                "evidence": [evidence_for(x) for x, _ in human],
                "next_action": "Decide how to answer; original message attached. No draft generated."}

    later = [(n, c) for n, c in classified if c["category"] == "scheduled_later"]
    if later:
        n, c = later[-1]
        return {**base, "routing": "scheduled_later", "decision_reason": c["reason"], "evidence": [evidence_for(n)],
                "next_action": "Check back on " + c["due_date"], "due_date": c["due_date"]}

    asks = [(n, c) for n, c in classified if c["category"] == "request_for_material"]
    if asks:
        n, c = asks[-1]
        context = [x for x, k in classified if k["category"] == "context" and x["note_id"] != n["note_id"]]
        if not business.get("public_email"):
            return {**base, "decision_reason": "Asked for material, but we have no contact address; a person should decide",
                    "evidence": [evidence_for(n)]}
        what = c["asks_for"] or "the material they asked for"
        return {**base, "stage": "curious", "routing": "ready_for_review", "decision_reason": c["reason"],
                "evidence": [evidence_for(x) for x in context] + [evidence_for(n)],
                "next_action": "Send " + what, "due_date": c["due_date"], "draft_eligible": True}

    return {**base, "decision_reason": "No clear ask or request yet; a person should decide what happens next",
            "evidence": [evidence_for(n) for n in notes[-1:]]}
