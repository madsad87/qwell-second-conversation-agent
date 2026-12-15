"""Tests for app/server.py against a fake mock API (stdlib unittest only).

    python -m unittest discover -s app/tests -v
"""

from __future__ import annotations

import http.client
import json
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP_DIR))

import server  # noqa: E402  (app/server.py)

EVENT_DAY = "2026-12-14T10:00:00-06:00"
JUNIPER_CLEAN = {
    "subject": "Sponsorship overview for your committee",
    "body": "Hi, thanks for the introduction. We'll send our one-page sponsorship overview by Friday.\n\n"
            "QWELL Community Foundation\n\nReply STOP and we won't contact you again.",
}
# The real synthetic prospect notes, as the agent layer's own tests use them.
_NOTES_FILE = APP_DIR.parent / "backend" / "tests" / "fixtures" / "notes.json"
PACK_NOTES = json.loads(_NOTES_FILE.read_text(encoding="utf-8")) if _NOTES_FILE.is_file() else None


class FakeMock:
    """Just enough of the starter-pack mock API: /clock, /contact-preferences, /outbox."""

    def __init__(self):
        self.now = EVENT_DAY
        self.prefs: dict[str, dict] = {}  # email -> entity
        self.outbox_posts: list[dict] = []
        self.notes: list[dict] | None = [dict(n) for n in PACK_NOTES or []]  # None = endpoint down
        self.calls: list[tuple[str, str]] = []
        self.clock_down = False
        self.paused = False
        self.lock = threading.Lock()
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _json(self, status, payload):
                raw = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def _body(self):
                n = int(self.headers.get("Content-Length") or 0)
                return json.loads(self.rfile.read(n)) if n else {}

            def do_GET(self):
                parts = urllib.parse.urlsplit(self.path)
                with fake.lock:
                    fake.calls.append(("GET", self.path))
                if parts.path == "/clock":
                    if fake.clock_down:
                        return self._json(503, {"error": "down"})
                    return self._json(200, {"now": fake.now})
                if parts.path == "/contact-preferences":
                    q = urllib.parse.parse_qs(parts.query)
                    email = (q.get("email") or [""])[0]
                    entity = fake.prefs.get(email)
                    if not entity:
                        return self._json(404, {"error": "not_found"})
                    return self._json(200, {"as_of": fake.now, "entities": [entity]})
                if parts.path == "/outbox":
                    return self._json(200, {"items": list(fake.outbox_posts)})
                if parts.path == "/health":  # the agent service's health, when this fake also plays the backend
                    return self._json(200, {"ok": True, "paused": fake.paused})
                if parts.path == "/decisions":  # the agent service, when this fake also plays the backend
                    return self._json(200, {"source": "agent", "decisions": [
                        {"relationship_id": "BX01", "name": "Juniper Co-op", "routing": "ready_for_review"}]})
                if parts.path == "/fundraising/prospect-notes":
                    if fake.notes is None:
                        return self._json(503, {"error": "unavailable"})
                    return self._json(200, {"count": len(fake.notes), "notes": fake.notes})
                return self._json(404, {"error": "not_found"})

            def do_POST(self):
                parts = urllib.parse.urlsplit(self.path)
                body = self._body()
                with fake.lock:
                    fake.calls.append(("POST", self.path))
                if parts.path == "/outbox":
                    with fake.lock:
                        fake.outbox_posts.append(body)
                        oid = f"OB-{len(fake.outbox_posts):04d}"
                    return self._json(201, {"id": oid, **body, "at": fake.now,
                                            "status": "recorded_not_sent", "warnings": []})
                if parts.path == "/outbox/reset":
                    with fake.lock:
                        fake.outbox_posts.clear()
                    return self._json(200, {"ok": True})
                if parts.path == "/clock/reset":
                    return self._json(200, {"now": fake.now})
                if parts.path == "/reset":  # the agent service's reset, when used as a backend
                    return self._json(200, {"ok": True})
                return self._json(404, {"error": "not_found"})

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def start(self):
        self.thread.start()

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def set_alex(self, program_updates: str):
        self.prefs["alex.reyes@example.net"] = {
            "entity_type": "person", "entity_id": "P-ALEX", "email": "alex.reyes@example.net",
            "do_not_contact": False,
            "preferences": [
                {"purpose": "fundraising_appeals", "status": "paused", "channel": "email",
                 "updated_at": "2026-12-08T07:50:00-06:00"},
                {"purpose": "program_updates", "status": program_updates, "channel": "email",
                 "updated_at": "2026-12-08T07:50:00-06:00"},
            ],
        }


