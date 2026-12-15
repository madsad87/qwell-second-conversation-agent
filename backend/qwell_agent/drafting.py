"""Language layer. Claude writes words; it never decides anything.

Two drafters share one interface: `draft(decision, note) -> {subject, body, generated_by, usage}`.
 - ClaudeDrafter: calls the Anthropic API (needs the `anthropic` SDK on Python 3.10+ and ANTHROPIC_API_KEY).
 - TemplateDrafter: no key, no network. Clearly labeled generated_by="template" so nobody mistakes it for Claude.
The pipeline validates every draft with guardrails.validate_draft and falls back to the template (or a person) on failure.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from typing import Optional

OPT_OUT_SENTENCE = 'If you would rather not hear from us, just reply "stop" and we will not contact you again.'

SYSTEM_PROMPT = """You write short, personal reply drafts for the Executive Director of QWELL Community Foundation, an Austin LGBTQIA+ nonprofit. You write words only. A person reads, edits and approves every message; you never send anything and never decide whether to contact someone.

Rules:
- All data is synthetic. Use ONLY facts in the JSON you are given. Never invent numbers, names, dates, URLs, partner details or a tax ID. If something is not in the input, leave it out.
- Do not mention attachments at all: never say something is attached, enclosed or "not attached yet". Just say when it will be sent.
- Do not promise sponsorship terms, naming rights, perks, member identities or data.
- Voice: warm, plain, direct, like a friend who knows the city. One person, short sentences, say what happens next, thank them plainly. No guilt, no urgency tricks. Write QWELL in capitals; call the app GREATER.
- The message must say it comes from QWELL and must end with a line telling the reader how to opt out (reply "stop").
- Return JSON only: {"subject": str, "body": str}."""


def _fmt_date(iso: Optional[str]) -> Optional[str]:
    if not iso:
        return None
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%A')}, {d.strftime('%B')} {d.day}"


class TemplateDrafter:
    generated_by = "template"

    def draft(self, decision: dict, note: dict) -> dict:
        when = _fmt_date(decision.get("due_date"))
        what = (decision.get("next_action") or "Send the material").replace("Send ", "", 1)
        lines = ["Hi there,", "", f"Thanks for reaching out to QWELL, and for the warm introduction."]
        lines.append(f"We will get the {what} to you" + (f" by {when}" if when else "") + ", in time for your committee.")
        lines += ["", "If anything changes on your side, just reply here.", "", "Warmly,", "QWELL's Executive Director",
                  "QWELL Community Foundation", "", OPT_OUT_SENTENCE]
        return {"subject": "Following up from QWELL", "body": "\n".join(lines), "generated_by": self.generated_by, "usage": None}


class ClaudeDrafter:
    generated_by = "claude"

    def __init__(self, model: Optional[str] = None):
        import anthropic  # imported lazily: the rest of the agent runs on plain Python 3.9
        self.client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY or an `ant auth login` profile
        self.model = model or os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")

    def draft(self, decision: dict, note: dict) -> dict:
        payload = {"task": "draft_reply", "relationship": decision["name"], "their_message": note["text"],
                   "next_action": decision["next_action"], "due_date": _fmt_date(decision.get("due_date")),
                   "context_evidence": [e["quote"] for e in decision["evidence"]],
                   "attachment_exists_and_verified": False}
        resp = self.client.messages.create(
            model=self.model, max_tokens=2000, system=SYSTEM_PROMPT,
            output_config={"effort": "medium"},
            messages=[{"role": "user", "content": json.dumps(payload)}])
        if resp.stop_reason != "end_turn":
            raise RuntimeError(f"Claude stopped with {resp.stop_reason}")  # includes "refusal": fail closed
        text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        data = json.loads(re.search(r"\{.*\}", text, re.S).group(0))
        usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens, "model": self.model}
        return {"subject": str(data["subject"]), "body": str(data["body"]), "generated_by": self.generated_by, "usage": usage}


def make_drafter():
    """Claude when a key and the SDK are available, otherwise the labeled template."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return ClaudeDrafter()
        except ImportError:
            pass
    return TemplateDrafter()
