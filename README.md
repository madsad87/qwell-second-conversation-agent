<p align="center"><img src="assets/qwell-icon.png" width="120" alt="QWELL Conversation Agent icon"></p>

# QWELL — Conversation Agent
### Track 2 · Revenue and Community Manager Agents · Claude Code Impact Lab, Austin · Dec 14, 2026

Built in one evening at the Austin Claude Code Impact Lab for **QWELL Community Foundation**, and donated open source (MIT).

**The problem.** QWELL's Executive Director owns donor and business-partner relationships, but follow-up goes quiet between volunteer shifts. A receipt closes a transaction; nobody earns the second conversation. And a repeated ask after someone declined damages the relationship.

**What we built.** An autonomous relationship-stewardship agent: one short update for the Executive Director (Clayton Gibson) — who should hear from QWELL next, what QWELL can say to them, and where a person must step in. Every recommendation carries the exact quoted evidence behind it. Drafts wait for human approval in a mock outbox; nothing is ever sent. Opt-outs and paused appeals are remembered, per purpose, and enforced by code.

- **Dashboard queue** — Ready for review / Needs your judgment / Scheduled for later / Suppressed, plus a Completed automatically feed with measured counts
- **Relationship scorecards** — evidence quotes, contact permissions, capacity as evidence kinds (never a wealth score)
- **Draft edit + approve** — Claude drafts in QWELL's voice; approval re-checks permissions and draft rules before recording
- **Director digest + text chat** — "Who needs me today?" answered from the decision objects, with evidence; chat cannot bypass policy
- **All-relationships table, export, pause/resume, run-it-again** — reprocessing the same data creates zero duplicate drafts, approvals, or opt-outs

**Guardrails are the product.** Deterministic code owns opt-outs, contact preferences, de-duplication, and terms→human routing. Claude owns language: classifying notes, drafting, summarizing evidence, writing the digest. No wealth scoring, no political/identity profiling, synthetic data only, a person approves every message. Principles: every relationship remembered · every boundary respected · every recommendation explainable · every important decision human-owned.

## Team
- **Madison Sadler** — agent lead / backend (`backend/qwell_agent/`: routing, guardrails, drafting, pipeline)
- **Anil** — backend data layer (ingest, dedupe, clock filtering)
- **Godwyn** (`@goodguygoddy`) — front end (`web/` React dashboard, `app/` dashboard API) and data/QWELL liaison
- **Vanessa Naredo** — designer / UX and story (plain-language copy, tone QA, demo narrative)

16 pull requests merged across the evening. Full detail in [SUBMISSION.md](SUBMISSION.md).

## Demo cases
1. **Juniper Co-op** asked for a one-page sponsorship overview by Friday Dec 18 → evidence-backed draft, director edits/approves → recorded in mock outbox.
2. **Blue Lantern** asked if $500 buys exclusive naming rights → routed to the director with the original question; **no draft generated**.
3. **Cedar Studio** said stop contacting us → suppressed, opt-out persisted by our system (the mock outbox wouldn't enforce it).
4. **Alex Reyes** — Dec 1 gift appears twice in the export, recorded once; "might give more" with no amount stays interest, not capacity; Dec 8 appeals paused while program updates continue. The system remembers.

Deduplication scorer: **PASS** (2 duplicate gifts flagged exactly once, 0 wrongly flagged). Measured cost: ~$0.0038 per draft on Sonnet 5.5, ~$2.40/month at example volume (~$0.20 on Haiku). Without an API key everything still runs — routing, suppression, dedupe, queue, export, pause — with a labeled template drafter.

## How it works
```
Sources (notes · replies · exports · public pages · preferences)
  → Guardrails in code (opt-outs · per-purpose preferences · dedupe · terms→human)
  → Claude (classify · quote evidence · draft in QWELL's voice · ED digest · chat)
  → Human decides (approve / edit / hold) → mock outbox + portable export
Memory loop: every opt-out, pause, reply and approval writes back to the record.
```
![Architecture sketch](assets/architecture.png)

Stack: Python standard library agent service + dashboard API, React/TypeScript (Vite) front end, Anthropic API (Sonnet 5.5 default, Haiku option). Runs locally against the starter pack's mock API and scenario clock; no hosted deployment — see SUBMISSION.md §3 for fresh-clone setup (three terminals, ~10–15 minutes).

## Docs
- [SUBMISSION.md](SUBMISSION.md) — official submission: demo, run/pause, measured cost, human decisions, January measures
- [DEMO.md](DEMO.md) · [DESIGN.md](DESIGN.md) · [EDGE_CASES.md](EDGE_CASES.md) · [DATA_CHECKS.md](DATA_CHECKS.md)
- Contracts: [CLAUDE.md](CLAUDE.md) · [CONTRACT.md](CONTRACT.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [OWNERSHIP.md](OWNERSHIP.md) · [AGENT_INTERFACE.md](AGENT_INTERFACE.md)
- Roadmap (not built): [MCP_ROADMAP.md](MCP_ROADMAP.md) · [SCALE.md](SCALE.md)
- Build record: [TEAM.md](TEAM.md) · [TASKS.md](TASKS.md) · [PROMPTS.md](PROMPTS.md) · [mockups/](mockups/)

Starter pack: https://github.com/greaterqwell/claudeimpactlabATX (synthetic data only; never connect to live QWELL systems).
