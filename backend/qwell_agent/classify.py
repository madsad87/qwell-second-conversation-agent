"""Deterministic first-pass classification of one prospect note.

Code classifies first. Claude may later offer a second opinion, but only to ESCALATE (never to relax a decision).
Anything inbound that no rule recognises is `needs_human` (fail closed).
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Optional

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
     "november", "december"], start=1)}

OPT_OUT_RE = re.compile(
    r"\b(stop contacting|do not contact|don't contact|please stop|unsubscribe|remove (?:us|me) from|take us off)\b", re.I)
TERMS_RE = re.compile(
    r"naming rights|\bexclusive|\$\s?\d|\bhow much\b|\bpric(?:e|es|ing)\b|\bdiscount|\bsponsor(?:ship)? (?:tier|level|package)",
    re.I)
PRIVACY_RE = re.compile(
    r"\bpatient|\bprivacy|personal information|member information|\btax id\b|\bein\b|who redeems|who (?:is )?redeem"
    r"|foot traffic|other partners", re.I)
PRESS_RE = re.compile(r"\b(press|reporter|journalist|media inquiry|research(?:er)?s?|study)\b", re.I)
PERK_RE = re.compile(r"\btable\b|\bbooth\b", re.I)
BACK_ON_RE = re.compile(r"\bback on (?P<m>[A-Za-z]+) (?P<d>\d{1,2})\b", re.I)
CHECK_BACK_RE = re.compile(r"\bcheck back in (?P<m>[A-Za-z]+)", re.I)
REQUEST_RE = re.compile(r"\b(?:could|can|would) you (?:please )?send\b|\bplease send\b|\bsend (?:us|me)\b", re.I)
WHAT_RE = re.compile(
    r"send (?:us |me )?(?:an? |the )?(?P<what>[^.?!,;]+?)(?: by (?P<day>" + "|".join(WEEKDAYS) + r"))?\s*[.?!,;]", re.I)


def note_date(note) -> dt.date:
    return dt.datetime.fromisoformat(note["at"]).date()


def _next_weekday(start: dt.date, name: str) -> dt.date:
    ahead = (WEEKDAYS.index(name.lower()) - start.weekday()) % 7 or 7  # "by Friday" on a Friday = next Friday; a person confirms
    return start + dt.timedelta(days=ahead)


def _month_day(start: dt.date, month: str, day: int) -> Optional[dt.date]:
    m = MONTHS.get(month.lower())
    if not m:
        return None
    year = start.year + (1 if (m, day) < (start.month, start.day) else 0)
    try:
        return dt.date(year, m, day)
    except ValueError:
        return None


def classify_note(note: dict) -> dict:
    """Returns {category, needs_human, reason, due_date, asks_for}. Categories:
    opt_out, request_for_terms, privacy_or_data, press_or_research, event_perk, scheduled_later,
    request_for_material, context, other_inbound."""
    text, kind, direction = note["text"], note.get("kind"), note.get("direction")
    out = {"category": "context", "needs_human": False, "reason": "", "due_date": None, "asks_for": None}

    if kind == "opt_out" or OPT_OUT_RE.search(text):
        return {**out, "category": "opt_out", "reason": "Asked QWELL to stop contacting them"}
    if kind == "request_for_terms" or TERMS_RE.search(text):
        return {**out, "category": "request_for_terms", "needs_human": True,
                "reason": "Asks about sponsorship terms or money; only the Executive Director can decide"}
    if PRIVACY_RE.search(text):
        return {**out, "category": "privacy_or_data", "needs_human": True,
                "reason": "Asks about member, patient or partner data; partners only ever get totals, so a person must answer"}
    if PRESS_RE.search(text):
        return {**out, "category": "press_or_research", "needs_human": True, "reason": "Press or research question"}
    if PERK_RE.search(text):
        return {**out, "category": "event_perk", "needs_human": True,
                "reason": "Asks for an event table, which is a sponsor perk"}

    m = BACK_ON_RE.search(text) if kind == "auto_reply" or "out of office" in text.lower() or "closed" in text.lower() else None
    if m:
        due = _month_day(note_date(note), m["m"], int(m["d"]))
        if due:
            return {**out, "category": "scheduled_later", "due_date": due.isoformat(),
                    "reason": "Out of office; back on " + due.isoformat()}
    m = CHECK_BACK_RE.search(text)
    if m and m["m"].lower() in MONTHS:
        due = _month_day(note_date(note), m["m"], 1)
        return {**out, "category": "scheduled_later", "due_date": due.isoformat(),
                "reason": f"Asked to hear back in {m['m'].capitalize()}; not an opt-out"}

    if direction == "in" and REQUEST_RE.search(text):
        w = WHAT_RE.search(text)
        due = _next_weekday(note_date(note), w["day"]) if w and w["day"] else None
        return {**out, "category": "request_for_material", "due_date": due.isoformat() if due else None,
                "asks_for": w["what"].strip() if w else None,
                "reason": "Asked for " + (w["what"].strip() if w else "material") + (f" by {w['day'].capitalize()}" if w and w["day"] else "")}

    if direction == "in" and kind in ("reply", "meeting_note", "request_for_terms"):
        return {**out, "category": "other_inbound", "needs_human": True,
                "reason": "A reply we have no rule for; a person should read it"}
    return out  # introductions, our own outreach, internal field notes: background only
