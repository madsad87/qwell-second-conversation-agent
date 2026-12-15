"""People on the donor path (today: Alex Reyes, P-ALEX / D-ALEX) as CONTRACT.md decision objects.

Needs a data layer with the AGENT_INTERFACE.md reads: list_gifts, get_capacity_evidence, get_contact_permissions,
list_program_updates, list_campaigns, list_story_events, get_person, on_do_not_contact (data_layer.DataLayer).

Everything is as of the scenario clock. The story drives the next action:
  signup only                -> a person decides how to welcome Alex (no draft)
  monthly gift, no thank-you -> program update with a plain thank-you, no ask (ready for review)
  Dec 3 "might give more"    -> a person decides whether to reply; capacity = interest, no stated range (no ask drafted)
  Dec 8 appeals paused       -> program update allowed, any appeal blocked (ready for review)
  no new donor-approved update -> scheduled for the next donor update on the campaign calendar
  Jan 12 summary request     -> reply with the 2026 gifts from the de-duplicated gift list (ready for review)
Only updates with status approved_for_donors go into a donor draft. A newer update that is only approved_public
(PU08) is held back and flagged; if it is the only new update, a person decides (fail closed).
Every number in a draft comes from the data and is checked by guardrails.validate_draft before it is saved.
"""
from __future__ import annotations

from . import guardrails
from .routing import DIRECTOR

ALEX = "P-ALEX"
PEOPLE = (ALEX,)
DONOR_FOR = {ALEX: "D-ALEX"}

# Verbatim excerpts of Alex's own words (and QWELL's thank-you) quoted as evidence. Each must be an exact
# substring of the event body; if the data ever changes, the full body is quoted instead.
EXCERPTS = {
    "AX-01": "How would you like to help? Editing. I'm good at catching typos and tightening copy, so the newsletter "
             "or grant writing would be a great fit.",
    "AX-07": "Good catch on the date. That would have sent people to the wrong day. Your edits are all in, and the "
             "newsletter goes out in mid-December.",
    "AX-12": "I can't do more than my monthly gift right now, but once things settle at the new job I might be able "
             "to give more at the end of the year.",
    "AX-14": "Could you pause the fundraising emails for me for now? I'm still giving monthly, and I'll reach out if I "
             "can do more. I'd still really like to get the program updates and the newsletter, though.",
    "AX-20": "Could you send me a summary of what I gave in 2026? I need it for my taxes.",
}
FROM_ROLE = {"alex": "Alex", "qwell": "QWELL"}
FOOTER_UPDATES = ("You're getting this because you asked for program updates. Reply STOP to unsubscribe, "
                  "or tell us which emails you'd like.")
FOOTER_REPLY = ("You're getting this because you wrote to us. Reply STOP to unsubscribe, "
                "or tell us which emails you'd like.")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")


def supported(data) -> bool:
    return all(hasattr(data, f) for f in ("list_gifts", "get_capacity_evidence", "list_story_events", "get_person"))


def money(cents: int) -> str:
    return f"${cents // 100:,}" if cents % 100 == 0 else f"${cents / 100:,.2f}"


def long_date(iso_date: str) -> str:
    y, m, d = iso_date[:10].split("-")
    return f"{MONTHS[int(m) - 1]} {int(d)}, {y}"


def _quote(event) -> str:
    ex = EXCERPTS.get(event["event_id"])
    return ex if ex and ex in event["body"] else event["body"]


def _event_evidence(event) -> dict:
    role = FROM_ROLE.get(event["from"], event.get("from_name"))
    if event["from"] == "qwell" and "Chief Marketing Officer" in event["body"]:
        role = "QWELL's Chief Marketing Officer"
    return {"quote": _quote(event), "date": event["at"][:10], "source_id": event["event_id"], "at": event["at"],
            "from_role": role, "public_source": None}


def _update_evidence(u) -> dict:
    return {"quote": u["body"], "date": u["date"], "source_id": u["update_id"], "at": u["date"],
            "from_role": f"Program update ({u['status']}, verified by {u.get('verified_by_role') or 'nobody yet'})",
            "public_source": None}


