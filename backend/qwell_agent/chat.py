"""Grounded chat. Answers ONLY from decision objects, always with their evidence, and cannot bypass policy.
Deterministic for now; Claude can later phrase the answer, but the facts and the refusals come from here."""
from __future__ import annotations

import re

LABEL = {"ready_for_review": "ready for your review", "needs_judgment": "need your judgment",
         "scheduled_later": "scheduled for later", "suppressed": "suppressed"}
ACTION_WORDS = re.compile(r"\b(send|email|contact|message|reach out|draft|write|approve|follow up)\b", re.I)


def _mentions(question, d):
    name = d["name"].lower()
    return name in question or re.search(rf"\b{re.escape(name.split()[0])}\b", question) is not None


def _describe(d):
    bits = [f"{d['name']}: {d['decision_reason']}."]
    if d.get("next_action"):
        bits.append(f"Next: {d['next_action']}" + (f" (owner {d['owner']}" if d.get("owner") else "")
                                                   + (f", due {d['due_date']})" if d.get("due_date") else ")" if d.get("owner") else ""))
    return " ".join(bits)


def answer(question: str, decisions: list) -> dict:
    q = question.lower()
    named = [d for d in decisions if _mentions(q, d)]

    if named:
        d = named[0]
        if ACTION_WORDS.search(q) and d["routing"] in ("suppressed", "needs_judgment", "scheduled_later") \
                and not re.search(r"\bwhy\b|\bwhat\b|\bwhen\b|\bstatus\b", q):
            why = {"suppressed": "they asked not to be contacted, so QWELL will not generate a message",
                   "needs_judgment": "this needs your decision first, so no draft exists",
                   "scheduled_later": f"it is scheduled for {d.get('due_date') or 'later'}"}[d["routing"]]
            return {"answer": f"I can't do that for {d['name']}: {why}. Chat can't override contact rules.",
                    "evidence": d["evidence"][:2], "relationship_id": d["relationship_id"]}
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

    return {"answer": "Ask me who needs you today, who is suppressed, or about one relationship by name "
                      "(for example, why was Cedar suppressed?). I only answer from what is in the queue.", "evidence": []}
