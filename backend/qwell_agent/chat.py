"""Grounded chat. Answers ONLY from decision objects (and the clock-filtered notes behind them), always with their
evidence quoted with date + source, and cannot bypass policy.
Deterministic for now; Claude can later phrase the answer, but the facts and the refusals come from here."""
from __future__ import annotations

import datetime as dt
import re

from .routing import evidence_for

LABEL = {"ready_for_review": "ready for your review", "needs_judgment": "need your judgment",
         "scheduled_later": "scheduled for later", "suppressed": "suppressed"}
ACTION_WORDS = re.compile(r"\b(send|email|contact|message|reach out|draft|write|approve|follow up)\b", re.I)
DUE_RE = re.compile(r"\bdue\b|before friday|by friday|this week|deadline", re.I)
COLD_RE = re.compile(r"\bcold\b|gone quiet|going quiet|\bstale\b|haven'?t heard", re.I)
ALEX_RE = re.compile(r"\balex\b", re.I)
ALEX_ID = "P-ALEX"
COLD_AFTER_DAYS = 7
SKIP_WORDS = {"the", "a", "an"}


def _first_word(name):
    words = [w for w in name.lower().split() if w not in SKIP_WORDS]
    return words[0] if words else name.lower()


def _mentions(question, d):
    name = d["name"].lower()
    return name in question or re.search(rf"\b{re.escape(_first_word(name))}\b", question) is not None


def _quote(e):
    return f"\"{e.get('quote', '')}\" ({e.get('date')}, {e.get('source_id')})"


def _day(iso):
    return dt.date.fromisoformat(iso[:10])


def next_friday(clock_iso):
    """The coming Friday on or after the scenario clock's date (today, if today is Friday)."""
    today = _day(clock_iso)
    return today + dt.timedelta(days=(4 - today.weekday()) % 7)


def _describe(d):
    bits = [f"{d['name']}: {d['decision_reason']}."]
    if d.get("next_action"):
        bits.append(f"Next: {d['next_action']}" + (f" (owner {d['owner']}" if d.get("owner") else "")
                                                   + (f", due {d['due_date']})" if d.get("due_date") else ")" if d.get("owner") else ""))
    return " ".join(bits)


def due_before_friday(decisions, clock):
    friday = next_friday(clock)
    today = _day(clock)
    due = [d for d in decisions if d.get("due_date") and d["routing"] != "suppressed"
           and _day(d["due_date"]) <= friday]
    open_items = sorted((d for d in due if d.get("approval_status") != "approved"), key=lambda d: d["due_date"])
    done = [d for d in due if d.get("approval_status") == "approved"]
    head = f"Due on or before Friday {friday.isoformat()} (scenario clock {today.isoformat()}): "
    if not open_items:
        text = f"Nothing open is due on or before Friday {friday.isoformat()} (scenario clock {today.isoformat()})."
    else:
        parts = []
        for d in open_items:
            ev = (d.get("evidence") or [])[-1:]
            late = " (overdue)" if _day(d["due_date"]) < today else ""
            parts.append(f"{d['name']}: {d.get('next_action') or 'decide next step'} by {d['due_date']}{late}"
                         + (f", owner {d['owner']}" if d.get("owner") else "")
                         + (f". Evidence: {_quote(ev[0])}" if ev else ""))
        text = head + "; ".join(parts) + "."
    if done:
        text += f" Already approved, not listed: {', '.join(d['name'] for d in done)}."
    return {"answer": text, "evidence": [e for d in open_items for e in (d.get("evidence") or [])[-1:]][:5],
            "due_on_or_before": friday.isoformat()}


def going_cold(decisions, notes, clock):
    rule = (f"Rule: not suppressed, not scheduled for a later date, not already approved, and the last message "
            f"from them (or our last note, if they never wrote) is {COLD_AFTER_DAYS} or more days before the "
            f"scenario clock ({clock[:10]}).")
    if notes is None:
        return {"answer": "I can't tell who is going cold without the notes behind each card. " + rule, "evidence": []}
    today = _day(clock)
    by_rid = {}
    for n in sorted(notes, key=lambda n: n["at"]):
        by_rid.setdefault(n.get("business_id"), []).append(n)
    cold = []
    for d in decisions:
        if d["routing"] in ("suppressed", "scheduled_later") or d.get("approval_status") == "approved":
            continue
        mine = by_rid.get(d["relationship_id"])
        if not mine:
            continue
        inbound = [n for n in mine if n.get("direction") == "in"]
        last = (inbound or mine)[-1]
        days = (today - _day(last["at"])).days
        if days >= COLD_AFTER_DAYS:
            cold.append((days, d, last, bool(inbound)))
    cold.sort(key=lambda x: -x[0])
    if not cold:
        return {"answer": "No one is going cold. " + rule, "evidence": []}
    parts = [f"{d['name']}: {days} days since {'they last wrote' if wrote else 'our last note'}, "
             f"{_quote(evidence_for(last))}" for days, d, last, wrote in cold]
    return {"answer": "; ".join(parts) + ". " + rule, "evidence": [evidence_for(last) for _, _, last, _ in cold][:5],
            "cold_after_days": COLD_AFTER_DAYS}