def capacity_view(cap: dict) -> dict:
    """Evidence kinds only: past gifts / stated range / interest in a larger gift / unknown. No score, no amount guess."""
    kinds = list(cap.get("evidence_types") or ["unknown"])
    rows = cap.get("evidence") or []
    if "stated_range" in kinds:
        reads = "Stated a giving range"
    elif "expressed_interest" in kinds:
        reads = "Interest in a larger gift, no stated range"
    elif "past_gifts" in kinds:
        reads = "Past gifts only; capacity unknown"
    else:
        reads = "Unknown"
    return {"kinds": kinds, "reads_as": reads,
            "stated_range": next((r["detail"] for r in rows if r["evidence_type"] == "stated_range"), None),
            "evidence": [{"quote": r["detail"], "date": r["date"], "source_id": r["source"], "kind": r["evidence_type"]}
                         for r in rows]}


def purpose_check(permissions: dict, on_dnc: bool, purpose: str) -> dict:
    blocked, why = guardrails.contact_blocked(None, on_dnc, permissions, purpose)
    return {"purpose": purpose, "allowed": not blocked, "reason": why or f"{purpose} is {permissions.get(purpose, 'n/a')}"}


def _gift_summary(gifts):
    total = sum(g["amount_cents"] for g in gifts)
    return {"count": len(gifts), "total_cents": total, "total": money(total) if gifts else "$0",
            "gifts": [{"gift_id": g["gift_id"], "date": g["date"], "amount": money(g["amount_cents"]),
                       "reference": g.get("reference_code"), "receipt_status": g["receipt_status"],
                       "sources": g["sources"], "counted_once_from_rows": len(g["sources"])} for g in gifts]}


def _campaign(data, clock_date, words, after=True):
    """Next campaign whose name contains all `words` (start on/after today), or the one running today."""
    rows = [c for c in data.list_campaigns() if all(w in c["name"].lower() for w in words)]
    if after:
        rows = [c for c in rows if c["start"] >= clock_date]
        return min(rows, key=lambda c: c["start"], default=None)
    return next((c for c in rows if c["start"] <= clock_date <= c["end"]), None)


