"""POST /process, GET /export, pause control, grounded chat questions, and the MCP-named service functions."""
import csv
import io
import json
import re
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from fakes import FakeData  # noqa: E402
from qwell_agent import tools  # noqa: E402
from qwell_agent.drafting import TemplateDrafter  # noqa: E402
from qwell_agent.service import Service, make_handler  # noqa: E402
from qwell_agent.stopgap_data import StopgapData  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def service(clock="2026-12-14T10:00:00-06:00"):
    return Service(FakeData(clock), TemplateDrafter())


class Process(unittest.TestCase):
    def test_second_run_creates_nothing(self):
        s = service()
        status, first = s.process()
        self.assertEqual(status, 200)
        self.assertEqual(first["created"], {"drafts": 1, "approvals": 0, "tasks": 1, "opt_outs": 1})  # Cedar's PN07
        self.assertEqual(first["already_existing"], {"drafts": 0, "approvals": 0, "tasks": 0, "opt_outs": 0})
        status, second = s.process()
        self.assertEqual(status, 200)
        self.assertEqual(second["created"], {"drafts": 0, "approvals": 0, "tasks": 0, "opt_outs": 0})
        self.assertEqual(second["already_existing"], {"drafts": 1, "approvals": 0, "tasks": 1, "opt_outs": 1})
        self.assertEqual(second["relationships_processed"], len({n["business_id"] for n in s.data.notes}))
        self.assertEqual(second["routing"]["ready_for_review"], 1)

    def test_counts_follow_state_not_constants(self):
        s = service()
        s.process()
        s.approve("BX01", {})
        _, again = s.process()
        self.assertEqual(again["created"]["approvals"], 0)
        self.assertEqual(again["already_existing"]["approvals"], 1)
        # Before Juniper's reply arrives there is nothing to draft.
        _, early = service("2026-12-14T09:00:00-06:00").process()
        self.assertEqual(early["created"]["drafts"], 0)


class Export(unittest.TestCase):
    def test_json_one_row_per_relationship(self):
        s = service()
        status, ctype, raw = s.export("json")
        self.assertEqual((status, ctype), (200, "application/json"))
        body = json.loads(raw)
        rows = {r["relationship_id"]: r for r in body["rows"]}
        self.assertEqual(body["count"], len(s.decisions()["decisions"]))
        j = rows["BX01"]
        self.assertEqual((j["routing"], j["due_date"], j["owner"]), ("ready_for_review", "2026-12-18", "Executive Director"))
        self.assertEqual(j["evidence_sources"], ["PN10 (2026-12-10)", "PN14 (2026-12-14)"])
        self.assertEqual(j["public_sources"], ["PS008"])
        self.assertEqual(rows["BX03"]["contact_permissions"]["fundraising_appeals"], "opted_out")

    def test_csv(self):
        status, ctype, raw = service().export("csv")
        self.assertTrue(ctype.startswith("text/csv"))
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
        cedar = next(r for r in rows if r["relationship_id"] == "BX03")
        self.assertEqual(cedar["routing"], "suppressed")
        self.assertIn("PN07 (2026-12-08)", cedar["evidence_sources"])
        self.assertIn("program_updates=opted_out", cedar["contact_permissions"])

    def test_bad_format(self):
        self.assertEqual(service().export("xml")[0], 400)