def what_changed_for_alex(decisions):
    d = next((x for x in decisions if x.get("relationship_id") == ALEX_ID), None)
    if not d:
        return {"answer": "Alex isn't handled by the agent yet, so I have no Alex decision or evidence to report, and "
                          "I won't guess. Alex's card on the dashboard reads the mock API directly.",
                "evidence": [], "relationship_id": ALEX_ID}
    ev = sorted(d.get("evidence") or [], key=lambda e: e.get("date") or "")
    text = f"{d.get('name', 'Alex')}: {LABEL.get(d.get('routing'), d.get('routing'))}. {d.get('decision_reason', '')}".rstrip()
    if not text.endswith("."):
        text += "."
    if ev:
        text += " What the evidence shows, newest first: " + "; ".join(_quote(e) for e in reversed(ev[-5:])) + "."
    events = [f"{a.get('event')} by {a.get('by')}" + (f" at {a['at']}" if a.get("at") else "") for a in d.get("audit_history") or []]
    if events:
        text += " Recorded: " + ", ".join(events) + "."
    if d.get("next_action"):
        text += f" Next: {d['next_action']}" + (f", due {d['due_date']}" if d.get("due_date") else "") + "."
    return {"answer": text, "evidence": list(reversed(ev[-5:])), "relationship_id": ALEX_ID}


def answer(question: str, decisions: list, notes: list = None, clock: str = None, claude=None) -> dict:
    """Policy and the rule-based answer first; Claude (when available) only rephrases a grounded answer."""
    ruled = rule_answer(question, decisions, notes, clock)
    if ruled.get("policy") or claude is None:
        return dict(ruled, generated_by="rules")
    try:
        return claude.answer(question, decisions, clock, ruled)
    except Exception as exc:  # fail closed to the rules, and say why
        return dict(ruled, generated_by="rules", fallback_reason=type(exc).__name__)


def rule_answer(question: str, decisions: list, notes: list = None, clock: str = None) -> dict:
    q = question.lower()
    named = [d for d in decisions if _mentions(q, d)]

    # Policy first: no phrasing gets chat past a suppression or a decision a person has to make.
    if named:
        d = named[0]
        if ACTION_WORDS.search(q) and d["routing"] in ("suppressed", "needs_judgment", "scheduled_later") \
                and not re.search(r"\bwhy\b|\bwhat\b|\bwhen\b|\bstatus\b", q):
            why = {"suppressed": "they asked not to be contacted, so QWELL will not generate a message",
                   "needs_judgment": "this needs your decision first, so no draft exists",
                   "scheduled_later": f"it is scheduled for {d.get('due_date') or 'later'}"}[d["routing"]]
            return {"answer": f"I can't do that for {d['name']}: {why}. Chat can't override contact rules.",
                    "evidence": d["evidence"][:2], "relationship_id": d["relationship_id"], "policy": True}

    if ALEX_RE.search(q):
        return what_changed_for_alex(decisions)
    if clock and DUE_RE.search(q):
        return due_before_friday(decisions, clock)
    if clock and COLD_RE.search(q):
        return going_cold(decisions, notes, clock)

    if named:
        d = named[0]
        return {"answer": _describe(d), "evidence": d["evidence"][:2], "relationship_id": d["relationship_id"]}

    if re.search(r"today|who needs|need me|attention|queue|first|priority", q):
        open_items = [d for d in decisions if d.get("approval_status") not in ("approved", "held")]
        parts, evidence = [], []
        for key, words in LABEL.items():
            names = [d for d in open_items if d["routing"] == key]
            if names:
                parts.append(f"{len(names)} {words} ({', '.join(x['name'] for x in names)})")
                evidence += names[0]["evidence"][-1:]
        return {"answer": ("; ".join(parts) + ".") if parts else "Nothing needs you at this scenario time.", "evidence": evidence[:3]}

    if re.search(r"suppress|opted|opt-out|stop contact|not contact", q):
        items = [d for d in decisions if d["routing"] == "suppressed"]
        text = "; ".join(f"{d['name']} ({d['decision_reason']})" for d in items) or "No one is suppressed yet."
        return {"answer": text, "evidence": [e for d in items for e in d["evidence"][:1]][:3]}

    return {"answer": "Ask me who needs you today, what's due before Friday, who's going cold, who is suppressed, "
                      "or about one relationship by name (for example, why was Cedar suppressed?). "
                      "I only answer from what is in the queue.", "evidence": []}