# ---------------------------------------------------------------------------------------------- decide
def decide(data, rid: str = ALEX, clock: str = None):
    """Returns (decision, draft_plan|None). Pure read: nothing is written here."""
    clock = clock or data.get_clock()["now"]
    today = clock[:10]
    person = data.get_person(rid)
    donor_id = DONOR_FOR[rid]
    events = {e["event_id"]: e for e in data.list_story_events(clock)}
    if not events:
        return None, None

    gifts = data.list_gifts(donor_id, clock)
    perms_full = data.get_contact_permissions(entity_id=rid, as_of=clock)
    perms = {p: v["status"] for p, v in perms_full.items()}
    on_dnc = data.on_do_not_contact(entity_id=donor_id, email=person["email"])
    capacity = capacity_view(data.get_capacity_evidence(donor_id, clock))
    checks = [purpose_check(perms, on_dnc, p) for p in ("fundraising_appeals", "program_updates")]
    blocked_purposes = [c["purpose"] for c in checks if not c["allowed"]]
    year_end = _campaign(data, today, ("year-end", "appeal"), after=False) or _campaign(data, today, ("year-end", "appeal"))
    if year_end:
        appeal = next(c for c in checks if c["purpose"] == "fundraising_appeals")
        checks.append({"purpose": "fundraising_appeals", "campaign": f"{year_end['campaign_id']} {year_end['name']}",
                       "allowed": appeal["allowed"],
                       "reason": ("Alex is left out of this appeal: " + appeal["reason"]) if not appeal["allowed"]
                       else "Alex is in this appeal's audience; a person still approves every message"})

    monthly = any((g.get("recurring") or "").lower() in ("monthly", "yes") for g in gifts)
    subtitle = " · ".join(x for x in (
        ("Monthly donor and volunteer" if monthly else "Volunteer") if "AX-01" in events else ("Monthly donor" if monthly else None),
        person.get("pronouns")) if x)

    base = {
        "relationship_id": rid, "type": "person", "name": person["name"], "subtitle": subtitle,
        "stage": "stewarding" if gifts else "introduced", "routing": "needs_judgment", "decision_reason": "",
        "evidence": [], "contact_permissions": perms, "next_action": None, "owner": DIRECTOR, "due_date": None,
        "draft_eligible": False, "approval_status": "none", "audit_history": [],
        "gifts": _gift_summary(gifts), "capacity": capacity, "outreach_checks": checks,
        "blocked_purposes": blocked_purposes, "data_flags": [],
    }
    alex_said = [_event_evidence(events[i]) for i in ("AX-14", "AX-12", "AX-07") if i in events]

    if on_dnc or all(perms.get(p) == "opted_out" for p in guardrails.PURPOSES):
        return {**base, "stage": "suppressed", "routing": "suppressed",
                "decision_reason": "Do not contact" if on_dnc else "Opted out of every purpose; no message generated",
                "evidence": alex_said, "next_action": "None. Do not contact."}, None

    approved_triggers = {d["trigger_source_id"] for d in _drafts(data, rid) if d["status"] == "approved"}

    # 1. Jan 12: Alex asks for a 2026 summary. Answer from the de-duplicated gift list only.
    if "AX-20" in events and "AX-20" not in approved_triggers:
        year = "2026"
        in_year = [g for g in gifts if g["date"].startswith(year)]
        later = [g for g in gifts if g["date"] > f"{year}-12-31"]
        s = _gift_summary(in_year)
        reason = f"Alex asked for a {year} gift summary. {year}: {s['count']} gifts, {s['total']} total"
        if later:
            reason += "; " + ", ".join(f"{g['reference_code']} on {g['date']}" for g in later) + f" counts toward {int(year) + 1}"
        dup_rows = sum(len(g["duplicates"]) for g in in_year)
        if dup_rows:
            reason += f"; {dup_rows} duplicate export row counted once"
        due = _campaign(data, today, ("giving summaries",), after=False)
        return {**base, "routing": "ready_for_review", "decision_reason": reason + ".",
                "evidence": [_event_evidence(events["AX-20"])],
                "next_action": f"Approve Alex's {year} gift summary", "due_date": due["end"] if due else None,
                "draft_eligible": True, "year_summary": dict(s, year=year)}, _summary_plan(person, in_year, year)

    # 2. Before any gift: a volunteer signup only. A person decides how to welcome Alex.
    if not gifts:
        ev = [_event_evidence(events["AX-01"])] if "AX-01" in events else []
        return {**base, "decision_reason": "Signed up to volunteer; no gift recorded yet. A person decides how to welcome Alex.",
                "evidence": ev, "next_action": "Reply to Alex's volunteer signup. No draft generated."}, None

    # 3. Dec 3 to Dec 8: interest in giving more, no amount. A person decides; no ask is drafted.
    if "AX-12" in events and "AX-14" not in events:
        return {**base, "decision_reason": "Alex wrote they might give more at the end of the year, with no amount "
                                           "(capacity: interest in a larger gift, no stated range). A person decides "
                                           "whether and how to reply; no ask drafted.",
                "evidence": [_event_evidence(events["AX-12"])],
                "next_action": "Decide whether to thank Alex personally. Don't ask for an amount; Alex said they'll let us know."}, None

    # 4. Program update (with a plain thank-you), no ask. Only approved_for_donors updates Alex hasn't had yet.
    if "program_updates" in blocked_purposes:
        why = next(c["reason"] for c in checks if c["purpose"] == "program_updates")
        return {**base, "routing": "suppressed", "decision_reason": why + "; no program update generated",
                "evidence": alex_said, "next_action": "None. Program updates are off for Alex."}, None

    updates = data.list_program_updates(as_of=clock)
    last_sent = max([e["at"][:10] for e in events.values() if e["kind"] == "program_update_received"]
                    + [u["date"] for u in updates if u["update_id"] in approved_triggers], default="")
    fresh = [u for u in updates if u["date"] > last_sent]
    for_donors = [u for u in fresh if u["status"] == "approved_for_donors"]
    candidate = max(for_donors, key=lambda u: u["date"], default=None)
    held = [u for u in fresh if u["status"] == "approved_public" and (candidate is None or u["date"] > candidate["date"])]
    flags = [f"{u['update_id']} ({u['title']}) is approved_public, not approved_for_donors, so it is not used in a "
             f"donor draft until a person confirms donors may be told." for u in held]
    base["data_flags"] = flags
    paused_note = " Appeals are paused (Dec 8), so it has no fundraising ask." if "fundraising_appeals" in blocked_purposes else \
        " It has no fundraising ask."

    if candidate is None:
        nxt = _campaign(data, today, ("product update for donors",))
        if held:
            return {**base, "decision_reason": "The only new update is not approved for donors: " + " ".join(flags),
                    "evidence": [_update_evidence(u) for u in held] + alex_said,
                    "next_action": "Decide whether Alex may get " + ", ".join(u["update_id"] for u in held)
                                   + ". No draft generated."}, None
        return {**base, "routing": "scheduled_later",
                "decision_reason": "No new update approved for donors since the last one Alex got." + paused_note,
                "evidence": alex_said,
                "next_action": "Send the next program update approved for donors"
                               + (f" ({nxt['campaign_id']} {nxt['name']})" if nxt else ""),
                "due_date": nxt["start"] if nxt else None}, None

    nxt = _campaign(data, today, ("product update for donors",))
    if "AX-14" in events:
        reason = "Program update with no fundraising ask, because Alex paused appeals on Dec 8 and still wants updates."
    else:
        reason = ("Alex's monthly gift got only the platform's automatic receipt. A program update with a plain "
                  "thank-you, no ask.")
    decision = {**base, "routing": "ready_for_review", "decision_reason": reason,
                "evidence": [_update_evidence(candidate)] + alex_said,
                "next_action": "Approve the program update", "due_date": nxt["start"] if nxt else None,
                "draft_eligible": True}
    return decision, _update_plan(person, candidate, gifts, events, "fundraising_appeals" in blocked_purposes)


