"""Keeps the dashboard in step with the agent layer in ``backend/qwell_agent``.

The dashboard's decision objects still come from the fixture (they carry the
plain-language copy, drafts and outreach details). On every read and again
right before approval, each business is re-routed by the agent's own rules
(``route_business``) on the live prospect notes as of the scenario clock, and
every draft is checked by the agent's ``validate_draft``.

Disagreements fail closed: the stricter routing wins
(suppressed > needs_judgment > scheduled_later > ready_for_review), so the
dashboard can never offer a draft the agent would hold back.
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"

STRICTNESS = {"ready_for_review": 0, "scheduled_later": 1, "needs_judgment": 2, "suppressed": 3}


def load_agent():
    """Returns (routing, guardrails) from the agent layer, or None if it can't be imported."""
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))
    try:
        from qwell_agent import guardrails, routing  # noqa: PLC0415
    except Exception:  # pragma: no cover - only when backend/ is missing or broken
        return None
    return routing, guardrails


def agent_route(agent, decision: dict, notes: list[dict], clock: str) -> dict | None:
    """The agent's own routing for a business decision, or None for people (Alex) and unknowns."""
    business = decision.get("business")
    if not agent or not business:
        return None
    routing, _ = agent
    visible = routing.notes_as_of([n for n in notes if n.get("business_id") == business["business_id"]], clock)
    return routing.route_business(business, visible, clock, routing.local_opt_out_from(visible))


def reconcile(decision: dict, routed: dict | None) -> dict:
    """Applies the agent's routing to a dashboard decision, failing closed. Mutates and returns it."""
    if routed is None:
        return decision
    mine = decision.get("routing")
    theirs = routed["routing"]
    decision["agent_check"] = {
        "routing": theirs,
        "decision_reason": routed.get("decision_reason"),
        "due_date": routed.get("due_date"),
        "draft_eligible": bool(routed.get("draft_eligible")),
        "agrees": theirs == mine,
    }
    if STRICTNESS.get(theirs, 2) > STRICTNESS.get(mine, 2):
        decision.update(
            routing=theirs,
            decision_reason=routed.get("decision_reason") or decision.get("decision_reason"),
            next_action=routed.get("next_action") or decision.get("next_action"),
            due_date=routed.get("due_date"),
            draft_eligible=False,
        )
        if STRICTNESS.get(theirs, 2) >= 2:  # suppressed or needs judgment: no message exists
            decision.pop("draft", None)
            decision.pop("outreach", None)
    elif not routed.get("draft_eligible"):
        decision["draft_eligible"] = False
    return decision


def draft_problems(agent, decision: dict, subject: str, body: str) -> list[str]:
    """The agent's draft rules (QWELL named, opt-out line, no invented numbers, no attachment claims...)."""
    if not agent:
        return ["agent_rules_unavailable"]
    _, guardrails = agent
    facts = guardrails.allowed_facts({
        "evidence": [{"quote": e["quote"]} for e in decision.get("evidence", [])],
        "next_action": decision.get("next_action"),
        "due_date": decision.get("due_date"),
    })
    return guardrails.validate_draft(body, subject, facts)


PROBLEM_WORDS = {
    "empty_draft": "the subject or message is empty",
    "missing_qwell_attribution": "it doesn't say it's from QWELL",
    "missing_opt_out_line": "it has no way to opt out (for example \"Reply STOP\")",
    "tax_id_or_ein_mentioned": "it mentions a tax ID",
    "unsupplied_url": "it has a link nobody supplied",
    "claims_attachment_that_does_not_exist": "it mentions an attachment that hasn't been created and checked",
    "agent_rules_unavailable": "the draft rules couldn't be loaded",
}


def explain(problems: list[str]) -> str:
    parts = []
    for p in problems:
        if p.startswith("number_not_in_evidence:"):
            parts.append(f"{p.split(':', 1)[1]} isn't in the evidence")
        else:
            parts.append(PROBLEM_WORDS.get(p, p))
    return "This draft breaks a rule: " + "; ".join(parts) + "."
