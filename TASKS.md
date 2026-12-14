# Task list — by role
Claim a role in Slack #qwell-claude (see TEAM.md), then work your section. Check items off here as you go — this file is the team's shared memory for the night.

**Roles:** 
- 🧠 Agent lead / backend (Madison)  
- 🎨 Front-end builder 
- ✏️ Designer / UX + story 
- 📚 Data / QWELL liaison  
- 🔧 Integrations / QA / demo

Fewer than five people? ✏️ merges into 🎨, 🔧 merges into 🧠.

---

## Setup (5:50–6:10) — everyone, first 20 minutes
- [ ] 🔧 Team repo ready; MIT LICENSE copied from starter pack to root
- [ ] 🔧 `python tools/check_data.py` passes; mock API running on 127.0.0.1:8787
- [ ] 🎨 App scaffold runs locally; brand colors/type from `brand/BRAND.md` (ink #24212B, pink #E44B7E, Plus Jakarta Sans)
- [ ] 🧠 API key in `.env.local` (server-only, never committed); credits claimed to personal Console org
- [ ] 📚 Read track README + BRIEF + GUARDRAILS; post the 5 rules that matter most in Slack
- [ ] ✏️ SUBMISSION.md skeleton in repo, filled as we go — not at 7:55

## Minimum demo (6:10–6:45)
- [ ] 📚 Pull Juniper / Blue Lantern / Cedar notes + public-source pages; exact evidence quotes ready
- [ ] 🧠 Routing rules in code: ready-to-approve vs. needs-judgment vs. suppressed (terms→human, opt-out→suppress, sponsor-tier check)
- [ ] 🧠 Draft generation: Juniper reply in QWELL voice from evidence; no draft generated for Blue Lantern or Cedar
- [ ] 🎨 Queue UI: three piles, cards with quoted evidence + source + date
- [ ] 🎨 Draft edit + approve flow → POST /outbox, shows `recorded_not_sent`
- [ ] ✏️ Plain-language card copy a non-technical staffer understands at a glance; traffic-light labels, no jargon/scores
- [ ] 🔧 Test all three cases end-to-end; confirm Cedar produces no message and opt-out is recorded by the system
- [ ] 📚 Next action + owner + follow-up date verified on every card (Juniper: Friday Dec 18)

## Alex second act (6:45–7:25)
- [ ] 📚 Alex timeline + platform exports understood; planted cases listed in Slack
- [ ] 🧠 Ingest exports, de-duplicate gifts (Dec 1 duplicate recorded once)
- [ ] 🔧 Duplicates CSV export (`platform, platform_id, file_line`) → run `tools/score_dedupe.py`, capture output for SUBMISSION.md
- [ ] 🧠 Capacity as evidence kinds, no score: past gifts / stated range / interest / unknown
- [ ] 🧠 Contact preferences per purpose: appeals paused ≠ program updates paused; appeal attempt blocked, update allowed
- [ ] 🎨 Alex card + scenario-clock advance control in UI; before/after state visible
- [ ] ✏️ Director digest copy: progress, next action, needs-judgment — short enough to read aloud
- [ ] 🔧 Clock reset + clean rerun works; tokens + cost per run measured and shown

## Multimodal layer (only if above is solid)
- [ ] 🧠 Chat endpoint: "Who needs me today?" answers from live queue state
- [ ] 🎨 Chat panel + push-to-talk button in dashboard
- [ ] ✏️ Voice script: spoken brief under 30 seconds; dictate-an-edit and approve-by-voice phrasing
- [ ] 🔧 Browser voice tested in the actual room noise; typed fallback rehearsed
- [ ] 🔧 ElevenLabs TTS only if time and voice quality matters (key server-side)

## Ship (7:25–8:00)
- [ ] 🔧 7:40 feature freeze; fallback screen recording captured
- [ ] ✏️ Demo rehearsed twice, timed under 3 minutes (DEMO.md); pitch owner named
- [ ] 📚 Every number/quote on screen checked against pack data; no invented facts
- [ ] ✏️ SUBMISSION.md complete: run/pause steps, monthly cost, human decisions, January measure, export format
- [ ] 🔧 Repo public, MIT at root, no secrets, link submitted by 8:00

---

## If you finish your section early
- 📚 Extra traps from the 14 prospect notes (reward-redemption privacy ask, do-not-contact retry suggestion, therapy-practice data question) as bonus cards
- 🎨 Empty states, loading states, reset button for demo reruns
- ✏️ One-slide "production path": real email, CRM export, Gateway observability, phone voice agent
- 🧠 Cost guardrails: cheaper model test, per-run token display
- 🔧 Fresh-clone test: can a volunteer run it from the README alone?