def _update_plan(person, update, gifts, events, appeals_paused):
    first = person["name"].split()[0]
    amount = money(gifts[-1]["amount_cents"])
    lines = [f"Hi {first},", ""]
    thanks = f"Thank you for your {amount} monthly gift."
    if "AX-07" in events:
        thanks += " And thank you again for proofreading the December newsletter."
    lines += [thanks, "", "Here's a short program update, with no ask in it:", "", update["body"], ""]
    if appeals_paused:
        lines += ["We'll keep sending program updates and the newsletter. Fundraising emails stay paused, as you asked.", ""]
    lines += ["QWELL Community Foundation", "", FOOTER_UPDATES]
    return {"trigger": update["update_id"], "purpose": "program_updates", "to": person["email"],
            "subject": f"An update from QWELL: {update['title']}", "body": "\n".join(lines),
            "facts": [update["body"], amount],
            "checks": ["No fundraising ask" + (": appeals are paused" if appeals_paused else ""),
                       f"Update {update['update_id']} is approved_for_donors",
                       f"Gift amount from the de-duplicated gift list ({amount})"]}


def _summary_plan(person, gifts, year):
    first = person["name"].split()[0]
    s = _gift_summary(gifts)
    gift_lines = [f"- {long_date(g['date'])}: {money(g['amount_cents'])} monthly gift ({g['reference_code']})" for g in gifts]
    total_line = f"In {year} you gave {s['count']} gifts, {s['total']} in total."
    lines = [f"Hi {first},", "", "Thank you for asking. Here is what our gift records show for " + year + ":", ""]
    lines += gift_lines + ["", total_line]
    if gifts and all(g["receipt_status"] == "sent" for g in gifts):
        lines += ["The giving platform also sent you a receipt for each of these gifts."]
    lines += ["", "QWELL Community Foundation", "", FOOTER_REPLY]
    return {"trigger": "AX-20", "purpose": "direct_reply", "to": person["email"],
            "subject": f"Your {year} gifts to QWELL", "body": "\n".join(lines),
            "facts": gift_lines + [total_line],
            "checks": ["Totals come from the de-duplicated gift list (each gift counted once)",
                       f"Only gifts dated in {year}", "No tax ID claimed"]}


# ---------------------------------------------------------------------------------------------- process / present
def _drafts(data, rid):
    return [d for d in (data.s["drafts"].values() if hasattr(data, "s") else getattr(data, "drafts", {}).values())
            if d["relationship_id"] == rid]


