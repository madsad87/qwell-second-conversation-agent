"""Guardrails engine: pure functions, no I/O. Deterministic code owns every yes/no; Claude only writes words.

Checked twice: before drafting (`check_can_draft`) and again immediately before approval (`check_can_send`).
"""
from __future__ import annotations

import re
from typing import Iterable, List, Optional, Tuple

PURPOSES = ("fundraising_appeals", "program_updates", "volunteer_asks", "event_invites")
BLOCKING = ("opted_out", "paused")

OPT_OUT_LINE_RE = re.compile(r"""reply\s+["“']?stop|opt[ -]?out|unsubscribe|preferences link|fewer emails or none""", re.I)
NUMBER_RE = re.compile(r"\$?\d[\d,]*(?:\.\d+)?%?")
TAX_ID_RE = re.compile(r"\b\d{2}-\d{7}\b|\btax id\b|\bein\b", re.I)
URL_RE = re.compile(r"https?://|www\.", re.I)
ATTACHMENT_RE = re.compile(r"\battach(?:ed|ment|ing)?\b|\benclosed\b", re.I)


def contact_blocked(opt_out: Optional[dict], on_dnc_list: bool, permissions: Optional[dict] = None,
                    purpose: str = "direct_reply") -> Tuple[bool, str]:
    """True + reason when no message may be generated or sent. `direct_reply` (answering a message the person
    sent) is still blocked by an opt-out or do-not-contact: the mock outbox does not enforce that, so we do."""
    if opt_out:
        return True, f"Opted out locally ({opt_out['source_id']}: \"{opt_out['quote']}\")"
    if on_dnc_list:
        return True, "On the do-not-contact list"
    if permissions and purpose != "direct_reply":
        status = permissions.get(purpose, "no_record")
        if status in BLOCKING:
            return True, f"{purpose} is {status}"
    return False, ""


def check_can_draft(decision: dict, opt_out: Optional[dict], on_dnc_list: bool) -> Tuple[bool, str]:
    blocked, why = contact_blocked(opt_out, on_dnc_list, decision.get("contact_permissions"))
    if blocked:
        return False, why
    if decision["routing"] != "ready_for_review":
        return False, f"Routing is {decision['routing']}, not ready_for_review"
    if not decision.get("draft_eligible"):
        return False, "Not draft eligible"
    return True, ""


def check_can_send(decision: dict, opt_out: Optional[dict], on_dnc_list: bool) -> Tuple[bool, str]:
    """Second check, run on freshly recomputed state right before approval."""
    return check_can_draft(decision, opt_out, on_dnc_list)


def allowed_facts(decision: dict, extra: Iterable[str] = ()) -> str:
    parts = [e["quote"] for e in decision.get("evidence", [])] + [decision.get("next_action") or "", decision.get("due_date") or ""]
    parts += list(extra)
    return " ".join(parts)


def validate_draft(body: str, subject: str, facts_text: str, *, attachment_verified: bool = False,
                   allowed_urls: Iterable[str] = ()) -> List[str]:
    """Returns violations ([] = ok). Facts text is everything the draft may rely on."""
    problems = []
    if not body.strip() or not subject.strip():
        problems.append("empty_draft")
    if "qwell" not in body.lower():
        problems.append("missing_qwell_attribution")
    if not OPT_OUT_LINE_RE.search(body):
        problems.append("missing_opt_out_line")
    if re.search(r"\[[^\]]*\]", subject + body):
        problems.append("placeholder_left")
    if TAX_ID_RE.search(body):
        problems.append("tax_id_or_ein_mentioned")
    if URL_RE.search(body) and not any(u in body for u in allowed_urls):
        problems.append("unsupplied_url")
    if not attachment_verified and ATTACHMENT_RE.search(body):
        problems.append("claims_attachment_that_does_not_exist")
    # Keep the $ and % signs: a bare 18 in a date must not excuse an invented "18%" or "$18".
    norm = lambda t: t.replace(",", "").rstrip(".")  # noqa: E731
    known = {norm(n) for n in NUMBER_RE.findall(facts_text)}
    for n in NUMBER_RE.findall(body):
        if norm(n) not in known:
            problems.append(f"number_not_in_evidence:{n}")
    return problems