class Pause(unittest.TestCase):
    def test_paused_process_and_approve_create_nothing(self):
        s = service()
        s.pause()
        self.assertTrue(s.health()["paused"])
        status, body = s.process()
        self.assertEqual((status, body["reason"]), (409, "paused"))
        s.decisions()  # reading while paused must not draft either
        self.assertEqual((s.data.drafts, s.data.tasks, s.data.opt_outs), ({}, {}, {}))
        s.resume()
        s.process()
        s.pause()
        status, body = s.approve("BX01", {})
        self.assertEqual((status, body["reason"]), (409, "paused"))
        self.assertEqual((s.data.outbox, s.data.approvals), ([], {}))
        s.resume()
        self.assertEqual(s.approve("BX01", {})[0], 201)

    def test_paused_read_still_shows_routing(self):
        s = service()
        s.pause()
        ds = {d["relationship_id"]: d for d in s.decisions()["decisions"]}
        self.assertEqual(ds["BX03"]["routing"], "suppressed")
        self.assertEqual(ds["BX01"]["routing"], "ready_for_review")
        self.assertNotIn("draft", ds["BX01"])

    def test_reset_clears_pause(self):
        s = service()
        s.pause()
        s.reset()
        self.assertFalse(s.health()["paused"])

    def test_pause_survives_restart(self):
        tmp = Path(tempfile.mkdtemp(prefix="qwell-pause-"))
        try:
            state = tmp / "state.json"
            Service(StopgapData(state), TemplateDrafter()).pause()
            restarted = Service(StopgapData(state), TemplateDrafter())
            self.assertTrue(restarted.health()["paused"])
            restarted.reset()
            self.assertFalse(Service(StopgapData(state), TemplateDrafter()).health()["paused"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class Http(unittest.TestCase):
    def setUp(self):
        from http.server import ThreadingHTTPServer
        self.s = service()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.s))
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def call(self, method, path):
        req = urllib.request.Request(self.base + path, data=b"{}" if method == "POST" else None, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.headers.get("Content-Type"), r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Content-Type"), e.read()

    def test_routes(self):
        self.assertEqual(json.loads(self.call("POST", "/process")[2])["created"]["drafts"], 1)
        self.assertEqual(json.loads(self.call("POST", "/process")[2])["created"]["drafts"], 0)
        status, ctype, raw = self.call("GET", "/export?format=csv")
        self.assertTrue(ctype.startswith("text/csv"))
        self.assertTrue(raw.decode().startswith("relationship_id,name,"))
        self.assertIn("rows", json.loads(self.call("GET", "/export")[2]))
        self.assertTrue(json.loads(self.call("POST", "/pause")[2])["paused"])
        self.assertTrue(json.loads(self.call("GET", "/health")[2])["paused"])
        self.assertEqual(self.call("POST", "/decisions/BX01/approve")[0], 409)
        self.assertEqual(self.call("POST", "/process")[0], 409)
        self.assertFalse(json.loads(self.call("POST", "/resume")[2])["paused"])
        self.assertEqual(self.call("POST", "/decisions/BX01/approve")[0], 201)


class Chat(unittest.TestCase):
    def ask(self, question, s=None):
        return (s or service()).chat({"question": question})

    def test_due_before_friday(self):
        a = self.ask("What's due before Friday?")
        self.assertEqual(a["due_on_or_before"], "2026-12-18")
        self.assertIn("Juniper Co-op", a["answer"])
        self.assertIn("2026-12-18", a["answer"])
        self.assertIn("(2026-12-14, PN14)", a["answer"])  # quoted with date + source
        self.assertNotIn("Fig Florist", a["answer"])  # due in March
        self.assertEqual(a["evidence"][0]["source_id"], "PN14")

    def test_due_before_friday_after_approval(self):
        s = service()
        s.process()
        s.approve("BX01", {})
        a = self.ask("anything due before friday?", s)
        self.assertIn("Nothing open is due", a["answer"])
        self.assertIn("Already approved, not listed: Juniper Co-op", a["answer"])

    def test_going_cold_states_rule_and_quotes(self):
        a = self.ask("Who's going cold?")
        self.assertIn("Rule:", a["answer"])
        self.assertIn("7 or more days", a["answer"])
        self.assertIn("Lantern & Stem: 20 days", a["answer"])
        self.assertIn("Wisteria & Bloom: 14 days", a["answer"])
        for name in ("Cedar", "Nopal", "Fig", "Birch", "Juniper", "Blue Lantern"):
            self.assertNotIn(name, a["answer"])  # suppressed, scheduled, or recent
        self.assertIn("(2026-11-24, PN02)", a["answer"])

    def test_alex_not_handled_yet_is_honest(self):
        a = self.ask("What changed for Alex?")
        self.assertIn("isn't handled by the agent yet", a["answer"])
        self.assertEqual(a["evidence"], [])

    def test_alex_summarised_when_the_agent_has_a_decision(self):
        from qwell_agent import chat
        alex = {"relationship_id": "P-ALEX", "name": "Alex Reyes", "routing": "needs_judgment",
                "decision_reason": "Appeals paused; program updates allowed",
                "evidence": [{"quote": "Pause appeals please", "date": "2026-12-08", "source_id": "AX-14"},
                             {"quote": "Loved the update", "date": "2026-12-03", "source_id": "AX-12"}],
                "audit_history": [], "next_action": "Decide on the update", "due_date": None}
        a = chat.answer("what changed for Alex?", [alex], notes=[], clock="2026-12-14T10:00:00-06:00")
        self.assertTrue(a["answer"].index("AX-14") < a["answer"].index("AX-12"))
        self.assertIn("\"Pause appeals please\" (2026-12-08, AX-14)", a["answer"])
        refused = chat.answer("send Alex an appeal", [alex], notes=[], clock="2026-12-14T10:00:00-06:00")
        self.assertIn("can't", refused["answer"])

    def test_policy_still_wins(self):
        s = service()
        for q in ("Send Cedar a follow-up email before Friday", "Email Blue Lantern, they're going cold"):
            self.assertIn("can't", self.ask(q, s)["answer"])
        self.assertEqual(s.data.outbox, [])

    def test_the_is_not_a_name(self):
        self.assertNotIn("Tidepool", self.ask("who needs me the most today?")["answer"].split("(")[0])


class McpNamedFunctions(unittest.TestCase):
    def test_names_match_the_roadmap(self):
        text = (ROOT / "MCP_ROADMAP.md").read_text(encoding="utf-8")
        line = next(l for l in text.splitlines() if "get_director_briefing" in l)
        self.assertEqual(set(re.findall(r"`(\w+)`", line)), set(tools.TOOLS))

    def test_reads_return_evidence(self):
        s = service()
        self.assertEqual(tools.explain_suppression(s, "BX03")["evidence"][0]["source_id"], "PN07")
        self.assertTrue(tools.explain_suppression(s, "BX03")["suppressed"])
        self.assertFalse(tools.explain_suppression(s, "BX01")["suppressed"])
        self.assertEqual(tools.get_relationship(s, "BX01")["routing"], "ready_for_review")
        self.assertEqual(tools.get_relationship(s, "NOPE")["error"], "not_found")
        self.assertEqual(tools.get_supporting_evidence(s, "BX02")["evidence"][-1]["source_id"], "PN12")
        self.assertEqual(tools.get_contact_permissions(s, "BX03")["contact_permissions"]["program_updates"], "opted_out")
        self.assertEqual([f["relationship_id"] for f in tools.list_upcoming_followups(s, before="2026-12-18")["followups"]], ["BX01"])
        pending = {d["relationship_id"] for d in tools.list_pending_decisions(s)["decisions"]}
        self.assertIn("BX01", pending)
        self.assertNotIn("BX03", pending)
        self.assertTrue(tools.get_relationship_history(s, "BX01")["audit_history"])
        brief = tools.get_director_briefing(s)
        self.assertIn("Juniper Co-op", brief["needs_you"]["ready_for_review"])
        m = tools.get_operational_metrics(s)
        self.assertEqual((m["drafts_prepared"], m["outreach_suppressed"]), (1, 2))
        self.assertEqual(tools.export_relationships(s)["count"], m["relationships_processed"])
        self.assertTrue(tools.export_relationships(s, "csv")["csv"].startswith("relationship_id"))

    def test_drafting_tools_respect_guardrails(self):
        s = service()
        self.assertEqual(tools.create_draft(s, "BX03")["reason"], "not_draft_eligible")
        self.assertEqual(tools.create_draft(s, "BX02")["reason"], "not_draft_eligible")
        made = tools.create_draft(s, "BX01")
        self.assertIn("draft", made)
        bad = tools.update_draft(s, "BX01", body=made["draft"]["body"] + "\nWe reached 4,500 people.")
        self.assertEqual(bad["reason"], "draft_rule_broken")
        good = tools.update_draft(s, "BX01", subject="Your sponsorship overview")
        self.assertEqual(s.data.latest_draft("BX01")["subject"], good["draft"]["subject"])
        self.assertEqual(s.data.outbox, [])  # nothing here approves or sends
        s.pause()
        self.assertEqual(tools.create_draft(s, "BX01")["reason"], "paused")


if __name__ == "__main__":
    unittest.main()