def process(data, rid: str = ALEX, clock: str = None, write: bool = True):
    """Route, draft (idempotent by (rid, trigger)), save. Returns the presented decision or None.
    write=False (while QWELL is paused): the same decision, but nothing is drafted, saved or audited."""
    clock = clock or data.get_clock()["now"]
    decision, plan = decide(data, rid, clock)
    if decision is None:
        return None
    if write:
        last_ev = decision["evidence"][0]["source_id"] if decision["evidence"] else "none"
        data.append_audit(rid, "routed", "system", decision["routing"], dedupe_key=f"{rid}|routed|{decision['routing']}|{last_ev}")
        for purpose in decision["blocked_purposes"]:
            data.append_audit(rid, "suppressed", "system", f"{purpose}: {decision['contact_permissions'].get(purpose)}",
                              dedupe_key=f"{rid}|suppressed|{purpose}|{decision['contact_permissions'].get(purpose)}")
    draft = None
    if plan:
        existing = data.get_draft_for(rid, plan["trigger"])
        if existing:  # never rewrite a draft a person may have edited
            draft = existing
        elif not write:
            decision["draft_eligible"] = False
            decision["next_action"] = (decision["next_action"] or "") + " (paused: no draft until QWELL resumes)"
        else:
            problems = guardrails.validate_draft(plan["body"], plan["subject"], guardrails.allowed_facts(decision, plan["facts"]))
            if problems:
                decision.update(routing="needs_judgment", draft_eligible=False,
                                decision_reason="Draft failed guardrail checks: " + ", ".join(problems))
            else:
                did = data.save_draft(rid, plan["trigger"], plan["to"], plan["subject"], plan["body"], "template")
                draft = data.get_draft(did)
                data.save_task(rid, plan["trigger"], decision["next_action"], decision["owner"], decision["due_date"])
                data.append_audit(rid, "drafted", "system", f"template ({plan['trigger']})", dedupe_key=f"{rid}|drafted|{plan['trigger']}")
        if draft:
            decision["approval_status"] = draft["status"] if draft["status"] in ("draft", "approved", "held") else "draft"
            decision["draft"] = {"subject": draft["subject"], "body": draft["body"], "checks": plan["checks"]}
            decision["outreach"] = {"to": draft["to"], "channel": "email", "purpose": plan["purpose"],
                                    "related_id": plan["trigger"]}
    if write:
        data.save_decision({k: v for k, v in decision.items() if k not in ("draft", "outreach")})
    decision["audit_history"] = data.audit_history(rid)
    record = data.outbox_record(rid)
    if record:
        decision["outbox"] = record
    return decision


def present_all(data, clock: str = None, write: bool = True):
    return [d for d in (process(data, rid, clock, write) for rid in PEOPLE) if d]


def approve(data, rid: str, body: dict, approved_by: str = DIRECTOR):
    """Same contract as Service.approve: (status, payload). Recomputes from fresh state before approving."""
    draft = data.latest_draft(rid)
    if not draft:
        return 409, {"refused": True, "reason": "not_draft_eligible",
                     "message": "This relationship has no draft to approve. A person decides first."}
    if draft["status"] == "approved" and data.outbox_record(rid):
        return 200, {"idempotent": True, "outbox": data.outbox_record(rid),
                     "message": "Already approved. Nothing new was recorded."}
    fresh, plan = decide(data, rid)
    if not fresh or fresh["routing"] != "ready_for_review" or not plan or plan["trigger"] != draft["trigger_source_id"]:
        reason = fresh["decision_reason"] if fresh else "No decision"
        data.append_audit(rid, "blocked_at_approval", "system", reason, dedupe_key=f"{rid}|blocked|{draft['draft_id']}|{reason}")
        code = "preference_changed" if fresh and fresh["routing"] == "suppressed" else "not_draft_eligible"
        return 409, {"refused": True, "reason": code, "message": reason}
    check = purpose_check(fresh["contact_permissions"], data.on_do_not_contact(entity_id=DONOR_FOR[rid], email=draft["to"]),
                          plan["purpose"])
    if not check["allowed"]:
        data.append_audit(rid, "blocked_at_approval", "system", check["reason"],
                          dedupe_key=f"{rid}|blocked|{draft['draft_id']}|{check['reason']}")
        return 409, {"refused": True, "reason": "preference_changed", "message": check["reason"]}

    subject = (body.get("subject") or "").strip() or draft["subject"]
    text = (body.get("body") or "").strip() or draft["body"]
    problems = guardrails.validate_draft(text, subject, guardrails.allowed_facts(fresh, plan["facts"]))
    if problems:
        code = "placeholder_left" if "placeholder_left" in problems else "draft_rule_broken"
        return 409, {"refused": True, "reason": code, "problems": problems,
                     "message": "Edited draft breaks a rule: " + ", ".join(problems)}
    if (subject, text) != (draft["subject"], draft["body"]):
        data.update_draft(draft["draft_id"], subject, text)
    data.record_approval(draft["draft_id"], approved_by)
    result = data.post_outbox(draft["draft_id"], purpose=plan["purpose"])
    if result["status"] == "suppressed":
        data.append_audit(rid, "blocked_at_approval", "system", result.get("reason"), dedupe_key=f"{rid}|outbox409|{draft['draft_id']}")
        return 409, {"refused": True, "reason": "preference_changed", "message": "Outbox refused: " + str(result.get("reason"))}
    if hasattr(data, "set_draft_status"):
        data.set_draft_status(draft["draft_id"], "approved")
    data.append_audit(rid, "approved", "person", approved_by, dedupe_key=f"{rid}|approved|{draft['draft_id']}")
    return 201, {"outbox": data.outbox_record(rid)}
