"""Orchestration. Talks ONLY to a `data` object implementing AGENT_INTERFACE.md (Anil's layer, or tests' FakeData).

process_business: ingest -> route -> (guardrail check) -> draft -> (validate) -> save.  Idempotent.
approve_draft:    recompute from fresh state -> second guardrail check -> validate edited text -> approve -> outbox.
"""
from __future__ import annotations

from . import guardrails
from .drafting import TemplateDrafter
from .routing import local_opt_out_from, notes_as_of, route_business


def process_business(data, business_id: str, drafter=None, fallback=None) -> dict:
    drafter = drafter or TemplateDrafter()
    fallback = fallback or TemplateDrafter()
    clock = data.get_clock()["now"]
    business = data.get_business(business_id)
    notes = notes_as_of(data.list_notes(clock, business_id), clock)

    opt = local_opt_out_from(notes)
    if opt and data.record_opt_out(business_id, opt["source_id"], opt["quote"], opt["noted_at"], "system"):
        data.append_audit(business_id, "suppressed", "system", opt["source_id"], dedupe_key=f"{business_id}|optout|{opt['source_id']}")

    decision = route_business(business, notes, clock, data.get_local_opt_out(business_id))
    out = {"relationship_id": business_id, "routing": decision["routing"], "draft_id": None, "violations": []}

    event_note = decision["evidence"][-1]["source_id"] if decision["evidence"] else "none"
    data.append_audit(business_id, "routed", "system", decision["routing"],
                      dedupe_key=f"{business_id}|routed|{decision['routing']}|{event_note}")

    if decision["draft_eligible"]:
        ok, why = guardrails.check_can_draft(decision, data.get_local_opt_out(business_id), bool(business.get("on_dnc_list")))
        if not ok:
            decision.update(routing="needs_judgment", draft_eligible=False, decision_reason=why)
            out["routing"] = "needs_judgment"
        else:
            trigger = next(n for n in notes if n["note_id"] == decision["evidence"][-1]["source_id"])
            existing = data.get_draft_for(business_id, trigger["note_id"])
            if existing:  # reprocessing never rewrites a draft a person may have edited
                out["draft_id"] = existing["draft_id"]
                decision["approval_status"] = existing["status"]
            else:
                facts = guardrails.allowed_facts(decision)
                try:
                    made = drafter.draft(decision, trigger)
                except Exception as exc:  # no key, no credits, network, refusal: never take the dashboard down
                    out["violations"] = ["drafter_error:" + type(exc).__name__]
                    made = fallback.draft(decision, trigger)
                problems = guardrails.validate_draft(made["body"], made["subject"], facts)
                if problems and drafter is not fallback:  # Claude's text broke a rule: use the plain template instead
                    out["violations"] = problems
                    made = fallback.draft(decision, trigger)
                    problems = guardrails.validate_draft(made["body"], made["subject"], facts)
                if problems:  # even the template failed: fail closed to a person
                    decision.update(routing="needs_judgment", draft_eligible=False,
                                    decision_reason="Draft failed guardrail checks: " + ", ".join(problems))
                    out.update(routing="needs_judgment", violations=problems)
                else:
                    out["draft_id"] = data.save_draft(business_id, trigger["note_id"], business["public_email"],
                                                      made["subject"], made["body"], made["generated_by"])
                    decision["approval_status"] = "draft"
                    data.save_task(business_id, trigger["note_id"], decision["next_action"], decision["owner"], decision["due_date"])
                    data.append_audit(business_id, "drafted", "system", made["generated_by"],
                                      dedupe_key=f"{business_id}|drafted|{trigger['note_id']}")
    data.save_decision(decision)
    return out


def approve_draft(data, draft_id, approved_by: str = "Executive Director") -> dict:
    draft = data.get_draft(draft_id)
    if not draft:
        return {"status": "not_found"}
    rid = draft["relationship_id"]
    business = data.get_business(rid)
    clock = data.get_clock()["now"]
    notes = notes_as_of(data.list_notes(clock, rid), clock)
    fresh = route_business(business, notes, clock, data.get_local_opt_out(rid))  # recomputed, not trusted from earlier

    ok, why = guardrails.check_can_send(fresh, data.get_local_opt_out(rid), bool(business.get("on_dnc_list")))
    if not ok:
        data.append_audit(rid, "blocked_at_approval", "system", why, dedupe_key=f"{rid}|blocked|{draft_id}|{why}")
        fresh.update(routing=fresh["routing"] if fresh["routing"] == "suppressed" else "needs_judgment", draft_eligible=False)
        data.save_decision(fresh)
        return {"status": "blocked", "reason": why}
    problems = guardrails.validate_draft(draft["body"], draft["subject"], guardrails.allowed_facts(fresh))
    if problems:
        return {"status": "blocked", "reason": "Edited draft breaks a rule: " + ", ".join(problems)}

    data.record_approval(draft_id, approved_by)
    result = data.post_outbox(draft_id)
    if result["status"] == "suppressed":  # the mock outbox's own check, as a backstop
        data.append_audit(rid, "blocked_at_approval", "system", result.get("reason"), dedupe_key=f"{rid}|outbox409|{draft_id}")
        return {"status": "blocked", "reason": "Outbox refused: " + str(result.get("reason"))}
    fresh["approval_status"] = "approved"
    data.save_decision(fresh)
    data.append_audit(rid, "approved", "person", approved_by, dedupe_key=f"{rid}|approved|{draft_id}")
    return {"status": result["status"], "outbox_id": result.get("outbox_id"), "warnings": result.get("warnings", [])}
