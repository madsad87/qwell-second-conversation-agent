# QWELL - Conversation Agent
### Track 2 · Revenue and Community Manager Agents · Claude Code Impact Lab, Austin · Dec 14, 2026

**The problem.** QWELL's Executive Director owns donor and business-partner relationships, but follow-up goes quiet between volunteer shifts. A receipt closes a transaction; nobody earns the second conversation. And a repeated ask after someone declined damages the relationship.

**What we're building.** One short update for the Executive Director: who should hear from QWELL next, what QWELL can say to them, and where a person must step in. Every recommendation carries the exact quoted evidence behind it. Drafts wait for human approval in the mock outbox — nothing is ever sent. Opt-outs and paused appeals are remembered, per purpose, forever.

**Multimodal, aimed at the director:** dashboard queue (Ready to approve / Needs your judgment / Suppressed & why), chat and voice to ask "who needs me today?", dictate edits, and approve between shifts. Email is the draft-and-approve surface.

**Guardrails are the product.** Deterministic code owns opt-outs, contact preferences, de-duplication, and terms→human routing. Claude owns language: classifying notes, drafting in QWELL's voice, summarizing evidence, writing the director's digest. No wealth scoring, no political/identity profiling, synthetic data only, a person approves every message.

## Minimum demo (build this first)
1. **Juniper Co-op** asked for a one-page sponsorship overview by Friday Dec 18 → personal draft reply, one next action + owner + date, director edits/approves → mock outbox.
2. **Blue Lantern** asked if $500 buys exclusive naming rights → routed to director with original question attached, **no send-ready message**.
3. **Cedar Studio** said stop contacting us → suppressed, opt-out recorded by the system itself.

## Second act: Alex
$25/month donor. Dec 1 gift appears twice in the export → recorded once. "Might give more," no amount → capacity is interest with no stated range. Dec 8: pause fundraising appeals, keep program updates → year-end appeal blocked, program update allowed. The system remembers.

## Start here (tonight)
- Starter pack: https://github.com/greaterqwell/claudeimpactlabATX — read `tracks/2-revenue-and-community/` (README, BRIEF, CLAUDE.md), `GUARDRAILS.md`, `JUDGING.md`
- `python tools/check_data.py` then `python mock-api/server.py` (127.0.0.1:8787)
- Team chat: Slack **#qwell-claude** — join here: https://join.slack.com/t/groupbuildday/shared_invite/zt-4kkacvh39-guQlGOv5Wna8fvSJVvL9Bw
- Roles to claim: [TEAM.md](TEAM.md) · Task list: [TASKS.md](TASKS.md) · Demo script: [DEMO.md](DEMO.md)
- Mockups: [mockups/index.html](mockups/index.html) — director queue, relationship scorecard, draft approval + voice, system pipeline and build-lane diagrams (open in a browser)
- Design: [DESIGN.md](DESIGN.md) — QWELL app palette, type, components, accessibility and voice rules
- Sample API response: [samples/alex-profile-2026-12-14.json](samples/alex-profile-2026-12-14.json)

## Status
Prep scaffold created before team formation. Architecture and scope are proposals for the team to ratify or change at kickoff — nothing here is locked.
