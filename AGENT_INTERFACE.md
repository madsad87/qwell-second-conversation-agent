# Agent ↔ data layer interface (draft for Anil)

Owner of this doc: Madison (agent lead). Owner of the data layer: Anil. Change by agreement in Slack #qwell-claude.

**Split.** Anil's layer ingests the mock API and owns storage. The agent layer (routing, guardrails, drafting, briefing, chat) never calls the mock API or SQLite directly. It calls the functions below, so we can build in parallel and swap in fakes for tests.

Everything is synthetic. Nothing here sends anything. A person approves every message.

## 1. What the agent reads (all "as of the scenario clock")

| Need | Source | Notes for ingest |
|---|---|---|
| Scenario clock | `GET /clock` | Re-read on every run. Never use wall-clock time. |
| Prospect notes | `GET /fundraising/prospect-notes` | **Not clock-filtered by the API.** Store all, but expose only `at <= clock`. Keep every field (`note_id, at, business_id, business_name, kind, direction, channel, from_role, text, source_id`). Never rewrite `text`; we quote it verbatim as evidence. |
| Business records | `data/fundraising/track2/prospects_extra.csv` (BX01–BX03) and `data/shared/businesses.csv` | Files, not API. Need `business_id, name, public_email, city, partner_status`. |
| Do-not-contact list | `data/fundraising/do_not_contact.csv` | File, not API. Business rows keyed by `entity_id` (e.g. B0076 Nopal & Bloom). Cedar Studio is **not** on it. |
| Contact preferences | `GET /contact-preferences?entity_id=` or `?email=` | Per purpose: `fundraising_appeals, program_updates, volunteer_asks, event_invites`; status `opted_in / paused / opted_out / no_record`. |
| Public sources | `GET /fundraising/public-sources[/{id}]` | Evidence for new-partner research: `signal, confidence, published, decision_maker_role, contact_route` plus page text. |
| Sponsor tiers | `data/shared/sponsors.csv` | File. Needed to tell that $500 is below every tier (Blue Lantern). |
| Alex story | `/story/alex`, `/story/alex/profile`, `/test-inbox` | As of clock. |
| Gifts | `/fundraising/platform-exports/{actblue,betterunite}` | As of clock. **Canonical gift table, see §3.** |
| Replies, updates, capacity | `/fundraising/replies`, `/fundraising/program-updates`, `/fundraising/capacity/{donor_id}` | As of clock. Program updates carry `status` (only `approved_for_donors` may be used in donor drafts) and `numbers_cited`. |
| Campaigns | `/fundraising/campaigns` | For "scheduled for later" and the year-end appeal. |

**Never ingest `answer-keys/`.** Only the scorers read those.

## 2. Functions the agent calls

Names follow MCP_ROADMAP.md where they overlap. All return plain dicts/lists (JSON-serialisable). Sketches are Python; adapt to your language if it differs, but keep names and shapes.

```
# time
get_clock() -> {"now": ISO}
advance_clock(days=None, hours=None, to=None) -> {...}      # thin proxy to POST /clock/advance
reset_demo() -> None                                         # clock reset + clears agent state (see §4)

# reads
list_notes(as_of: ISO, business_id: str|None = None) -> [note]          # already clock-filtered
get_business(business_id) -> {business_id, name, public_email, city, partner_status, on_dnc_list: bool}
get_contact_permissions(entity_id=None, email=None) -> {purpose: {status, since, source}}
get_local_opt_out(relationship_id) -> {source_id, quote, noted_at, by} | None   # our own opt-outs (the mock outbox won't enforce them)
get_draft(draft_id) -> {draft_id, relationship_id, trigger_source_id, to, subject, body, generated_by, status} | None
get_draft_for(relationship_id, trigger_source_id) -> draft | None               # used to keep reprocessing idempotent
get_public_sources(business_id) -> [source]
get_sponsor_tiers() -> [{tier, annual_amount_usd}]
list_gifts(donor_id, as_of) -> [canonical_gift]                          # deduped, see §3
get_capacity_evidence(donor_id, as_of) -> {evidence_types: [...], evidence: [...]}
list_replies(donor_id=None, as_of=None) -> [reply]
list_program_updates(status=None, as_of=None) -> [update]

# writes (all idempotent, see §4)
save_decision(decision_object) -> None            # CONTRACT.md shape, upsert by relationship_id
record_opt_out(relationship_id, source_id, quote, noted_at, recorded_by) -> bool   # False if already recorded
save_draft(relationship_id, trigger_source_id, to, subject, body, generated_by) -> draft_id   # returns existing id on repeat
update_draft(draft_id, subject=None, body=None) -> None        # director edits; never overwritten by reprocessing
record_approval(draft_id, approved_by) -> approval_id          # once per draft
post_outbox(draft_id) -> {status, outbox_id, warnings}         # POST /outbox; maps 409 to {status: "suppressed", reason}
save_task(relationship_id, source_id, action, owner, due_date) -> None
append_audit(relationship_id, event, by, detail=None, dedupe_key=None) -> None

# donor path (Alex) — implemented in backend/qwell_agent/data_layer.py
get_person(person_id) -> {person_id, name, pronouns, email, ids}       # P-ALEX / D-ALEX / V-ALEX / SU-ALEX
list_story_events(as_of) -> [timeline event]                            # /story/alex as of clock
list_campaigns() -> [campaign]
on_do_not_contact(entity_id=None, email=None) -> bool
list_duplicates(as_of) -> [{platform, platform_id, file_line, duplicate_of_*, rule}]   # score_dedupe.py format
reconciled_preferences(as_of) -> [{entity_id, purpose, from, to, source_id, quote, at}]  # changes we recorded ourselves

# service housekeeping (PR 11)
count_records() -> {drafts, approvals, tasks, opt_outs, audit, decisions}   # POST /process created-vs-existing
get_paused() -> bool ; set_paused(value) -> None                           # persisted; reset_state clears it

# measured metrics (SQL over stored state, never hard-coded)
get_operational_metrics() -> {records_processed, relationships_researched, duplicates_prevented,
                              preferences_reconciled, outreach_suppressed, drafts_prepared, decisions_needing_human}
get_relationship(relationship_id) -> decision_object
list_relationships(routing=None) -> [decision_object]
get_audit_history(relationship_id) -> [{at, event, by}]
```

