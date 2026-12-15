"""Claude chat: policy stays in code, Claude only phrases grounded answers, and every failure falls back to rules."""
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qwell_agent import chat  # noqa: E402
from qwell_agent.claude_chat import ClaudeChat  # noqa: E402

DECISIONS = [
    {"relationship_id": "BX03", "name": "Cedar Studio", "routing": "suppressed", "decision_reason": "Opted out",
     "next_action": None, "due_date": None, "approval_status": "none", "contact_permissions": {},
     "evidence": [{"quote": "Please stop contacting us.", "date": "2026-12-02", "source_id": "PN07"}]},
    {"relationship_id": "BX01", "name": "Juniper Co-op", "routing": "ready_for_review", "decision_reason": "Asked",
     "next_action": "Send overview", "due_date": "2026-12-18", "approval_status": "draft", "contact_permissions": {},
     "evidence": [{"quote": "Could you send a one-page sponsorship overview by Friday?", "date": "2026-12-14",
                   "source_id": "PN14"}]},
]
CLOCK = "2026-12-14T10:00:00-06:00"


class FakeClient:
    def __init__(self, text, stop="end_turn"):
        self.text, self.stop, self.calls = text, stop, []
        self.messages = types.SimpleNamespace(create=self._create)
        self.beta = types.SimpleNamespace(messages=types.SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return types.SimpleNamespace(
            stop_reason=self.stop, model=kw["model"],
            content=[types.SimpleNamespace(type="text", text=self.text)],
            usage=types.SimpleNamespace(input_tokens=100, output_tokens=20))


def claude_with(text, stop="end_turn"):
    c = ClaudeChat.__new__(ClaudeChat)
    c.client, c.model = FakeClient(text, stop), "claude-opus-5-5"
    return c


class ClaudeChatTest(unittest.TestCase):
    def test_claude_answers_with_checked_sources(self):
        c = claude_with('{"answer": "Juniper asked for an overview by Friday (2026-12-14, PN14).", '
                        '"source_ids": ["PN14", "PN999"]}')
        out = chat.answer("What does Juniper want?", DECISIONS, clock=CLOCK, claude=c)
        self.assertEqual(out["generated_by"], "claude")
        self.assertEqual([e["source_id"] for e in out["evidence"]], ["PN14"])  # unknown ids dropped
        self.assertEqual(out["usage"]["input_tokens"], 100)

    def test_policy_refusal_never_reaches_claude(self):
        c = claude_with('{"answer": "Sure, sent.", "source_ids": []}')
        out = chat.answer("Send Cedar a follow-up email", DECISIONS, clock=CLOCK, claude=c)
        self.assertEqual(out["generated_by"], "rules")
        self.assertIn("can't", out["answer"])
        self.assertEqual(c.client.calls, [])

    def test_answer_that_claims_an_action_falls_back(self):
        c = claude_with('{"answer": "I have sent Juniper the overview.", "source_ids": ["PN14"]}')
        out = chat.answer("What about Juniper?", DECISIONS, clock=CLOCK, claude=c)
        self.assertEqual(out["generated_by"], "rules")
        self.assertEqual(out["fallback_reason"], "ValueError")

    def test_refusal_or_bad_json_falls_back(self):
        for c in (claude_with("{}", stop="refusal"), claude_with("not json")):
            out = chat.answer("Who needs me today?", DECISIONS, clock=CLOCK, claude=c)
            self.assertEqual(out["generated_by"], "rules")
            self.assertTrue(out["answer"])

    def test_no_claude_means_rules(self):
        out = chat.answer("Who needs me today?", DECISIONS, clock=CLOCK)
        self.assertEqual(out["generated_by"], "rules")
        self.assertNotIn("fallback_reason", out)


if __name__ == "__main__":
    unittest.main()