@unittest.skipIf(PACK_NOTES is None, "backend/tests/fixtures/notes.json not found")
class DashboardTest(unittest.TestCase):
    def setUp(self):
        self.mock = FakeMock()
        self.mock.start()
        self.tmp = tempfile.mkdtemp(prefix="qwell-test-")
        self.httpd = server.build_server(0, self.mock.url, None, state_path=Path(self.tmp) / "state.json")
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.mock.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- helpers -------------------------------------------------------------
    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        headers = {}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        conn.request(method, path, body=data, headers=headers)
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        try:
            payload = json.loads(raw) if raw else None
        except ValueError:
            payload = raw
        return resp.status, payload

    def decisions(self):
        status, body = self.request("GET", "/api/decisions")
        self.assertEqual(status, 200)
        return {d["relationship_id"]: d for d in body["decisions"]}

    def outbox_count(self):
        return len(self.mock.outbox_posts)

    # -- reads ---------------------------------------------------------------
    def test_decisions_hidden_before_visible_from(self):
        self.mock.now = "2026-12-10T11:00:00-06:00"
        ds = self.decisions()
        self.assertNotIn("BX01", ds)  # Juniper's reply arrives Dec 14
        self.assertNotIn("BX02", ds)  # Blue Lantern asks Dec 11
        self.assertIn("BX03", ds)     # Cedar opted out Dec 8

    def test_decisions_visible_with_evidence_trimmed(self):
        self.mock.now = EVENT_DAY
        ds = self.decisions()
        self.assertIn("BX01", ds)
        self.assertEqual(len(ds["BX01"]["evidence"]), 2)
        self.assertNotIn("visible_from", ds["BX01"])

    def test_visibility_boundaries(self):
        # Alex's decision is visible from Dec 8 07:50; AX-07 (Nov 18), AX-12 (Dec 3) and AX-14 (Dec 8) all qualify.
        self.mock.now = "2026-12-08T07:50:00-06:00"
        ds = self.decisions()
        self.assertEqual({e["source_id"] for e in ds["P-ALEX"]["evidence"]}, {"AX-14", "AX-12", "AX-07"})
        # Petal (PN11, Dec 10 12:00) is not yet visible at 11:59.
        self.mock.now = "2026-12-10T11:59:00-06:00"
        self.assertNotIn("B0018", self.decisions())

    # -- approve -------------------------------------------------------------
    def test_approve_juniper_with_placeholder_refused(self):
        draft = dict(JUNIPER_CLEAN, body=JUNIPER_CLEAN["body"] + "\n[Add the date of the call]")
        status, body = self.request("POST", "/api/decisions/BX01/approve", draft)
        self.assertEqual(status, 409, body)
        self.assertEqual(body["reason"], "placeholder_left")
        self.assertEqual(self.outbox_count(), 0)

    def test_fixture_drafts_pass_the_agents_draft_rules(self):
        status, body = self.request("POST", "/api/decisions/BX01/approve", {})
        self.assertEqual(status, 201, body)
        self.mock.set_alex("opted_in")
        status, body = self.request("POST", "/api/decisions/P-ALEX/approve", {})
        self.assertEqual(status, 201, body)

    def test_edited_draft_with_invented_number_refused(self):
        draft = dict(JUNIPER_CLEAN, body=JUNIPER_CLEAN["body"].replace("by Friday.", "by Friday. Members feel 18% less lonely."))
        status, body = self.request("POST", "/api/decisions/BX01/approve", draft)
        self.assertEqual(status, 409, body)
        self.assertEqual(body["reason"], "draft_rule_broken")
        self.assertIn("number_not_in_evidence:18%", body["problems"])
        self.assertEqual(self.outbox_count(), 0)

    def test_attachment_claim_refused(self):
        draft = dict(JUNIPER_CLEAN, body=JUNIPER_CLEAN["body"].replace("We'll send", "Attached is"))
        status, body = self.request("POST", "/api/decisions/BX01/approve", draft)
        self.assertEqual(status, 409, body)
        self.assertIn("claims_attachment_that_does_not_exist", body["problems"])
        self.assertEqual(self.outbox_count(), 0)

    def test_backend_mode_keeps_alex_and_approves_alex_locally(self):
        self.mock.set_alex("opted_in")
        httpd = server.build_server(0, self.mock.url, self.mock.url, state_path=Path(self.tmp) / "c.json")
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            def call(method, path, body=None):
                conn = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1], timeout=10)
                conn.request(method, path, body=json.dumps(body).encode() if body is not None else None,
                             headers={"Content-Type": "application/json"})
                resp = conn.getresponse()
                out = resp.status, json.loads(resp.read())
                conn.close()
                return out
            _, payload = call("GET", "/api/decisions")
            ids = {d["relationship_id"]: d for d in payload["decisions"]}
            self.assertEqual(ids["BX01"]["name"], "Juniper Co-op")
            self.assertEqual(ids["P-ALEX"]["source"], "dashboard")
            status, body = call("POST", "/api/decisions/P-ALEX/approve", {})
            self.assertEqual(status, 201, body)
            self.assertNotIn(("POST", "/decisions/P-ALEX/approve"), self.mock.calls)
            self.mock.paused = True  # the agent's pause also covers Alex
            status, body = call("POST", "/api/decisions/P-ALEX/approve", {})
            self.assertEqual((status, body.get("reason")), (409, "paused"), body)
        finally:
            httpd.shutdown()
            httpd.server_close()

    def test_reset_also_resets_the_agent_backend(self):
        httpd = server.build_server(0, self.mock.url, self.mock.url, state_path=Path(self.tmp) / "b.json")
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", httpd.server_address[1], timeout=10)
            conn.request("POST", "/api/reset", body=b"{}", headers={"Content-Type": "application/json"})
            payload = json.loads(conn.getresponse().read())
            conn.close()
        finally:
            httpd.shutdown()
            httpd.server_close()
        self.assertTrue(payload["backend_reset"])
        self.assertIn(("POST", "/reset"), self.mock.calls)

    # -- agent sync ----------------------------------------------------------
    def test_agent_agrees_with_every_business_on_event_day(self):
        status, payload = self.request("GET", "/api/decisions")
        self.assertTrue(payload["agent_checked"])
        for d in payload["decisions"]:
            if d.get("business"):
                self.assertTrue(d["agent_check"]["agrees"], (d["relationship_id"], d["agent_check"]))

    def test_new_opt_out_note_makes_agent_suppress_juniper(self):
        self.mock.notes.append({"note_id": "PN99", "at": "2026-12-14T09:50:00-06:00", "business_id": "BX01",
                                "business_name": "Juniper Co-op", "kind": "opt_out", "direction": "in",
                                "channel": "email", "from_role": "Community programs manager",
                                "text": "Please stop contacting us.", "source_id": None})
        d = self.decisions()["BX01"]
        self.assertEqual(d["routing"], "suppressed")
        self.assertFalse(d["draft_eligible"])
        self.assertNotIn("draft", d)  # suppressed = no message generated
        self.assertNotIn("outreach", d)
        status, body = self.request("POST", "/api/decisions/BX01/approve", JUNIPER_CLEAN)
        self.assertEqual(status, 409, body)
        self.assertEqual(self.outbox_count(), 0)

    def test_notes_unavailable_fails_closed(self):
        self.mock.notes = None
        status, payload = self.request("GET", "/api/decisions")
        self.assertFalse(payload["agent_checked"])
        self.assertFalse({d["relationship_id"]: d for d in payload["decisions"]}["BX01"]["draft_eligible"])
        status, body = self.request("POST", "/api/decisions/BX01/approve", JUNIPER_CLEAN)
        self.assertEqual(status, 503, body)
        self.assertEqual(body["error"], "recheck_unavailable")
        self.assertEqual(self.outbox_count(), 0)

    def test_decisions_without_clock_are_not_approvable(self):
        self.mock.clock_down = True
        status, payload = self.request("GET", "/api/decisions")
        self.assertFalse(payload["mock_api_reachable"])
        for d in payload["decisions"]:
            if d.get("business"):
                self.assertFalse(d["draft_eligible"], d["relationship_id"])

    def test_approve_juniper_is_idempotent(self):
        status, body = self.request("POST", "/api/decisions/BX01/approve", JUNIPER_CLEAN)
        self.assertEqual(status, 201, body)
        self.assertEqual(body["outbox"]["id"], "OB-0001")
        self.assertEqual(body["outbox"]["status"], "recorded_not_sent")
        self.assertEqual(self.outbox_count(), 1)

        status, body = self.request("POST", "/api/decisions/BX01/approve", JUNIPER_CLEAN)
        self.assertEqual(status, 200, body)
        self.assertTrue(body["idempotent"])
        self.assertEqual(self.outbox_count(), 1)

        d = self.decisions()["BX01"]
        self.assertEqual(d["approval_status"], "approved")
        self.assertEqual(d["outbox"]["id"], "OB-0001")
        self.assertEqual(d["audit_history"][-1]["event"], "approved")

    def test_approve_refused_for_suppressed_and_judgment(self):
        for rid, label in (("BX03", "Cedar"), ("BX02", "Blue Lantern"), ("B0076", "Nopal")):
            with self.subTest(label):
                status, body = self.request("POST", f"/api/decisions/{rid}/approve",
                                            {"subject": "Hi", "body": "Trying anyway"})
                self.assertEqual(status, 409, body)
                self.assertTrue(body["refused"])
                self.assertEqual(body["reason"], "not_draft_eligible")
        self.assertEqual(self.outbox_count(), 0)
        self.assertNotIn(("POST", "/outbox"), self.mock.calls)

    def test_approve_unknown_is_404(self):
        status, _ = self.request("POST", "/api/decisions/NOPE/approve", {})
        self.assertEqual(status, 404)
        self.assertEqual(self.outbox_count(), 0)

    def test_approve_alex_refused_when_program_updates_paused(self):
        self.mock.set_alex("paused")
        status, body = self.request("POST", "/api/decisions/P-ALEX/approve", {})
        self.assertEqual(status, 409, body)
        self.assertEqual(body["reason"], "preference_changed")
        self.assertIn("paused", body["message"])
        self.assertEqual(self.outbox_count(), 0)
        d = self.decisions()["P-ALEX"]
        self.assertNotEqual(d["approval_status"], "approved")
        self.assertEqual(d["audit_history"][-1]["event"], "suppressed")

    def test_approve_alex_refused_when_do_not_contact(self):
        self.mock.set_alex("opted_in")
        self.mock.prefs["alex.reyes@example.net"]["do_not_contact"] = True
        status, body = self.request("POST", "/api/decisions/P-ALEX/approve", {})
        self.assertEqual(status, 409, body)
        self.assertEqual(self.outbox_count(), 0)

    def test_approve_alex_allowed_when_opted_in(self):
        self.mock.set_alex("opted_in")
        status, body = self.request("POST", "/api/decisions/P-ALEX/approve", {})
        self.assertEqual(status, 201, body)
        self.assertEqual(self.outbox_count(), 1)
        posted = self.mock.outbox_posts[0]
        self.assertEqual(posted["to"], "alex.reyes@example.net")
        self.assertEqual(posted["purpose"], "program_updates")
        # The preference check ran before the outbox write.
        paths = [p for _, p in self.mock.calls]
        pref_i = next(i for i, p in enumerate(paths) if p.startswith("/contact-preferences"))
        self.assertLess(pref_i, paths.index("/outbox"))

    def test_edited_body_is_posted_and_audited(self):
        edited = "Hi, here is the overview before your committee meets.\n\nQWELL Community Foundation\n\nReply STOP to opt out."
        status, body = self.request("POST", "/api/decisions/BX01/approve",
                                    {"subject": "Overview for Friday", "body": edited})
        self.assertEqual(status, 201, body)
        self.assertEqual(self.outbox_count(), 1)
        self.assertEqual(self.mock.outbox_posts[0]["body"], edited)
        self.assertEqual(self.mock.outbox_posts[0]["subject"], "Overview for Friday")
        d = self.decisions()["BX01"]
        self.assertIn("edited before approval", d["audit_history"][-1]["detail"])
        self.assertEqual(d["draft"]["body"], edited)

    def test_unedited_approval_not_marked_edited(self):
        self.mock.set_alex("opted_in")
        status, _ = self.request("POST", "/api/decisions/P-ALEX/approve", {})
        self.assertEqual(status, 201)
        self.assertNotIn("edited", self.decisions()["P-ALEX"]["audit_history"][-1]["detail"])

    # -- hold ----------------------------------------------------------------
    def test_hold(self):
        status, body = self.request("POST", "/api/decisions/BX01/hold", {"note": "Check the attachment"})
        self.assertEqual(status, 200, body)
        d = self.decisions()["BX01"]
        self.assertEqual(d["approval_status"], "held")
        self.assertEqual(d["audit_history"][-1]["event"], "held")
        self.assertEqual(self.outbox_count(), 0)

    def test_hold_after_approve_is_refused(self):
        self.assertEqual(self.request("POST", "/api/decisions/BX01/approve", JUNIPER_CLEAN)[0], 201)
        status, _ = self.request("POST", "/api/decisions/BX01/hold", {})
        self.assertEqual(status, 409)
        self.assertEqual(self.decisions()["BX01"]["approval_status"], "approved")

    # -- reset ---------------------------------------------------------------
    def test_reset_clears_state(self):
        self.assertEqual(self.request("POST", "/api/decisions/BX01/approve", JUNIPER_CLEAN)[0], 201)
        status, body = self.request("POST", "/api/reset", {})
        self.assertEqual(status, 200)
        self.assertTrue(body["outbox_reset"])
        self.assertEqual(self.decisions()["BX01"]["approval_status"], "draft")
        self.assertEqual(self.outbox_count(), 0)

    # -- mock proxy ----------------------------------------------------------
    def test_mock_outbox_write_refused(self):
        status, body = self.request("POST", "/api/mock/outbox",
                                    {"to": "x@example.net", "purpose": "program_updates", "body": "hi"})
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "use_approve_route")
        status, _ = self.request("POST", "/api/mock/outbox?force=1", {"body": "hi"})
        self.assertEqual(status, 403)
        self.assertEqual(self.outbox_count(), 0)

    def test_mock_outbox_write_refused_with_odd_paths(self):
        for path in ("/api/mock//outbox", "/api/mock/./outbox", "/api/mock/OUTBOX", "/api/mock/story/../outbox"):
            with self.subTest(path):
                status, _ = self.request("POST", path, {"body": "hi"})
                self.assertIn(status, (400, 403))
        self.assertEqual(self.outbox_count(), 0)

    def test_approve_before_visible_is_404(self):
        self.mock.now = "2026-12-10T11:00:00-06:00"  # Juniper's reply hasn't arrived
        status, _ = self.request("POST", "/api/decisions/BX01/approve", JUNIPER_CLEAN)
        self.assertEqual(status, 404)
        self.assertEqual(self.outbox_count(), 0)

    def test_approve_fails_closed_without_preferences(self):
        # No preference record for Alex's address in the fake: refuse rather than write.
        status, body = self.request("POST", "/api/decisions/P-ALEX/approve", {})
        self.assertEqual(status, 409, body)
        self.assertEqual(body["reason"], "preferences_unavailable")
        self.assertEqual(self.outbox_count(), 0)

    def test_mock_read_passthrough(self):
        status, body = self.request("GET", "/api/mock/clock")
        self.assertEqual(status, 200)
        self.assertEqual(body["now"], EVENT_DAY)

    # -- chat ----------------------------------------------------------------
    def test_chat_cedar(self):
        status, body = self.request("POST", "/api/chat", {"question": "Why was Cedar suppressed?"})
        self.assertEqual(status, 200)
        self.assertIn("Cedar", body["answer"])
        self.assertEqual(body["relationship_id"], "BX03")
        self.assertIn("PN07", [e["source_id"] for e in body["evidence"]])

    def test_chat_who_needs_me(self):
        status, body = self.request("POST", "/api/chat", {"question": "Who needs me today?"})
        self.assertEqual(status, 200)
        self.assertIn("Juniper Co-op", body["answer"])
        self.assertIn("Blue Lantern", body["answer"])
        self.assertEqual(body["evidence"], [])

    def test_chat_does_not_leak_future(self):
        self.mock.now = "2026-12-10T11:00:00-06:00"
        status, body = self.request("POST", "/api/chat", {"question": "What did Juniper ask for?"})
        self.assertEqual(status, 200)
        self.assertNotIn("relationship_id", body)
        self.assertNotIn("PN14", json.dumps(body))

    # -- static --------------------------------------------------------------
    def raw_get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.putrequest("GET", path, skip_host=False, skip_accept_encoding=True)
        conn.endheaders()
        resp = conn.getresponse()
        raw = resp.read()
        conn.close()
        return resp.status, raw

    def test_static_index(self):
        status, raw = self.raw_get("/")
        self.assertEqual(status, 200)
        # Serves the React build when present, otherwise a page explaining how to run it.
        self.assertTrue(b'id="root"' in raw or b"npm run dev" in raw)

    def test_path_traversal(self):
        for path in ("/../server.py", "/../../CLAUDE.md", "/..%2fserver.py", "/%2e%2e/server.py",
                     "/..\\server.py", "/css/../../server.py", "//../server.py",
                     "/../data/decisions.fixture.json", "/../.env"):
            with self.subTest(path):
                status, raw = self.raw_get(path)
                self.assertNotIn(b"def build_server", raw)
                self.assertNotIn(b"Guardrails", raw)
                self.assertNotIn(b"relationship_id", raw)
                self.assertIn(status, (200, 400, 404))


