import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fakes import FakeData  # noqa: E402
from qwell_agent.drafting import TemplateDrafter  # noqa: E402
from qwell_agent.service import Service  # noqa: E402


def service():
    s = Service(FakeData(), TemplateDrafter())
    s.data.businesses["BX01"].setdefault("city", "San Marcos")
    return s


class ServiceRoutes(unittest.TestCase):
    def test_decisions_carry_dashboard_fields(self):
        d = {x["relationship_id"]: x for x in service().decisions()["decisions"]}
        j = d["BX01"]
        self.assertEqual(j["draft"]["subject"], "Following up from QWELL")
        self.assertEqual(j["outreach"]["purpose"], "direct_reply")
        self.assertEqual(j["outreach"]["related_id"], "PN14")
        self.assertTrue(all("at" in e and "from_role" in e for e in j["evidence"]))
        self.assertNotIn("draft", d["BX02"])
        self.assertNotIn("draft", d["BX03"])

    def test_rejected_edit_does_not_stick(self):
        s = service()
        s.decisions()
        status, body = s.approve("BX01", {"subject": "Hi", "body": "QWELL, [name]. Reply \"stop\" to opt out."})
        self.assertEqual((status, body["reason"]), (409, "placeholder_left"))
        status, body = s.approve("BX01", {})  # the original, valid draft must still be approvable
        self.assertEqual(status, 201)
        self.assertEqual(len(s.data.outbox), 1)

    def test_approve_twice_records_once(self):
        s = service()
        s.decisions()
        self.assertEqual(s.approve("BX01", {})[0], 201)
        status, body = s.approve("BX01", {})
        self.assertEqual((status, body["idempotent"]), (200, True))
        self.assertEqual(len(s.data.outbox), 1)

    def test_no_draft_means_refused(self):
        s = service()
        s.decisions()
        for rid in ("BX02", "BX03"):
            self.assertEqual(s.approve(rid, {})[1]["reason"], "not_draft_eligible")
        self.assertEqual(s.data.outbox, [])

    def test_hold_then_approve_is_still_possible_but_approved_cannot_be_held(self):
        s = service()
        s.decisions()
        self.assertEqual(s.hold("BX01", {"note": "wait for Clayton"})[0], 200)
        s.approve("BX01", {})
        self.assertEqual(s.hold("BX01", {})[0], 409)

    def test_chat_refuses_to_bypass_policy(self):
        s = service()
        a = s.chat({"question": "Send Cedar a follow-up email"})
        self.assertIn("can't", a["answer"])
        self.assertEqual(a["relationship_id"], "BX03")
        self.assertEqual(s.data.outbox, [])


if __name__ == "__main__":
    unittest.main()
