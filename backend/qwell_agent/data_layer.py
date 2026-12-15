"""Data layer (AGENT_INTERFACE.md §2 to §5). Replaces StopgapData in backend/service.py; StopgapData stays as a fallback.

What it ingests, always "as of" the scenario clock (GET /clock on the mock API):
  - prospect notes, platform exports, donor replies, program updates, capacity evidence, the campaign calendar,
    contact preferences (+ change history), do-not-contact, Alex's story timeline and profile.
    These are read from the starter pack's files, the same files the mock API serves, so every gift row keeps its
    `file_line` (needed for the duplicates export) and tests run without a server. Dated feeds are clock-filtered
    exactly as the mock API filters them (a date-only value counts for the whole day).
  - The clock and the outbox stay on the mock API (POST /outbox records, never sends).

It stores and returns; it makes no policy decisions (§5). The agent's guardrails decide what may be sent.
Counts (duplicates prevented, preferences reconciled, ...) are measured from this state, never hard-coded.
Standard library only.
"""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
from pathlib import Path
from typing import Optional

from .guardrails import PURPOSES
from .stopgap_data import PACK, ROOT, STATE_PATH, StopgapData

TRACK2 = Path("data") / "fundraising" / "track2"


def _load_dedupe_rules():
    """tools/export_duplicates.py is the one place the de-duplication rules live (it is what score_dedupe.py scored).
    Load it by path so the agent and the CSV export can never disagree."""
    spec = importlib.util.spec_from_file_location("qwell_export_duplicates", ROOT / "tools" / "export_duplicates.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DEDUPE = _load_dedupe_rules()


def parse_time(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(str(s).strip())


def at_or_before(stamp, now: dt.datetime) -> bool:
    """Same rule as the mock API: a date-only value counts for that whole day in the clock's own offset."""
    s = str(stamp or "").strip()
    if not s:
        return False
    if len(s) == 10:
        return s <= now.date().isoformat()
    return parse_time(s) <= now


def _cents_to_usd(cents: Optional[int]):
    return None if cents is None else cents / 100


class DataLayer(StopgapData):
    """Reads (pack files + mock clock) and idempotent writes (inherited JSON state store + mock outbox)."""

    def __init__(self, state_path: Path = STATE_PATH, pack: Path = PACK, clock: Optional[str] = None):
        super().__init__(state_path)
        self.pack = Path(pack)
        self.fixed_clock = clock  # tests pin the clock; the service reads it from the mock API
        self._cache = {}

    # ------------------------------------------------------------------ file helpers
    def _cached(self, key, load):
        if key not in self._cache:
            self._cache[key] = load()
        return self._cache[key]

    def _csv(self, rel):
        def load():
            with open(self.pack / rel, encoding="utf-8-sig", newline="") as f:
                return list(csv.DictReader(f))
        return self._cached(("csv", str(rel)), load)

    def _jsonl(self, rel):
        def load():
            with open(self.pack / rel, encoding="utf-8-sig") as f:
                return [json.loads(line) for line in f if line.strip()]
        return self._cached(("jsonl", str(rel)), load)

    def _now(self, as_of=None) -> dt.datetime:
        return parse_time(as_of or self.get_clock()["now"])

    # ------------------------------------------------------------------ time
    def get_clock(self):
        if self.fixed_clock:
            return {"now": self.fixed_clock}
        return super().get_clock()

    # ------------------------------------------------------------------ businesses
    def _load_businesses(self):
        def load():
            dnc = {r["entity_id"] for r in self._dnc() if r["entity_type"] == "business"}
            biz = {}
            for rel in (Path("data") / "shared" / "businesses.csv", TRACK2 / "prospects_extra.csv"):
                for r in self._csv(rel):
                    biz[r["business_id"]] = {"business_id": r["business_id"], "name": r["name"],
                                             "public_email": r.get("public_email"), "city": r.get("city"),
                                             "partner_status": r.get("partner_status"), "on_dnc_list": r["business_id"] in dnc}
            return biz
        return self._cached("businesses", load)

    # ------------------------------------------------------------------ notes (business path)
    def list_notes(self, as_of, business_id=None):
        """Already clock-filtered (the endpoint is not); the agent filters again anyway."""
        now = self._now(as_of)
        return [n for n in self._jsonl(TRACK2 / "prospect_notes.jsonl")
                if business_id in (None, n["business_id"]) and at_or_before(n["at"], now)]

    # ------------------------------------------------------------------ people
    def _alex_profile(self):
        def load():
            with open(self.pack / "data" / "story" / "alex_profile.json", encoding="utf-8-sig") as f:
                return json.load(f)
        return self._cached("alex_profile", load)

    def get_person(self, person_id):
        """The story person (Alex) by any of their ids. Returns name, pronouns, email and ids."""
        p = self._alex_profile()["person"]
        if person_id in set(p["ids"].values()):
            return {"person_id": p["ids"]["person"], "name": p["name"], "pronouns": p.get("pronouns"),
                    "email": p["email"], "ids": dict(p["ids"])}
        return None

    def _entity_id(self, entity_id):
        """D-ALEX, V-ALEX and SU-ALEX are the same person as P-ALEX (the mock API aliases them the same way)."""
        p = self._alex_profile()["person"]
        return p["ids"]["person"] if entity_id in set(p["ids"].values()) else entity_id

    def _donor_id_for(self, entity_id):
        p = self._alex_profile()["person"]
        return p["ids"]["donor"] if entity_id in set(p["ids"].values()) else entity_id

    def _email_to_donor(self):
        def load():
            m = {r["email"].strip().lower(): r["donor_id"] for r in self._csv(Path("data") / "fundraising" / "donors.csv")}
            p = self._alex_profile()["person"]
            m[p["email"].lower()] = p["ids"]["donor"]
            return m
        return self._cached("email_to_donor", load)

    def list_story_events(self, as_of=None):
        """Alex's timeline as of the clock (GET /story/alex)."""
        now = self._now(as_of)
        return [e for e in self._jsonl(Path("data") / "story" / "alex_timeline.jsonl") if at_or_before(e["at"], now)]

    # ------------------------------------------------------------------ gifts (§3)
    def _all_gift_rows(self):
        return self._cached("gift_rows", lambda: DEDUPE.load_pack(self.pack)[0])

    def _gift_rows_as_of(self, now):
        ts_col = {p: spec[2] for p, spec in DEDUPE.PLATFORMS.items()}
        return [r for r in self._all_gift_rows() if at_or_before(r["raw"].get(ts_col[r["platform"]]), now)]

    def list_duplicates(self, as_of=None):
        """Every duplicate row as of the clock, in the score_dedupe.py format (platform, platform_id, file_line, ...)."""
        return DEDUPE.find_duplicates(self._gift_rows_as_of(self._now(as_of)))

    def _canonical_gifts(self, now):
        rows = self._gift_rows_as_of(now)
        dups = DEDUPE.find_duplicates(rows)
        dup_of = {(d["platform"], d["platform_id"], d["file_line"]): d for d in dups}
        ts_col = {p: spec[2] for p, spec in DEDUPE.PLATFORMS.items()}
        donors = self._email_to_donor()
        gifts = {}
        for r in rows:
            key = (r["platform"], r["platform_id"], r["file_line"])
            if key in dup_of:
                continue
            raw = r["raw"]
            receipt = raw.get("receipt_status") or ("sent" if (raw.get("receipt_emailed") or "").lower() == "yes" else "not_emailed")
            gifts[key] = {
                "gift_id": f"{r['platform']}:{r['platform_id']}",
                "donor_id": donors.get(r["email"]),
                "email": r["email"],
                "date": r["date"],
                "at": raw.get(ts_col[r["platform"]]),
                "amount_cents": r["cents"],
                "amount_usd": _cents_to_usd(r["cents"]),
                "recurring": raw.get("recurring"),
                "platform": r["platform"],
                "platform_id": r["platform_id"],
                "reference_code": raw.get("reference_code") or raw.get("campaign_page"),
                "receipt_status": receipt,
                "sources": [{"platform": r["platform"], "platform_id": r["platform_id"], "file_line": r["file_line"]}],
                "duplicates": [],
            }
        for d in dups:
            canon = gifts.get((d["duplicate_of_platform"], d["duplicate_of_id"], d["duplicate_of_line"]))
            if canon is not None:
                src = {"platform": d["platform"], "platform_id": d["platform_id"], "file_line": d["file_line"]}
                canon["sources"].append(src)
                canon["duplicates"].append(dict(src, rule=d["rule"]))
        return list(gifts.values()), dups

    def list_gifts(self, donor_id, as_of=None):
        """Canonical, de-duplicated gifts for one donor, dated at or before `as_of` (default: the clock).
        Every source row is kept on the gift (`sources`), and the rows that were folded in are in `duplicates`."""
        donor_id = self._donor_id_for(donor_id)
        gifts, _ = self._canonical_gifts(self._now(as_of))
        return sorted((g for g in gifts if g["donor_id"] == donor_id), key=lambda g: (g["at"], g["gift_id"]))

    # ------------------------------------------------------------------ capacity, replies, updates, campaigns
    def get_capacity_evidence(self, donor_id, as_of=None):
        """Evidence only, never a score (same shape as GET /fundraising/capacity/{donor_id})."""
        now = self._now(as_of)
        donor_id = self._donor_id_for(donor_id)
        rows = [dict(r) for r in self._csv(TRACK2 / "capacity_evidence.csv")
                if r["donor_id"] == donor_id and at_or_before(r["date"], now)]
        return {"donor_id": donor_id, "evidence_types": sorted({r["evidence_type"] for r in rows}) or ["unknown"],
                "evidence": rows}

    def list_replies(self, donor_id=None, as_of=None):
        now = self._now(as_of)
        return [r for r in self._jsonl(TRACK2 / "donor_replies.jsonl")
                if donor_id in (None, r["donor_id"]) and at_or_before(r["at"], now)]

    def list_program_updates(self, status=None, as_of=None):
        now = self._now(as_of)
        return [u for u in self._jsonl(TRACK2 / "program_updates.jsonl")
                if status in (None, u["status"]) and at_or_before(u["date"], now)]

    def list_campaigns(self):
        return [dict(c) for c in self._csv(TRACK2 / "campaign_calendar.csv")]

    # ------------------------------------------------------------------ contact preferences (per purpose)
    def _dnc(self):
        return self._csv(Path("data") / "fundraising" / "do_not_contact.csv")

    def on_do_not_contact(self, entity_id=None, email=None):
        eid = self._donor_id_for(entity_id) if entity_id else None
        em = (email or "").strip().lower()
        return any((eid and r["entity_id"] == eid) or (em and r["email"].strip().lower() == em) for r in self._dnc())

    def _history_status(self, eid, now):
        """Latest change per purpose with effective_at <= clock, from contact_preferences_history.csv."""
        out = {}
        for r in self._csv(Path("data") / "shared" / "contact_preferences_history.csv"):
            if r["entity_id"] == eid and at_or_before(r["effective_at"], now):
                prev = out.get(r["purpose"])
                if prev is None or parse_time(r["effective_at"]) >= parse_time(prev["since"]):
                    out[r["purpose"]] = {"status": r["new_status"], "since": r["effective_at"], "source": r["source"]}
        return out

    def _snapshot_status(self, eid, now):
        """Fallback for purposes with no history row: the event-day snapshot, if it was already true at the clock."""
        out = {}
        for r in self._csv(Path("data") / "shared" / "contact_preferences.csv"):
            if r["entity_id"] == eid and r.get("updated_at") and at_or_before(r["updated_at"], now):
                out[r["purpose"]] = {"status": r["status"], "since": r["updated_at"], "source": r["source"]}
        return out

    def _reply_overlay(self, donor_id, base, now):
        """Opt-outs and pauses a donor wrote in a reply that the preference lists don't show yet. We record them
        ourselves (the track's rule: "record it yourself, because the lists won't have it yet"). Only ever narrows."""
        changes = []
        for r in sorted(self.list_replies(donor_id, now.isoformat()), key=lambda x: x["at"]):
            if r["kind"] == "unsubscribe":
                targets = {p: "opted_out" for p in PURPOSES}
            elif r["kind"] == "pause_appeals":
                targets = {"fundraising_appeals": "paused"}
            else:
                continue
            for purpose, status in targets.items():
                cur = base.get(purpose) or {"status": "no_record", "since": None, "source": None}
                if cur["status"] == "opted_out" or cur["status"] == status:
                    continue
                if cur["since"] and parse_time(cur["since"]) >= parse_time(r["at"]):
                    continue  # the list already has a later change for this purpose
                base[purpose] = {"status": status, "since": r["at"], "source": f"donor reply {r['reply_id']}", "reconciled": True}
                changes.append({"entity_id": donor_id, "purpose": purpose, "from": cur["status"], "to": status,
                                "source_id": r["reply_id"], "quote": r["body"], "at": r["at"]})
        return changes

    def get_contact_permissions(self, entity_id=None, email=None, as_of=None):
        """{purpose: {status, since, source}} as of the clock, for a donor, volunteer, person (Alex) or business."""
        now = self._now(as_of)
        if entity_id is None and email:
            em = email.strip().lower()
            entity_id = self._email_to_donor().get(em)
            if entity_id is None:
                entity_id = next((r["entity_id"] for r in self._csv(Path("data") / "shared" / "contact_preferences.csv")
                                  if r["email"].strip().lower() == em), None)
        if entity_id is None:
            return {p: {"status": "no_record", "since": None, "source": None} for p in PURPOSES}
        eid = self._entity_id(entity_id)
        base = {**self._snapshot_status(eid, now), **self._history_status(eid, now)}
        self._reply_overlay(self._donor_id_for(entity_id), base, now)
        local = self.get_local_opt_out(entity_id) or self.get_local_opt_out(eid)
        if local:
            for p in PURPOSES:
                base[p] = {"status": "opted_out", "since": local["noted_at"], "source": local["source_id"], "reconciled": True}
        return {p: base.get(p) or {"status": "no_record", "since": None, "source": None} for p in PURPOSES}

    def reconciled_preferences(self, as_of=None):
        """Every per-purpose change we had to record ourselves (reply-based) plus local opt-outs from notes."""
        now = self._now(as_of)
        out = []
        for donor_id in sorted({r["donor_id"] for r in self.list_replies(as_of=now.isoformat())
                                if r["kind"] in ("unsubscribe", "pause_appeals")}):
            eid = self._entity_id(donor_id)
            base = {**self._snapshot_status(eid, now), **self._history_status(eid, now)}
            out += self._reply_overlay(donor_id, base, now)
        for rid, o in self.s["opt_outs"].items():
            out.append({"entity_id": rid, "purpose": "all", "from": None, "to": "opted_out",
                        "source_id": o["source_id"], "quote": o["quote"], "at": o["noted_at"]})
        return out

    # ------------------------------------------------------------------ outbox (purpose-aware)
    def post_outbox(self, draft_id, purpose="direct_reply"):
        return super().post_outbox(draft_id, purpose=purpose)

    # ------------------------------------------------------------------ counts + pause flag (same as StopgapData, PR 11)
    def count_records(self):
        return {k: len(self.s.get(k, {})) for k in ("drafts", "approvals", "tasks", "opt_outs", "audit", "decisions")}

    def get_paused(self):
        return bool(self.s.get("paused"))

    def set_paused(self, value):
        with self.lock:
            self.s["paused"] = bool(value)
            self._save()

    # ------------------------------------------------------------------ measured metrics
    def list_relationships(self, routing=None):
        return [d for d in self.s["decisions"].values() if routing in (None, d.get("routing"))]

    def get_operational_metrics(self, as_of=None):
        now = self._now(as_of)
        iso = now.isoformat()
        decisions = list(self.s["decisions"].values())
        return {
            "as_of": iso,
            "records_processed": len(self._gift_rows_as_of(now)) + len(self.list_notes(iso)) + len(self.list_replies(as_of=iso))
                                 + len(self.list_story_events(iso)),
            "relationships_researched": len(decisions),
            "duplicates_prevented": len(self.list_duplicates(iso)),
            "preferences_reconciled": len(self.reconciled_preferences(iso)),
            "outreach_suppressed": sum(1 for d in decisions if d.get("routing") == "suppressed")
                                   + sum(len(d.get("blocked_purposes") or []) for d in decisions),
            "drafts_prepared": len(self.s["drafts"]),
            "decisions_needing_human": sum(1 for d in decisions if d.get("routing") == "needs_judgment"),
        }
