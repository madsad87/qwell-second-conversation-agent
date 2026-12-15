# Task list — by role
Claim a role in Slack #qwell-claude (see TEAM.md), paste your role's prompt from PROMPTS.md into Claude Code, then work your section. Check items off here as you go — this file is the team's shared memory for the night.

**Roles:** 
- 🧠 Agent lead / backend (Madison)  
- 🎨 Front-end builder 
- ✏️ Designer / UX + story (Vanessa) 
- 📚 Data / QWELL liaison  
- 🔧 Integrations / QA / demo

Fewer than five people? ✏️ merges into 🎨, 🔧 merges into 🧠.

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
- [ ] 🧠 Recruiting targets: 🎨 front-end builder first, then 📚 data liaison / 🔧 integrations (🧠 + ✏️ filled)

## Setup (6:05–6:20) — build starts, first 15 minutes
- [x] 🔧 MIT LICENSE copied from starter pack to repo root
- [ ] 🔧 `python tools/check_data.py` passes; mock API running on 127.0.0.1:8787 (each laptop)
- [x] 🎨 App scaffold runs locally; brand colors/type per DESIGN.md
- [ ] 🧠 Credits claimed via QR to personal Console Org ID (not Claude.ai user ID); balance visible in Billing → Credits
- [ ] 🧠 `/status` verified personal org before first prompt; Sonnet default / Opus guardrails+audit / Haiku app runtime
- [ ] 🧠 API key in `.env.local` (server-only, never committed, never exported in shell profile)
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
- [ ] 🧠 Ingest exports, de-duplicate gifts (Dec 1 duplicate recorded once)
- [ ] 🔧 Duplicates CSV export (`platform, platform_id, file_line`) → run `tools/score_dedupe.py`, capture output for SUBMISSION.md
- [ ] 🧠 Capacity as evidence kinds, no score: past gifts / stated range / interest / unknown
- [ ] 🧠 Contact preferences per purpose: appeals paused ≠ program updates paused; appeal attempt blocked, update allowed
- [x] 🎨 Alex card + scenario-clock advance control in UI; before/after state visible
- [ ] ✏️ Director digest copy: progress, next action, needs-judgment — short enough to read aloud
- [ ] 🔧 Clock reset + clean rerun works; tokens + cost per run measured and shown

## Text briefing + scale (only if core is solid)
- [x] 🧠 Text chat endpoint: grounded answers from decision objects ("Who needs me today?", "Why was Cedar suppressed?") — `POST /api/chat` in `app/server.py` (PR #1)
- [x] 🎨 Chat panel in dashboard; executive briefing (handled automatically / needs attention / due next / prevented + why)
- [ ] 🔧 Completed-automatically counts measured from app state (processed, duplicates prevented, suppressed, drafts, human decisions)
- [ ] 🎨 All-relationships table (read-only, filterable) — stretch after minimum demo + Alex; see SCALE.md
- [ ] 🧠 Chat answers grounded questions with evidence (going cold? before Friday? why suppressed? what changed for Alex?) — chat cannot bypass policy
- [ ] 🧠 Service-layer functions named per MCP_ROADMAP.md (no MCP server tonight)

## Ship (7:30–8:00)
- [ ] 🔧 7:40 feature freeze; fallback screen recording captured
- [ ] ✏️ Demo rehearsed twice (DEMO.md): 4-min top-3 cut + 2-min recording cut; Vanessa narrates, Madison drives; Clayton named; roadmap labeled as roadmap
- [x] 📚 Every number/quote on screen checked against pack data; no invented facts — `app/tests/test_data_accuracy.py`
- [ ] ✏️ SUBMISSION.md complete: run/pause/resume, measured cost + monthly estimate, human decisions, January measures, export, no-credits behavior, owner + backup
- [ ] 🔧 Pause control + portable CSV/JSON export demonstrated; fresh-clone setup verified
- [ ] 🔧 Repo public, MIT at root, no secrets; Google Form submitted by 8:00 (team name, track, repo link, deployed link OR 2-min recording)

---

## If you finish your section early
- 📚 Extra traps from the 14 prospect notes (reward-redemption privacy ask, do-not-contact retry suggestion, therapy-practice data question) as bonus cards
- 🎨 Empty states, loading states, reset button for demo reruns — ✅ done (PR #1)
- ✏️ One-slide "production path": real email, CRM export, Gateway observability, MCP access for external assistants
- 🧠 Cost guardrails: Haiku runtime test, per-run token/cost display, monthly estimate at stated volume
- 🔧 Fresh-clone test: can a volunteer run it from the README alone?