## 3. De-duplication (done in the data layer)

**Status:** implemented in `backend/qwell_agent/data_layer.py` (`DataLayer`, now the default in `backend/service.py`; `--stopgap` falls back to `StopgapData`). It loads the rules from `tools/export_duplicates.py` by path, so the agent's `list_gifts` and the scored duplicates CSV always agree. Pack files are read directly (the same files the mock API serves) so every row keeps its `file_line`; dated feeds are filtered by the mock API's clock with the mock's own rule. Contact preferences per purpose come from `contact_preferences_history.csv` as of the clock, plus `do_not_contact.csv`, plus opt-outs and appeal pauses donors wrote in replies that the lists don't have yet (we record those ourselves and count them as `preferences_reconciled`).

The data layer dedupes at ingest into one canonical gift table and the agent only reads it. Rules:

- Same `receipt_id` twice in one export is one gift (Alex's `DEMO-AX-1201`).
- Same donor email + date + amount on both platforms is one gift (`D0060`, 2026-10-09, $20: ActBlue `AB64482470` and BetterUnite `BU-6992618`).
- Keep every source row id on the canonical gift (`platform, platform_id, file_line`) so we can export duplicates for `python tools/score_dedupe.py`.
- Count each prevented duplicate; the agent shows `duplicates_prevented` from this.
- Gifts after the clock are invisible. Alex's `DEMO-AX-0103` is dated 2027-01-03, so it belongs to 2027, not Alex's 2026 total.

## 4. Idempotency and reset (non-negotiable)

Reprocessing the same data must create no duplicate drafts, approvals, tasks, gifts or audit events. Suggested unique keys:

| Record | Unique key |
|---|---|
| decision | `relationship_id` (upsert) |
| opt-out | `relationship_id` (one row) |
| draft | `(relationship_id, trigger_source_id)` |
| approval | `draft_id` |
| task | `(relationship_id, source_id)` |
| audit event | caller-supplied `dedupe_key` |
| canonical gift | donor + date + amount (plus source ids list) |

Reprocessing never overwrites a draft a person has edited or an approval already recorded.

`reset_demo()` must give a clean rerun for the demo: clock to start, mock outbox reset (`POST /outbox/reset`), local state cleared. The Cedar opt-out lives only in our local store (the mock outbox will not enforce it), so clearing it is deliberate.

## 5. What the data layer must NOT do

- No policy decisions (routing, suppression, "is this allowed"). It stores and returns; the agent's guardrails decide.
- Don't hide suppressed relationships. Return them with `routing: suppressed` so the dashboard and chat can explain why.
- Don't generate or modify message text.
- Don't call Claude. Keep API keys out of the data layer (`.env.local`, server-only, never `NEXT_PUBLIC_`).
- Don't link anonymous survey responses to relationship records.

## 6. Agent outputs the dashboard will read

Every relationship comes back as the CONTRACT.md decision object (`routing`, `decision_reason`, `evidence[]`, `contact_permissions`, `next_action`, `owner`, `due_date`, `draft_eligible`, `approval_status`, `audit_history`). The front end must not invent parallel state.

## 7. Open questions for Anil

1. Language and storage? (I assumed Python + SQLite; the machine's default `python3` is 3.9.)
2. Is it an in-process module the agent imports, or an HTTP service on a port?
3. Who owns dedupe (§3)? I suggest Anil, at ingest.
4. Can you give me the first working `list_notes(as_of)` plus `get_business()` quickly? Routing for Juniper, Blue Lantern and Cedar can be built and tested on just those.
