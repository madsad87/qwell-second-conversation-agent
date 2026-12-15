"""Alex (P-ALEX / D-ALEX) through the agent, and the data layer behind it, on the starter pack's real files.

Needs the pack: set STARTER_PACK_DIR (skipped otherwise). The clock is pinned per test; the outbox is in memory.
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from qwell_agent import people  # noqa: E402
from qwell_agent.data_layer import DEDUPE, DataLayer  # noqa: E402
from qwell_agent.drafting import TemplateDrafter  # noqa: E402
from qwell_agent.service import Service  # noqa: E402
from qwell_agent.stopgap_data import PACK  # noqa: E402

HAVE_PACK = (Path(PACK) / "data" / "fundraising" / "track2" / "platform-exports").is_dir()
CONTRACT_KEYS = {"relationship_id", "type", "name", "stage", "routing", "decision_reason", "evidence", "contact_permissions",
                 "next_action", "owner", "due_date", "draft_eligible", "approval_status", "audit_history"}


class OfflineData(DataLayer):
    """The real data layer with an in-memory outbox (the mock API's POST /outbox is not running in tests)."""

    def __init__(self, clock):
        super().__init__(state_path=Path(tempfile.mkdtemp()) / "state.json", clock=clock)
        self.sent = []

    def post_outbox(self, draft_id, purpose="direct_reply"):
        d = self.s["drafts"][str(draft_id)]
        rid = d["relationship_id"]
        if d["status"] == "approved" and rid in self.s["outbox"]:
            o = self.s["outbox"][rid]
            return {"status": o["status"], "outbox_id": o["id"], "warnings": []}
        perms = self.get_contact_permissions(entity_id=rid)
        if purpose != "direct_reply" and perms.get(purpose, {}).get("status") in ("paused", "opted_out"):
            return {"status": "suppressed", "reason": f"preference_{perms[purpose]['status']}"}  # like the mock's 409
        self.sent.append({"draft_id": draft_id, "to": d["to"], "purpose": purpose})
        self.s["outbox"][rid] = {"id": f"OB-{len(self.sent):04d}", "status": "recorded_not_sent", "warnings": []}
        d["status"] = "approved"
        return {"status": "recorded_not_sent", "outbox_id": self.s["outbox"][rid]["id"], "warnings": []}


def alex(clock):
    data = OfflineData(clock)
    return data, people.process(data)


@unittest.skipUnless(HAVE_PACK, "set STARTER_PACK_DIR to the starter pack")
class Gifts(unittest.TestCase):
    def test_dec_1_gift_listed_twice_is_counted_once(self):
        gifts = OfflineData("2026-12-14T09:00:00-06:00").list_gifts("D-ALEX")
        self.assertEqual([g["reference_code"] for g in gifts], ["DEMO-AX-1103", "DEMO-AX-1201"])
        dec1 = gifts[1]
        self.assertEqual(dec1["platform_id"], "AB44484415")
        self.assertEqual(len(dec1["sources"]), 2)  # both export lines kept on the one gift
        self.assertEqual([d["rule"] for d in dec1["duplicates"]], ["same_platform_id"])
        self.assertEqual(sum(g["amount_cents"] for g in gifts), 5000)

    def test_jan_3_gift_hidden_before_its_date(self):
        before = OfflineData("2027-01-02T23:59:00-06:00").list_gifts("D-ALEX")
        after = OfflineData("2027-01-03T09:00:00-06:00").list_gifts("D-ALEX")
        self.assertNotIn("DEMO-AX-0103", [g["reference_code"] for g in before])
        self.assertIn("DEMO-AX-0103", [g["reference_code"] for g in after])
        self.assertEqual(len(before), 2)
        self.assertEqual(len(after), 3)

    def test_jan_12_summary_is_two_25_gifts_totalling_50(self):
        _, d = alex("2027-01-13T09:00:00-06:00")
        self.assertEqual(d["routing"], "ready_for_review")
        self.assertEqual((d["year_summary"]["year"], d["year_summary"]["count"], d["year_summary"]["total"]), ("2026", 2, "$50"))
        self.assertEqual([g["amount"] for g in d["year_summary"]["gifts"]], ["$25", "$25"])
        self.assertIn("2 gifts, $50 in total", d["draft"]["body"])
        self.assertNotIn("DEMO-AX-0103", d["draft"]["body"])
        self.assertIn("DEMO-AX-0103 on 2027-01-03 counts toward 2027", d["decision_reason"])
        self.assertEqual(d["outreach"]["purpose"], "direct_reply")
        self.assertEqual(d["evidence"][0]["source_id"], "AX-20")

    def test_cross_platform_gift_counted_once(self):
        gifts = OfflineData("2026-12-14T09:00:00-06:00").list_gifts("D0060")
        oct9 = [g for g in gifts if g["date"] == "2026-10-09"]
        self.assertEqual(len(oct9), 1)
        self.assertEqual({s["platform_id"] for s in oct9[0]["sources"]}, {"AB64482470", "BU-6992618"})

    def test_same_rules_as_the_duplicates_export(self):
        data = OfflineData("2027-01-15T23:59:00-06:00")
        self.assertEqual(data.list_duplicates(), DEDUPE.find_duplicates(DEDUPE.load_pack(PACK)[0]))


@unittest.skipUnless(HAVE_PACK, "set STARTER_PACK_DIR to the starter pack")
class Preferences(unittest.TestCase):
    def test_before_dec_8_appeals_are_on(self):
        _, d = alex("2026-12-07T09:00:00-06:00")
        self.assertEqual(d["contact_permissions"]["fundraising_appeals"], "opted_in")
        self.assertEqual(d["blocked_purposes"], [])

    def test_after_dec_8_appeal_blocked_update_allowed(self):
        _, d = alex("2026-12-14T09:00:00-06:00")
        self.assertEqual(d["contact_permissions"]["fundraising_appeals"], "paused")  # paused, not unsubscribed
        self.assertEqual(d["contact_permissions"]["program_updates"], "opted_in")
        checks = {(c["purpose"], c.get("campaign")): c["allowed"] for c in d["outreach_checks"]}
        self.assertFalse(checks[("fundraising_appeals", None)])
        self.assertFalse(checks[("fundraising_appeals", "C02 Year-end appeal 2026")])
        self.assertTrue(checks[("program_updates", None)])
        self.assertEqual(d["routing"], "ready_for_review")
        self.assertEqual(d["outreach"]["purpose"], "program_updates")
        self.assertIn("Fundraising emails stay paused", d["draft"]["body"])
        self.assertEqual(d["evidence"][1]["source_id"], "AX-14")

    def test_appeal_draft_cannot_be_approved_after_pause(self):
        data, d = alex("2026-12-14T09:00:00-06:00")
        draft = data.latest_draft("P-ALEX")
        self.assertEqual(data.post_outbox(draft["draft_id"], purpose="fundraising_appeals")["status"], "suppressed")

    def test_reply_unsubscribe_is_honoured_even_though_the_list_lacks_it(self):
        data = OfflineData("2026-12-14T09:00:00-06:00")
        perms = data.get_contact_permissions("D0138")
        self.assertEqual({v["status"] for v in perms.values()}, {"opted_out"})
        self.assertEqual(perms["program_updates"]["source"], "donor reply DR025")
        pause = data.get_contact_permissions("D0188")
        self.assertEqual((pause["fundraising_appeals"]["status"], pause["program_updates"]["status"]), ("paused", "opted_in"))


@unittest.skipUnless(HAVE_PACK, "set STARTER_PACK_DIR to the starter pack")
class Capacity(unittest.TestCase):
    def test_before_dec_3_past_gifts_only(self):
        _, d = alex("2026-12-02T09:00:00-06:00")
        self.assertEqual(d["capacity"]["kinds"], ["past_gifts"])
        self.assertEqual(d["capacity"]["reads_as"], "Past gifts only; capacity unknown")

    def test_after_dec_3_interest_with_no_range_and_no_score(self):
        _, d = alex("2026-12-04T09:00:00-06:00")
        cap = d["capacity"]
        self.assertEqual(cap["kinds"], ["expressed_interest", "past_gifts"])
        self.assertEqual(cap["reads_as"], "Interest in a larger gift, no stated range")
        self.assertIsNone(cap["stated_range"])
        self.assertFalse({"score", "rating", "wealth"} & set(cap))
        self.assertEqual(d["routing"], "needs_judgment")  # a person decides; no ask drafted
        self.assertNotIn("draft", d)


@unittest.skipUnless(HAVE_PACK, "set STARTER_PACK_DIR to the starter pack")
class Story(unittest.TestCase):
    def test_signup_only_goes_to_a_person(self):
        _, d = alex("2026-11-02T09:00:00-06:00")
        self.assertEqual((d["routing"], d["gifts"]["count"]), ("needs_judgment", 0))

    def test_first_gift_gets_a_mission_update_quoted_verbatim(self):
        data, d = alex("2026-11-20T09:00:00-06:00")
        self.assertEqual(d["routing"], "ready_for_review")
        update = d["evidence"][0]
        self.assertEqual(update["source_id"], "PU04")
        pu04 = next(u for u in data.list_program_updates() if u["update_id"] == "PU04")
        self.assertEqual(update["quote"], pu04["body"])
        self.assertIn(pu04["body"], d["draft"]["body"])

    def test_evidence_quotes_are_verbatim(self):
        data, d = alex("2026-12-14T09:00:00-06:00")
        bodies = {e["event_id"]: e["body"] for e in data.list_story_events()}
        for e in d["evidence"]:
            if e["source_id"] in bodies:
                self.assertIn(e["quote"], bodies[e["source_id"]])
                self.assertEqual(e["date"], next(x["at"][:10] for x in data.list_story_events() if x["event_id"] == e["source_id"]))

    def test_pu08_is_held_back_not_sent(self):
        _, d = alex("2026-12-20T09:00:00-06:00")
        self.assertNotIn("PU08", [e["source_id"] for e in d["evidence"]])
        self.assertTrue(any(f.startswith("PU08") for f in d["data_flags"]))
        self.assertNotIn("3,698", d["draft"]["body"])

    def test_paused_read_only_view_writes_nothing(self):
        data = OfflineData("2026-12-14T09:00:00-06:00")
        d = people.present_all(data, write=False)[0]
        self.assertEqual((d["relationship_id"], d["routing"], d["draft_eligible"]), ("P-ALEX", "ready_for_review", False))
        self.assertEqual({k: v for k, v in data.count_records().items() if v}, {})

    def test_after_the_update_is_approved_next_one_is_scheduled(self):
        data, _ = alex("2026-12-14T09:00:00-06:00")
        self.assertEqual(people.approve(data, "P-ALEX", {})[0], 201)
        d = people.process(data)
        self.assertEqual((d["routing"], d["due_date"]), ("scheduled_later", "2026-12-17"))


@unittest.skipUnless(HAVE_PACK, "set STARTER_PACK_DIR to the starter pack")
class ServiceWithDataLayer(unittest.TestCase):
    def service(self, clock="2026-12-14T10:00:00-06:00"):
        return Service(OfflineData(clock), TemplateDrafter())

    def test_minimum_demo_and_alex_through_the_service(self):
        payload = self.service().decisions()
        d = {x["relationship_id"]: x for x in payload["decisions"]}
        self.assertEqual(d["BX01"]["routing"], "ready_for_review")
        self.assertEqual(d["BX02"]["routing"], "needs_judgment")
        self.assertEqual(d["BX03"]["routing"], "suppressed")
        self.assertEqual(d["P-ALEX"]["routing"], "ready_for_review")
        for x in d.values():
            self.assertTrue(CONTRACT_KEYS <= set(x), x["relationship_id"])
        m = payload["metrics"]
        self.assertEqual(m["duplicates_prevented"], 2)
        self.assertGreaterEqual(m["preferences_reconciled"], 1)
        self.assertEqual(m["drafts_prepared"], 2)

    def test_reprocessing_creates_nothing_new(self):
        s = self.service()
        s.decisions()
        before = (len(s.data.s["drafts"]), len(s.data.s["audit"]), len(s.data.s["tasks"]))
        s.decisions()
        self.assertEqual((len(s.data.s["drafts"]), len(s.data.s["audit"]), len(s.data.s["tasks"])), before)

    def test_approve_alex_records_program_update_once(self):
        s = self.service()
        s.decisions()
        status, body = s.approve("P-ALEX", {})
        self.assertEqual(status, 201, body)
        self.assertEqual(s.data.sent[-1]["purpose"], "program_updates")
        status, body = s.approve("P-ALEX", {})
        self.assertEqual((status, body.get("idempotent")), (200, True))
        self.assertEqual(len([x for x in s.data.sent if x["to"] == "alex.reyes@example.net"]), 1)

    def test_alex_edit_with_invented_number_is_refused(self):
        s = self.service()
        s.decisions()
        draft = s.data.latest_draft("P-ALEX")
        status, body = s.approve("P-ALEX", {"body": draft["body"].replace("$25 monthly", "$40 monthly")})
        self.assertEqual((status, body["reason"]), (409, "draft_rule_broken"))
        self.assertEqual(s.data.latest_draft("P-ALEX")["body"], draft["body"])  # the rejected edit did not stick

    def test_hold_alex(self):
        s = self.service()
        s.decisions()
        self.assertEqual(s.hold("P-ALEX", {"note": "wait"})[0], 200)
        d = {x["relationship_id"]: x for x in s.decisions()["decisions"]}
        self.assertEqual(d["P-ALEX"]["approval_status"], "held")


if __name__ == "__main__":
    unittest.main()