class AgentOperationsProxyTest(unittest.TestCase):
    """/api/process, /api/export, /api/pause, /api/resume forwarded to the real agent service (on fake data)."""

    def setUp(self):
        backend_dir = APP_DIR.parent / "backend"
        for p in (str(backend_dir), str(backend_dir / "tests")):
            if p not in sys.path:
                sys.path.insert(0, p)
        from fakes import FakeData
        from qwell_agent.drafting import TemplateDrafter
        from qwell_agent.service import Service, make_handler

        self.mock = FakeMock()
        self.mock.start()
        self.agent = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(Service(FakeData(EVENT_DAY), TemplateDrafter())))
        threading.Thread(target=self.agent.serve_forever, daemon=True).start()
        self.tmp = tempfile.mkdtemp(prefix="qwell-test-")
        agent_url = f"http://127.0.0.1:{self.agent.server_address[1]}"
        self.servers = [server.build_server(0, self.mock.url, agent_url, state_path=Path(self.tmp) / "a.json"),
                        server.build_server(0, self.mock.url, None, state_path=Path(self.tmp) / "n.json")]
        for s in self.servers:
            threading.Thread(target=s.serve_forever, daemon=True).start()

    def tearDown(self):
        for s in self.servers + [self.agent]:
            s.shutdown()
            s.server_close()
        self.mock.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def call(self, method, path, with_backend=True):
        conn = http.client.HTTPConnection("127.0.0.1", self.servers[0 if with_backend else 1].server_address[1], timeout=10)
        conn.request(method, path, body=b"{}" if method == "POST" else None, headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        out = resp.status, resp.getheader("Content-Type"), resp.read()
        conn.close()
        return out

    def test_process_twice_creates_nothing_the_second_time(self):
        status, _, raw = self.call("POST", "/api/process")
        self.assertEqual((status, json.loads(raw)["created"]["drafts"]), (200, 1))
        status, _, raw = self.call("POST", "/api/process")
        self.assertEqual(json.loads(raw)["created"], {"drafts": 0, "approvals": 0, "tasks": 0, "opt_outs": 0})

    def test_export_json_and_csv(self):
        status, ctype, raw = self.call("GET", "/api/export")
        self.assertEqual(status, 200)
        rows = {r["relationship_id"]: r for r in json.loads(raw)["rows"]}
        self.assertEqual(rows["BX01"]["due_date"], "2026-12-18")
        status, ctype, raw = self.call("GET", "/api/export?format=csv")
        self.assertTrue(ctype.startswith("text/csv"))
        self.assertTrue(raw.decode("utf-8").startswith("relationship_id,"))
        self.assertIn("BX03,Cedar Studio", raw.decode("utf-8"))

    def test_pause_and_resume(self):
        self.assertTrue(json.loads(self.call("POST", "/api/pause")[2])["paused"])
        status, _, raw = self.call("POST", "/api/process")
        self.assertEqual((status, json.loads(raw)["reason"]), (409, "paused"))
        self.assertFalse(json.loads(self.call("POST", "/api/resume")[2])["paused"])
        self.assertEqual(self.call("POST", "/api/process")[0], 200)

    def test_without_backend_says_so(self):
        for method, path in (("POST", "/api/process"), ("POST", "/api/pause"), ("GET", "/api/export")):
            status, _, raw = self.call(method, path, with_backend=False)
            self.assertEqual((status, json.loads(raw)["error"]), (503, "no_backend"))


if __name__ == "__main__":
    unittest.main()
