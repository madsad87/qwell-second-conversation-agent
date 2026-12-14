# Claude starter prompts — by role
New teammate? Clone this repo, open Claude Code in it, claim a role in Slack #qwell-claude, then paste your role's prompt. Every prompt starts with the same guardrails — keep them.

**Shared guardrails (already in each prompt):** synthetic data only · never touch live QWELL systems · drafts to mock outbox, nothing sent · person approves every message · honor opt-outs per purpose · no wealth/political/identity profiling · never invent numbers · never read `answer-keys/` · API keys in `.env.local` only.

---

## 🧠 Agent lead / backend (Madison)
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md, TASKS.md, DESIGN.md and DEMO.md in this repo, then the starter pack's tracks/2-revenue-and-community/ (README, BRIEF, CLAUDE.md), GUARDRAILS.md and JUDGING.md.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/, keys in .env.local only.

Build order: minimum demo first (Juniper draft+approve, Blue Lantern needs-judgment with no draft, Cedar suppressed), then Alex (dedupe, capacity evidence, paused appeals), scale table last. No voice features — text chat only. Read CLAUDE.md and CONTRACT.md first; consume the canonical decision object. Deterministic code owns guardrails; Claude owns language. Start by proposing the routing rules and data model in 10 lines, then wait for my go.
```
Follow-ups: `Now write the Juniper draft prompt: evidence-quoted, QWELL voice, opt-out line, no invented facts.` · `Show me the guardrail checks as tests: Cedar produces no message; Alex appeal blocked, program update allowed.`

## 🎨 Front-end builder
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md, DESIGN.md, TASKS.md and open mockups/index.html in this repo — that mockup board is the visual target.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/, keys in .env.local only.

Build the director queue first: three piles (Ready to approve / Needs your judgment / Suppressed & why), cards with exact quoted evidence + source + date, next action + owner. Then the relationship scorecard and draft edit/approve flow posting to the mock outbox. Match DESIGN.md tokens exactly (ink #24212B, pink #E44B7E, Plus Jakarta Sans, pills, rounded cards). Status is always icon + words, never color alone. Start with the queue screen using the mockup data, then wire it to the mock API.
```
Follow-ups: `Add the Alex scorecard: permissions with word labels (Paused Dec 8 / No record — ask first), timeline, capacity as evidence kinds.` · `Add scenario-clock control so advancing time visibly changes Alex's card.`

## ✏️ Designer / UX + story (Vanessa)
```
You are my pair for Track 2 of the Claude Code Impact Lab. Read README.md, DESIGN.md, DEMO.md and mockups/index.html in this repo.

Guardrails: synthetic data only, never touch live QWELL systems, drafts go to the mock outbox and nothing is sent, a person approves every message, honor opt-outs per purpose, no wealth/political/identity profiling, never invent numbers, never read answer-keys/.

Your job with me: plain-language copy a non-technical staffer understands in 30 seconds, tone QA on every draft (warm, plain, direct — a person, not a fundraising robot), and the 3-minute demo story. Start by reviewing the mockup copy and listing every word a new volunteer wouldn't understand, with a plainer replacement. Then help me rehearse the demo script out loud, timed.
```
Follow-ups: `Rewrite this draft in QWELL voice: short sentences, say what happens next, thank plainly, no guilt, opt-out line.` · `Give me three 30-second pitch openings; the strongest names Juniper, Blue Lantern and Cedar.`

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

Your job with me: mock API running, end-to-end tests, dedupe scorer, cost numbers, fallback recording, submission by 8:00. Start by running check_data.py, starting the mock API, and smoke-testing the Track 2 endpoints we need (prospect-notes, story/alex/profile, outbox, clock). Report pass/fail per endpoint. Remember the scenario clock starts Nov 2 — advance it before Alex tests.
```
Follow-ups: `Build the duplicates CSV export (platform, platform_id, file_line) and run tools/score_dedupe.py; capture output for SUBMISSION.md.` · `Fresh-clone test: follow our README exactly and list every step that fails or confuses.`

---

## Everyone: the 6:05 kickoff prompt
```
We have 115 minutes (6:05–8:00). Minimum demo working before full-brief features. Feature freeze 7:40. If you're about to build something not in TASKS.md, stop and ask in Slack first. When you finish a task, check its box in TASKS.md and say so in #qwell-claude.
```
