# Task list — by role
Claim a role in Slack #qwell-claude (see TEAM.md), paste your role's prompt from PROMPTS.md into Claude Code, then work your section. Check items off here as you go — this file is the team's shared memory for the night.

**Roles:** 
- 🧠 Agent lead / backend (Madison)  
- 🎨 Front-end builder 
- ✏️ Designer / UX + story (Vanessa) 
- 📚 Data / QWELL liaison  
- 🔧 Integrations / QA / demo

Fewer than five people? ✏️ merges into 🎨, 🔧 merges into 🧠.

**Who is on what right now:** Madison = agent layer (`backend/qwell_agent/`) · Anil = backend data layer (ingest from the mock API, dedupe, filtering; replaces `backend/qwell_agent/stopgap_data.py`) · Godwyn = React dashboard (`web/`, `app/`) + 📚 data checks · Vanessa = UI/UX, copy, demo story.

## Where we are (integration status)
- **Merged to main:** agent layer (PR #2), React dashboard + dashboard API (PR #1), data checks + agent-synced approval + reset wiring (PR #5), task progress (PR #3).
- **Open — PR #4, agent service layer:** the HTTP service `app/server.py` forwards to when `QWELL_BACKEND_URL` is set. Cross-checked against current `main`: clean merge, 22 backend + 39 app + 29 web tests pass, and a live run (approve Juniper → reset from the dashboard → agent state clears) works. **OK to merge.**
- **How to run the whole stack:** see `backend/README.md` (mock API :8787 → `python3 backend/service.py --port 8090` → `QWELL_BACKEND_URL=http://127.0.0.1:8090 python3 app/server.py` → `cd web && npm run dev:web`). Set `STARTER_PACK_DIR` if the pack is not at `../starter-pack`. Jump the scenario clock to Dec 14 **after 09:40** (PN14 arrives then) or Juniper is not ready yet.
- **Not wired yet:** any real Claude call (Alex's drafts are templates too) (every draft so far is the labeled template).

---

## ✅ Done before the event (prep)
- [x] 🧠 Track chosen (Track 2), starter pack read: track README + BRIEF + GUARDRAILS + JUDGING
- [x] 🧠 Personal Anthropic Console org set up (separate from work account)
- [x] 🔧 Public team repo created with brief, roles, tasks, demo script
- [x] 🔧 Slack workspace + #qwell-claude channel; invite link in README
- [x] ✏️ Frontend mockups: director queue, relationship scorecard, draft approval (`mockups/index.html`)
- [x] ✏️ Design guidelines from QWELL brand notes (DESIGN.md)
- [x] 📚 Minimum-demo cases identified with exact evidence quotes (Juniper / Blue Lantern / Cedar)
- [x] 📚 Alex story + planted cases mapped; sample `/story/alex/profile` response saved (`samples/`)
- [x] 🔧 Mock API smoke-tested locally; `check_data.py` passes (re-verify on team laptops tonight)
- [x] ✏️ Vanessa invited and joining as designer / UX + story
- [x] ✏️ SUBMISSION.md skeleton in repo (fill as we go)

## Recruit (5:00–6:05) — teams form 5:40, max five
- [ ] 🧠 Pitch + repo/Slack link working from check-in; claim roles during welcome/briefs
- [x] 🧠 Recruiting targets: 🎨 front-end builder first, then 📚 data liaison / 🔧 integrations (🧠 + ✏️ filled) — front-end builder and data liaison filled by Godwyn; integrations covered by Anil and Madison (team list in `SUBMISSION.md` §1)

## Setup (6:05–6:20) — build starts, first 15 minutes
- [x] 🔧 MIT LICENSE copied from starter pack to repo root
- [x] 🔧 `python tools/check_data.py` passes; mock API running on 127.0.0.1:8787 (each laptop) — verified on Godwyn's laptop 2026-12-15: "All checks passed.", mock API answering `/clock`
- [x] 🎨 App scaffold runs locally; brand colors/type per DESIGN.md
- [ ] 🧠 Credits claimed via QR to personal Console Org ID (not Claude.ai user ID); balance visible in Billing → Credits
- [ ] 🧠 `/status` verified personal org before first prompt; Sonnet default / Opus guardrails+audit / Haiku app runtime
- [x] 🧠 API key in `.env.local` (server-only, never committed, never exported in shell profile) — key is in `.env.local` or `.env` (both gitignored; `backend/service.py` loads both). `ClaudeDrafter` and Claude chat run live on Python 3.11 with `anthropic` (startup prints `Drafts: claude. Chat: Claude (claude-sonnet-5-5).`); measured cost in `app/data/cost_report.json`. Without a key, drafts fall back to the labeled template
- [x] 📚 5 guardrail rules posted + pinned in #qwell-claude (welcome message); team reads track brief
- [x] ✏️ SUBMISSION.md skeleton in repo — fill sections as features land

## Minimum demo (6:20–6:55)
- [x] 📚 Juniper / Blue Lantern / Cedar notes pulled; exact evidence quotes ready (in mockups)
- [x] 📚 Public-source pages checked (PS008/PS009/PS010); full EDGE_CASES.md table verified against data — `DATA_CHECKS.md`
- [x] 🧠 Routing rules in code: Ready for review / Needs your judgment / Scheduled for later / Suppressed (terms→human, opt-out→suppress, sponsor-tier check, absence/check-back→scheduled) — `backend/qwell_agent/routing.py` (PR #2)
- [x] 🧠 Draft generation: Juniper reply in QWELL voice from evidence; no draft generated for Blue Lantern or Cedar — `backend/qwell_agent/drafting.py` (PR #2)
- [x] 🎨 Queue UI: four states + Completed automatically feed, cards with quoted evidence + source + date
- [x] 🎨 Draft edit + approve flow → POST /outbox, shows `recorded_not_sent`
- [ ] ✏️ Plain-language card copy a non-technical staffer understands at a glance; no jargon/scores
- [ ] ✏️ Tone QA (Vanessa): every draft sounds like a person, not a fundraising robot; scorecard readable in 30 seconds
- [x] 🔧 Test all three cases end-to-end; Cedar opt-out persisted locally (outbox won't enforce it) — `backend/tests` + dashboard walkthrough
- [x] 🧠 Permissions checked before drafting AND again before approval; prospect notes filtered by scenario clock — `guardrails.py` / `pipeline.py`, and the dashboard approve route re-checks too
- [x] 🔧 Reprocess same dataset: zero duplicate messages/gifts/approvals/tasks (idempotency) — `test_reprocessing_*`, `test_approve_records_in_outbox_once`
- [x] 📚 Next action + owner + follow-up date verified on every card (Juniper: Friday Dec 18) — `test_every_decision_has_contract_fields`, `test_juniper_ready_with_draft_due_friday`

## Alex second act (6:55–7:30)
- [ ] 📚 Alex timeline + platform exports understood; planted cases listed in Slack — list written in `DATA_CHECKS.md`, ready to paste into Slack
- [x] 🧠 Ingest exports, de-duplicate gifts (Dec 1 duplicate recorded once) — `DataLayer.list_gifts(donor_id, as_of)` in `backend/qwell_agent/data_layer.py`, using the same rules as `tools/export_duplicates.py` (loaded from it); Dec 1 `AB44484415` counted once with both export lines kept, `DEMO-AX-0103` hidden until Jan 3, Jan 12 summary = 2 × $25 = $50 for 2026 (`backend/tests/test_people.py`)
- [x] 🔧 Duplicates CSV export (`platform, platform_id, file_line`) → run `tools/score_dedupe.py`, capture output for SUBMISSION.md — `tools/export_duplicates.py` → `exports/duplicates.csv`; scorer PASS (2 of 2 flagged once, 0 wrong), output in SUBMISSION.md
- [x] 🧠 Capacity as evidence kinds, no score: past gifts / stated range / interest / unknown — `people.capacity_view` on `get_capacity_evidence`; Alex reads "Interest in a larger gift, no stated range" from Dec 3, and that routes to a person with no ask drafted
- [x] 🧠 Contact preferences per purpose: appeals paused ≠ program updates paused; appeal attempt blocked, update allowed — Alex (`P-ALEX`) now comes from the agent (`GET /decisions`, `backend/qwell_agent/people.py`) via `guardrails.contact_blocked` per purpose; after Dec 8 the year-end appeal (C02) is blocked and a program update is ready for review. Opt-outs/pauses written in donor replies (DR003, DR014, DR019, DR024, DR025, DR030) aren't in the preference lists, so the data layer records them itself (D0138 ends up opted out everywhere; the pack data is untouched). PU08 (`approved_public`) is never put in a donor draft: it is flagged on Alex's card, and if it is the only new update a person decides.
- [x] 🎨 Alex card + scenario-clock advance control in UI; before/after state visible
- [x] ✏️ Director digest copy: progress, next action, needs-judgment — short enough to read aloud — `web/src/lib/digest.ts`: a read-aloud digest built from the decisions, in the Overview with a copy button
- [x] 🔧 Clock reset + clean rerun works; tokens + cost per run measured and shown — reset clears the agent's state too; real Claude runs measured by `app/measure_cost.py` (Haiku 5.5 $0.00039/run, Sonnet 5.5 $0.0040/run), shown in the dashboard's Done for you panel

## Text briefing + scale (only if core is solid)
- [x] 🧠 Text chat endpoint: grounded answers from decision objects ("Who needs me today?", "Why was Cedar suppressed?") — `POST /api/chat` in `app/server.py` (PR #1)
- [x] 🎨 Chat panel in dashboard; executive briefing (handled automatically / needs attention / due next / prevented + why)
- [x] 🔧 Completed-automatically counts measured from app state (processed, duplicates prevented, suppressed, drafts, human decisions) — the dashboard computes counts from decisions + outbox (`web/src/lib/measure.ts`); duplicates prevented and preferences reconciled are now measured by the data layer and returned as `metrics` on `GET /decisions` (`get_operational_metrics`), and the dashboard shows them under Done for you
- [x] 🧠 `POST /process` (returns created vs. already-existing drafts/approvals/tasks, for the live "run it again, zero duplicates" demo step) and `GET /export` (JSON/CSV: relationship, stage, evidence source, contact permissions, next action) — agent service (`backend/qwell_agent/service.py`), proxied as `/api/process` and `/api/export[?format=csv]`; second run creates zero (`backend/tests/test_operations.py`)
- [x] 🎨 All-relationships table (read-only, filterable) — stretch after minimum demo + Alex; see SCALE.md — `web/src/components/AllRelationships.tsx`: Today / All relationships switch, 7 decision filters with live counts, search, click a row to open its card
- [x] 🧠 Chat answers grounded questions with evidence (going cold? before Friday? why suppressed? what changed for Alex?) — chat cannot bypass policy — agent chat (`backend/qwell_agent/chat.py`) also answers "what's due before Friday" (next Friday from the clock) and "who's going cold" (rule stated in the answer: no message from them in 7+ days, not suppressed/scheduled/approved), quoting evidence with date + source; "what changed for Alex" summarizes a `P-ALEX` decision when the agent has one, and otherwise says honestly that Alex isn't handled by the agent yet
- [x] 🧠 Service-layer functions named per MCP_ROADMAP.md (no MCP server tonight) — all 12 in `backend/qwell_agent/tools.py` (plain functions over `Service`; a test checks the names against MCP_ROADMAP.md); none approves or sends

## Ship (7:30–8:00)
- [ ] 🔧 7:40 feature freeze; fallback screen recording captured
- [ ] ✏️ Demo rehearsed twice (DEMO.md): 4-min top-3 cut + 2-min recording cut; Vanessa narrates, Madison drives; Clayton named; roadmap labeled as roadmap
- [x] 📚 Every number/quote on screen checked against pack data; no invented facts — `app/tests/test_data_accuracy.py`
- [ ] ✏️ SUBMISSION.md complete: run/pause/resume, measured cost + monthly estimate, human decisions, January measures, export, no-credits behavior, owner + backup — filled in with measured numbers; only the demo link is left
- [ ] 🔧 Pause control + portable CSV/JSON export demonstrated; fresh-clone setup verified — **done:** Pause/Resume, Run it again and Export CSV/JSON are dashboard buttons, demonstrated live in agent mode (pause blocks `/process` and approve with 409 `paused`; a second run creates nothing; CSV export downloads). Backed by `POST /pause` / `/resume` / `/process`, `GET /export`, tests in `backend/tests/test_operations.py` and `app/tests/test_server.py`. **Not yet:** fresh-clone setup not verified
- [ ] 🔧 Repo public, MIT at root, no secrets; Google Form submitted by 8:00 (team name, track, repo link, deployed link OR 2-min recording)

---

## Open follow-ups from reviews and integration
- [x] 🧠 Merge PR #4 (agent service layer) — verified against current `main` — merged 2026-12-15
- [x] 🎨 PR #5 review follow-ups (comment is on the merged PR): (1) `list_decisions` skips the agent re-check when the mock clock is unreachable, so fixture decisions stay draft-eligible — mark them `draft_eligible=false` with `agent_check.unavailable`; (2) drop `draft`/`outreach` when `reconcile` makes routing suppressed or needs-judgment; (3) return a 503 "couldn't re-check" instead of `not_draft_eligible` when the re-check itself fails; (4) `ROUTING[c.routing]?.label ?? c.routing` in `DetailPane.tsx`; (5) `test_server.py` should not fail at import if `backend/tests/fixtures/notes.json` moves — all five done, with tests
- [x] 🧠 Anil: implement the functions in `AGENT_INTERFACE.md` and swap `StopgapData` for his layer in `backend/service.py` (one line); run `python3 -I -m unittest discover -s backend/tests` against it — `backend/qwell_agent/data_layer.py` (`DataLayer`) is now the default (`--stopgap` for the old adapter); `test_people.py` runs the service (Juniper / Blue Lantern / Cedar + Alex) on it. Needs `STARTER_PACK_DIR`.
- [ ] 🧠 Note classification is regex rules tuned on the 14 pack notes; unrecognized inbound notes fail closed, but unseen phrasings will be missed. Optional: a Claude second opinion that can only escalate, never relax
- [x] 🔧 `web/tsconfig.tsbuildinfo` is committed but is a generated file; stop tracking it (`.gitignore`) so `npm run typecheck` does not dirty the tree — untracked and ignored

## If you finish your section early
- 📚 Extra traps from the 14 prospect notes (reward-redemption privacy ask, do-not-contact retry suggestion, therapy-practice data question) as bonus cards
- 🎨 Empty states, loading states, reset button for demo reruns — ✅ done (PR #1)
- ✏️ One-slide "production path": real email, CRM export, Gateway observability, MCP access for external assistants
- 🧠 Cost guardrails: Haiku runtime test, per-run token/cost display, monthly estimate at stated volume
- 🔧 Fresh-clone test: can a volunteer run it from the README alone?
