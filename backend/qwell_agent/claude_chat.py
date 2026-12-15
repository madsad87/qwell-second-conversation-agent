"""Chat answers written by Claude, grounded only on the agent's decision objects.

Policy is decided in code before Claude is asked (chat.answer refuses outreach for suppressed, needs-judgment and
scheduled relationships). Claude only phrases an answer from the evidence it is given: it has no tools, can't
approve, hold or send, and every source it cites is checked against the evidence. Any failure (no key, no SDK,
a refusal, bad JSON, an answer that claims an action) falls back to the rule-based answer.
"""

import json
import os
import re

SYSTEM_PROMPT = """You answer questions from QWELL's Executive Director about donor and business relationships.
QWELL is a nonprofit. You get a JSON context: the scenario clock, every relationship's routing, reason, next action,
owner, due date, contact permissions and quoted evidence (each quote has a source_id and date), plus a rule-based
draft answer you may improve on.

Rules:
- Use only facts in the context. If the context doesn't answer the question, say so plainly. Never guess numbers,
  dates, names or amounts.
- Quote evidence words exactly when you use them, with the date and source_id in parentheses.
- You can't send, approve, hold, draft or schedule anything, and you never say you did. If asked to, say the
  director does that in the queue. Never suggest contacting someone whose routing is suppressed.
- Plain, warm, short: 1 to 4 sentences, no headings, no bullet lists, no jargon like "routing" or "draft_eligible".

Reply with only a JSON object: {"answer": "<text>", "source_ids": ["<source_id>", ...]} listing the source_ids you used."""

CLAIMS_ACTION = re.compile(r"\b(i(?:'ve| have)? (?:sent|emailed|approved|scheduled|contacted|messaged|drafted)|"
                           r"has been sent|was sent|i will send|i'll send)\b", re.I)


def _context(decisions, clock, rule_answer):
    rows = []
    for d in decisions:
        rows.append({
            "name": d.get("name"), "relationship_id": d.get("relationship_id"), "type": d.get("type"),
            "routing": d.get("routing"), "reason": d.get("decision_reason"), "next_action": d.get("next_action"),
            "owner": d.get("owner"), "due_date": d.get("due_date"), "approval_status": d.get("approval_status"),
            "contact_permissions": d.get("contact_permissions"),
            "evidence": [{"quote": e.get("quote"), "date": e.get("date"), "source_id": e.get("source_id"),
                          "from_role": e.get("from_role")} for e in (d.get("evidence") or [])],
        })
    return {"scenario_clock": clock, "relationships": rows, "rule_based_answer": rule_answer.get("answer")}


class ClaudeChat:
    def __init__(self, model=None):
        import anthropic  # lazy: the rest of the agent runs without the SDK
        self.client = anthropic.Anthropic()
        self.model = model or os.environ.get("CLAUDE_CHAT_MODEL", "claude-sonnet-5-5")  # team default (SUBMISSION.md ?4)

    def _create(self, **kw):
        # A safety refusal can stop the answer; let the API retry on a fallback model when it does.
        try:
            return self.client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
        except TypeError:  # an SDK without the fallbacks parameter
            return self.client.messages.create(**kw)

    def answer(self, question, decisions, clock, rule_answer):
        resp = self._create(
            model=self.model, max_tokens=1500, system=SYSTEM_PROMPT,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": json.dumps(
                {"question": question, "context": _context(decisions, clock, rule_answer)})}])
        if resp.stop_reason != "end_turn":
            raise RuntimeError(f"Claude stopped with {resp.stop_reason}")
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        match = re.search(r"\{.*\}", text, re.S)
        if not match:
            raise ValueError("no JSON in Claude's answer")
        data = json.loads(match.group(0))
        reply = str(data.get("answer") or "").strip()
        if not reply or CLAIMS_ACTION.search(reply):
            raise ValueError("empty answer or an answer that claims an action")
        by_id = {}
        for d in decisions:
            for e in d.get("evidence") or []:
                by_id.setdefault(e.get("source_id"), e)
        evidence = [by_id[s] for s in data.get("source_ids") or [] if s in by_id][:5]
        usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens,
                 "model": getattr(resp, "model", self.model)}
        return {"answer": reply, "evidence": evidence or rule_answer.get("evidence", []),
                "relationship_id": rule_answer.get("relationship_id"), "generated_by": "claude", "usage": usage}


def make_chat():
    """Claude when a key and the SDK are available, otherwise None (rule-based answers)."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    try:
        return ClaudeChat()
    except ImportError:
        return None
