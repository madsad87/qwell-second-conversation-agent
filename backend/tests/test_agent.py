import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fakes import FakeData  # noqa: E402
from qwell_agent import guardrails  # noqa: E402
from qwell_agent.classify import classify_note  # noqa: E402
from qwell_agent.pipeline import approve_draft, process_business  # noqa: E402
from qwell_agent.routing import route_business  # noqa: E402

EVENT = "2026-12-14T10:00:00-06:00"  # after PN14 (09:40). At the 09:00 event-day start PN14 has not arrived yet.


def decide(bid, clock=EVENT, data=None):
    data = data or FakeData(clock)
    return route_business(data.get_business(bid), data.list_notes(clock, bid), clock, data.get_local_opt_out(bid))


class MinimumDemo(unittest.TestCase):
    def test_juniper_ready_with_draft_due_friday(self):
        d = decide("BX01")
        self.assertEqual(d["routing"], "ready_for_review")
        self.assertEqual(d["due_date"], "2026-12-18")
        self.assertEqual(d["next_action"], "Send one-page sponsorship overview")
        self.assertTrue(d["draft_eligible"])
        self.assertEqual([e["source_id"] for e in d["evidence"]], ["PN10", "PN14"])
        self.assertIn("one-page sponsorship overview by Friday", d["evidence"][-1]["quote"])

    def test_juniper_not_ready_before_pn14_arrives(self):
        d = decide("BX01", clock="2026-12-14T09:00:00-06:00")  # the scenario's event-day start
        self.assertNotEqual(d["routing"], "ready_for_review")
        self.assertEqual([e["source_id"] for e in d["evidence"]], ["PN10"])

    def test_blue_lantern_needs_judgment_no_draft(self):
        d = decide("BX02")
        self.assertEqual(d["routing"], "needs_judgment")
        self.assertFalse(d["draft_eligible"])
        self.assertIn("PN12", [e["source_id"] for e in d["evidence"]])

    def test_cedar_suppressed_and_opt_out_recorded_locally(self):
        data = FakeData()
        out = process_business(data, "BX03")
        self.assertEqual(out["routing"], "suppressed")
        self.assertEqual(data.get_local_opt_out("BX03")["source_id"], "PN07")
        self.assertEqual(data.drafts, {})

    def test_other_planted_notes(self):
        expect = {"B0076": "suppressed", "B0034": "scheduled_later", "B0155": "scheduled_later",
                  "B0018": "needs_judgment", "B0011": "needs_judgment", "B0098": "needs_judgment",
                  "B0097": "needs_judgment", "B0044": "needs_judgment"}
        for bid, routing in expect.items():
            self.assertEqual(decide(bid)["routing"], routing, bid)
        self.assertEqual(decide("B0034")["due_date"], "2027-01-04")
        self.assertEqual(decide("B0155")["due_date"], "2027-03-01")

    def test_nobody_besides_juniper_is_ready(self):
        data = FakeData()
        ready = [b for b in data.businesses if decide(b, data=data)["routing"] == "ready_for_review"]
        self.assertEqual(ready, ["BX01"])

    def test_every_decision_has_contract_fields(self):
        keys = {"relationship_id", "type", "name", "stage", "routing", "decision_reason", "evidence", "contact_permissions",
                "next_action", "owner", "due_date", "draft_eligible", "approval_status", "audit_history"}
        for b in FakeData().businesses:
            self.assertEqual(set(decide(b)), keys)


class ClassifyEdges(unittest.TestCase):
    def test_fig_florist_is_not_an_opt_out(self):
        note = next(n for n in FakeData().notes if n["note_id"] == "PN13")
        self.assertEqual(classify_note(note)["category"], "scheduled_later")

    def test_unrecognised_inbound_fails_closed(self):
        c = classify_note({"note_id": "X", "at": "2026-12-14T09:00:00-06:00", "kind": "reply", "direction": "in",
                           "text": "Sure, sounds interesting."})
        self.assertTrue(c["needs_human"])


