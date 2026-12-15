# Claude starter prompts — by role
New teammate? Clone this repo, open Claude Code in it, claim a role in Slack #qwell-claude, then paste your role's prompt. Every prompt starts with the same guardrails — keep them.

**Model routing (token-conscious):** Sonnet 5.5 default for building · Opus only for guardrails first pass, stuck bugs, 7:40 audit · Haiku for app runtime drafts/briefing. Verify `/status` shows your personal Console org before first prompt.

**Shared guardrails (already in each prompt):** synthetic data only · never touch live QWELL systems · drafts to mock outbox, nothing sent · person approves every message · honor opt-outs per purpose · no wealth/political/identity profiling · never invent numbers · never read `answer-keys/` · API keys in `.env.local` only.

---

## 🧠 Agent lead / backend (Madison)
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md, CLAUDE.md, CONTRACT.md, ARCHITECTURE.md, EDGE_CASES.md, TASKS.md, DESIGN.md and DEMO.md in this repo, then the starter pack's tracks/2-revenue-and-community/ (README, BRIEF, CLAUDE.md), GUARDRAILS.md and JUDGING.md.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/, keys in .env.local only.

Build order: minimum demo first (Juniper draft+approve, Blue Lantern needs-judgment with no draft, Cedar suppressed + opt-out persisted locally), then Alex (dedupe, capacity evidence, paused appeals), then briefing/measured counts, scale table last. No voice — text chat only, and chat cannot bypass policy. Consume the canonical decision object (CONTRACT.md); service-layer functions named per MCP_ROADMAP.md, no MCP server tonight. Deterministic code owns guardrails; Claude owns language; uncertain cases fail closed to a person. Check permissions before drafting and again before approval; filter prospect notes by scenario clock; reprocessing must be idempotent. The user is ED Clayton Gibson. Start by proposing the routing rules and data model in 10 lines, then wait for my go.
```
Follow-ups: `Audit the guardrail engine against EDGE_CASES.md — every case, pass/fail with evidence.` · `Now write the Juniper draft prompt: evidence-quoted, QWELL voice, opt-out line, no invented facts.` · `Show me the guardrail checks as tests: Cedar produces no message; Alex appeal blocked, program update allowed.`

## 🎨 Front-end builder
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md, DESIGN.md, CONTRACT.md, SCALE.md, TASKS.md and open mockups/index.html + mockups/all-relationships.html — those boards are the visual target.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/, keys in .env.local only.

Build the director queue first: four states (Ready for review / Needs your judgment / Scheduled for later / Suppressed) plus a Completed automatically feed with measured counts, cards with exact quoted evidence + source + date, next action + owner. Then person detail/scorecard, draft edit/approve posting to the mock outbox, executive briefing, and text chat panel — all consuming the same decision objects. All-relationships table is stretch only. Match DESIGN.md tokens exactly (ink #24212B, pink #E44B7E, Plus Jakarta Sans, pills, rounded cards). Status is always icon + words, never color alone. Start with the queue screen using the mockup data, then wire it to the mock API.
```
Follow-ups: `Add the briefing header: what happened, handled automatically, needs attention, due next, prevented + why — counts from state, never hard-coded.` · `Add the Alex scorecard: permissions with word labels (Paused Dec 8 / No record — ask first), timeline, capacity as evidence kinds.` · `Add scenario-clock control so advancing time visibly changes Alex's card.`

## ✏️ Designer / UX + story (Vanessa)
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md, DESIGN.md, DEMO.md and mockups/index.html in this repo.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/.

Your job with me: plain-language copy a non-technical staffer understands in 30 seconds, tone QA on every draft (warm, plain, direct — a person, not a fundraising robot), and the demo story (DEMO.md: process → completed automatically → Juniper → Blue Lantern → Cedar → reprocess/idempotency → Alex over time → briefing/metrics/export/pause/cost; MCP is closing vision only, clearly labeled roadmap). ED is Clayton Gibson — name him. Start by reviewing the mockup copy and listing every word a new volunteer wouldn't understand, with a plainer replacement. Then help me rehearse the demo script out loud, timed.
```
Follow-ups: `Rehearse the 4-minute top-3 version and the 2-minute recording cut.` · `Rewrite this draft in QWELL voice: short sentences, say what happens next, thank plainly, no guilt, opt-out line.` · `Give me three 30-second pitch openings; the strongest names Juniper, Blue Lantern and Cedar.`

## 📚 Data / QWELL liaison
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md and TASKS.md in this repo, then the starter pack's data/fundraising/track2/README.md, data/story/README.md and GUARDRAILS.md.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/ — run scorers instead.

Your job with me: evidence and accuracy. Verify EDGE_CASES.md case by case against the data. Start by listing the 14 prospect notes with business, date, exact quote and correct routing (ready / judgment / suppressed / wait), and flag every trap. Then verify the public-source pages for Juniper (PS008), Blue Lantern (PS009) and Cedar (PS010). Every number or quote that reaches the screen gets checked against the pack first.
```
Follow-ups: `Walk Alex's timeline and list what the system must remember at each date, including what must NOT be linked (survey).` · `Check this screen copy against the data — flag anything invented.`

## 🔧 Integrations / QA / demo
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md, TASKS.md and SUBMISSION.md in this repo, then the starter pack's mock-api docs and JUDGING.md.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/ — run scorers instead. Keys in .env.local only.

Your job with me: mock API running, end-to-end tests incl. EDGE_CASES.md and idempotent reprocessing, dedupe scorer, measured token/cost per run + monthly estimate, pause/resume + CSV/JSON export verified, 2-minute fallback recording, Google Form submission by 8:00 (team name, track, repo link, deployed link or recording). Judging /25: impact 10, technical 5, feasibility 5, responsible AI 5. Start by running check_data.py, starting the mock API, and smoke-testing the Track 2 endpoints we need (prospect-notes, story/alex/profile, outbox, clock). Report pass/fail per endpoint. Remember the scenario clock starts Nov 2 — advance it before Alex tests.
```
Follow-ups: `Build the duplicates CSV export (platform, platform_id, file_line) and run tools/score_dedupe.py; capture output for SUBMISSION.md.` · `Fresh-clone test: follow our README exactly and list every step that fails or confuses.`

---

## Everyone: the 6:05 kickoff prompt
```
We have 115 minutes (6:05–8:00). Sonnet default, Opus for guardrails/audit, Haiku at app runtime. Minimum demo working before full-brief features; scale/MCP only after core. Feature freeze 7:40, then Opus audit against EDGE_CASES.md. If you're about to build something not in TASKS.md, stop and ask in Slack first. When you finish a task, check its box in TASKS.md and say so in #qwell-claude.
```
