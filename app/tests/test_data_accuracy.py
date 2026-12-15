"""Data liaison checks: everything the dashboard shows from the fixture must match the starter pack.

    python -m unittest discover -s app/tests -v

Needs the starter pack (claudeimpactlabATX) next to this repo, or QWELL_PACK_DIR pointing at it.
Skipped when the pack isn't there. Never reads answer-keys/.
"""

from __future__ import annotations

import csv
import json
import os
import sys
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = APP_DIR.parent
sys.path.insert(0, str(APP_DIR))

import agent_sync  # noqa: E402

PACK = Path(os.environ.get("QWELL_PACK_DIR") or REPO_DIR.parent / "claudeimpactlabATX")
DATA = PACK / "data"
TRACK2 = DATA / "fundraising" / "track2"
EVENT_DAY = "2026-12-14T10:00:00-06:00"


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@unittest.skipUnless((TRACK2 / "prospect_notes.jsonl").is_file(), f"starter pack not found at {PACK}")
class DataAccuracyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.decisions = json.loads((APP_DIR / "data" / "decisions.fixture.json").read_text(encoding="utf-8"))["decisions"]
        cls.notes = {n["note_id"]: n for n in read_jsonl(TRACK2 / "prospect_notes.jsonl")}
        cls.timeline = {e["event_id"]: e for e in read_jsonl(DATA / "story" / "alex_timeline.jsonl")}
        cls.businesses = {}
        for path in (TRACK2 / "prospects_extra.csv", DATA / "shared" / "businesses.csv"):
            for row in read_csv(path):
                cls.businesses.setdefault(row["business_id"], row)
        cls.dnc = {r["entity_id"] for r in read_csv(DATA / "fundraising" / "do_not_contact.csv")}
        cls.sources = {r["source_id"]: r for r in read_csv(TRACK2 / "public-sources" / "index.csv")}

    def test_every_quote_is_verbatim_with_its_date_and_source(self):
        for d in self.decisions:
            for e in d["evidence"]:
                sid = e["source_id"]
                with self.subTest(relationship=d["relationship_id"], source=sid):
                    if sid in self.notes:
                        n = self.notes[sid]
                        self.assertEqual(e["quote"], n["text"])
                        self.assertEqual(e["at"], n["at"])
                        self.assertEqual(e["from_role"], n["from_role"])
                        self.assertEqual(e["public_source"], n["source_id"])
                        self.assertEqual(n["business_id"], d["relationship_id"])
                    else:
                        ev = self.timeline[sid]
                        self.assertIn(e["quote"], ev["body"])
                        self.assertEqual(e["at"], ev["at"])
                    self.assertEqual(e["date"], e["at"][:10])

    def test_visible_from_is_the_latest_evidence(self):
        for d in self.decisions:
            with self.subTest(relationship=d["relationship_id"]):
                self.assertEqual(d["visible_from"], max(e["at"] for e in d["evidence"]))

    def test_business_records_and_recipients_match_the_pack(self):
        for d in self.decisions:
            b = d.get("business")
            if not b:
                continue
            with self.subTest(relationship=d["relationship_id"]):
                row = self.businesses[d["relationship_id"]]
                self.assertEqual(b["name"], row["name"])
                self.assertEqual(d["name"], row["name"])
                self.assertEqual(b["public_email"], row["public_email"])
                self.assertEqual(b["partner_status"], row["partner_status"])
                self.assertEqual(b["on_dnc_list"], d["relationship_id"] in self.dnc)
                if d.get("outreach"):
                    self.assertEqual(d["outreach"]["to"], row["public_email"])

    def test_alex_recipient_and_permissions_match_the_pack(self):
        alex = next(d for d in self.decisions if d["relationship_id"] == "P-ALEX")
        self.assertEqual(alex["outreach"]["to"], self.timeline["AX-01"]["from_address"])
        latest: dict[str, tuple[str, str]] = {}
        for row in read_csv(DATA / "shared" / "contact_preferences_history.csv"):
            if row["entity_id"] == "P-ALEX" and row["effective_at"] <= alex["visible_from"]:
                if row["purpose"] not in latest or row["effective_at"] >= latest[row["purpose"]][0]:
                    latest[row["purpose"]] = (row["effective_at"], row["new_status"])
        for purpose, status in alex["contact_permissions"].items():
            with self.subTest(purpose=purpose):
                self.assertEqual(status, latest.get(purpose, ("", "no_record"))[1])

    def test_public_sources_ps008_to_ps010(self):
        expected = {"PS008": ("BX01", "Juniper Co-op"), "PS009": ("BX02", "Blue Lantern"), "PS010": ("BX03", "Cedar Studio")}
        for sid, (bid, name) in expected.items():
            with self.subTest(source=sid):
                row = self.sources[sid]
                self.assertEqual(row["business_id"], bid)
                self.assertEqual(row["contact_route"], self.businesses[bid]["public_email"])
                page = (TRACK2 / "public-sources" / f"{sid}.md").read_text(encoding="utf-8")
                self.assertIn(f"Business named: {name}", page)
                self.assertIn(row["published"], page)
                self.assertIn(self.businesses[bid]["public_email"], page)

    def test_agent_routing_on_pack_notes_matches_the_dashboard(self):
        agent = agent_sync.load_agent()
        self.assertIsNotNone(agent)
        notes = list(self.notes.values())
        for d in self.decisions:
            if not d.get("business"):
                continue
            with self.subTest(relationship=d["relationship_id"]):
                routed = agent_sync.agent_route(agent, d, notes, EVENT_DAY)
                self.assertEqual(routed["routing"], d["routing"])
                self.assertEqual(routed["due_date"], d["due_date"])
                self.assertEqual(bool(routed["draft_eligible"]), bool(d["draft_eligible"]))

    def test_drafts_only_use_facts_from_their_evidence(self):
        agent = agent_sync.load_agent()
        for d in self.decisions:
            if d.get("draft"):
                with self.subTest(relationship=d["relationship_id"]):
                    self.assertEqual(agent_sync.draft_problems(agent, d, d["draft"]["subject"], d["draft"]["body"]), [])


if __name__ == "__main__":
    unittest.main()