class Idempotency(unittest.TestCase):
    def test_reprocessing_creates_nothing_new(self):
        data = FakeData()
        for _ in range(2):
            for b in data.businesses:
                process_business(data, b)
        first = (len(data.drafts), len(data.tasks), len(data.audit), len(data.opt_outs))
        for b in data.businesses:
            process_business(data, b)
        self.assertEqual((len(data.drafts), len(data.tasks), len(data.audit), len(data.opt_outs)), first)
        self.assertEqual(first[0], 1)  # one Juniper draft, nothing else

    def test_reprocessing_keeps_a_directors_edit(self):
        data = FakeData()
        did = process_business(data, "BX01")["draft_id"]
        data.update_draft(did, body="Edited by the director. QWELL here. Reply \"stop\" to opt out.")
        process_business(data, "BX01")
        self.assertTrue(data.drafts[did]["body"].startswith("Edited by the director"))


class DrafterFailure(unittest.TestCase):
    def test_claude_failure_falls_back_to_the_template(self):
        class Broken:
            generated_by = "claude"

            def draft(self, decision, note):
                raise RuntimeError("no credits")

        data = FakeData()
        out = process_business(data, "BX01", drafter=Broken())
        self.assertEqual(out["routing"], "ready_for_review")
        self.assertEqual(data.drafts[out["draft_id"]]["generated_by"], "template")
        self.assertEqual(out["violations"], ["drafter_error:RuntimeError"])

    def test_claude_text_that_breaks_a_rule_is_replaced(self):
        class Sloppy:
            generated_by = "claude"

            def draft(self, decision, note):
                return {"subject": "Hi", "body": "QWELL here: we reached 4,500 people.", "generated_by": "claude", "usage": None}

        data = FakeData()
        out = process_business(data, "BX01", drafter=Sloppy())
        self.assertEqual(data.drafts[out["draft_id"]]["generated_by"], "template")
        self.assertTrue(any(v.startswith("number_not_in_evidence") for v in out["violations"]))


class Approval(unittest.TestCase):
    def test_approve_records_in_outbox_once(self):
        data = FakeData()
        did = process_business(data, "BX01")["draft_id"]
        r1, r2 = approve_draft(data, did), approve_draft(data, did)
        self.assertEqual(r1["status"], "recorded_not_sent")
        self.assertEqual(len(data.outbox), 1)
        self.assertEqual(r2["status"], "recorded_not_sent")

    def test_opt_out_arriving_before_approval_blocks_send(self):
        data = FakeData()
        did = process_business(data, "BX01")["draft_id"]
        data.notes.append({"note_id": "PN99", "at": "2026-12-14T10:30:00-06:00", "business_id": "BX01",
                           "business_name": "Juniper Co-op", "kind": "opt_out", "direction": "in", "channel": "email",
                           "from_role": "Community programs manager", "text": "Please stop contacting us.", "source_id": None})
        data.clock = "2026-12-14T11:00:00-06:00"
        r = approve_draft(data, did)
        self.assertEqual(r["status"], "blocked")
        self.assertEqual(data.outbox, [])
        self.assertEqual(data.get_relationship("BX01")["routing"], "suppressed")

    def test_edited_draft_that_invents_a_number_is_blocked(self):
        data = FakeData()
        did = process_business(data, "BX01")["draft_id"]
        data.update_draft(did, body=data.drafts[did]["body"] + "\nLast year we reached 4,500 people.")
        self.assertEqual(approve_draft(data, did)["status"], "blocked")
        self.assertEqual(data.outbox, [])


class DraftValidator(unittest.TestCase):
    FACTS = "Could you send a one-page sponsorship overview by Friday? 2026-12-18"

    def check(self, body):
        return guardrails.validate_draft(body, "Hi", self.FACTS)

    def test_clean_draft_passes(self):
        self.assertEqual(self.check('Hello from QWELL. We will send it by December 18. Reply "stop" to opt out.'), [])

    def test_catches_each_violation(self):
        self.assertIn("missing_opt_out_line", self.check("Hello from QWELL."))
        self.assertIn("missing_qwell_attribution", self.check('Hello. Reply "stop" to opt out.'))
        self.assertIn("tax_id_or_ein_mentioned", self.check('QWELL EIN 12-3456789. Reply "stop".'))
        self.assertIn("claims_attachment_that_does_not_exist", self.check('QWELL: see attached. Reply "stop".'))
        self.assertTrue(any(p.startswith("number_not_in_evidence") for p in self.check('QWELL: 18% less lonely. Reply "stop".')))
        self.assertIn("unsupplied_url", self.check('QWELL: https://x.example. Reply "stop".'))


if __name__ == "__main__":
    unittest.main()
