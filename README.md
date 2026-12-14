<p align="center"><img src="assets/slack-icon.png" width="120" alt="QWELL Conversation Agent icon"></p>

# QWELL - Conversation Agent
### Track 2 · Revenue and Community Manager Agents · Claude Code Impact Lab, Austin · Dec 14, 2026

**The problem.** QWELL's Executive Director owns donor and business-partner relationships, but follow-up goes quiet between volunteer shifts. A receipt closes a transaction; nobody earns the second conversation. And a repeated ask after someone declined damages the relationship.

**What we're building.** One short update for the Executive Director: who should hear from QWELL next, what QWELL can say to them, and where a person must step in. Every recommendation carries the exact quoted evidence behind it. Drafts wait for human approval in the mock outbox — nothing is ever sent. Opt-outs and paused appeals are remembered, per purpose, forever.

**Autonomous relationship stewardship:** the agent researches, remembers, monitors, recommends, prepares communications, and escalates exceptions — the director retains authority over communications, commitments, and sensitive decisions. Dashboard queue (Ready for review / Needs your judgment / Scheduled for later / Suppressed, plus Completed automatically), relationship scorecards, all-relationships scale view, and a text chat to ask "who needs me today?" Email is the draft-and-approve surface. Principles: every relationship remembered · every boundary respected · every recommendation explainable · every important decision human-owned.

**Guardrails are the product.** Deterministic code owns opt-outs, contact preferences, de-duplication, and terms→human routing. Claude owns language: classifying notes, drafting in QWELL's voice, summarizing evidence, writing the director's digest. No wealth scoring, no political/identity profiling, synthetic data only, a person approves every message.

## Join the team
- 💬 **Slack #qwell-claude:** https://join.slack.com/t/groupbuildday/shared_invite/zt-4kkacvh39-guQlGOv5Wna8fvSJVvL9Bw — claim a role there
- 👥 **Roles:** [TEAM.md](TEAM.md) 
- ✅ **Tasks:** [TASKS.md](TASKS.md) 
- 🎬 **Demo script:** [DEMO.md](DEMO.md)
- 🖼 **Mockups:** [mockups/index.html](mockups/index.html) — queue, scorecard, draft approval, pipeline diagrams (open in a browser)
- 🎨 **Design:** [DESIGN.md](DESIGN.md) — QWELL app palette, type, components, accessibility, brand tone
- 🤖 **Claude starter prompts by role:** [PROMPTS.md](PROMPTS.md) — paste yours into Claude Code first
- ⚠️ **Edge cases:** [EDGE_CASES.md](EDGE_CASES.md)
- 📐 **Contracts:** [CLAUDE.md](CLAUDE.md) · [CONTRACT.md](CONTRACT.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [OWNERSHIP.md](OWNERSHIP.md) · [MCP_ROADMAP.md](MCP_ROADMAP.md) · [SCALE.md](SCALE.md)
- 📋 **Slack canvas:** [SLACK-CANVAS.md](SLACK-CANVAS.md) 
- 🧪 **Sample API response:** [samples/alex-profile-2026-12-14.json](samples/alex-profile-2026-12-14.json)

## Tonight (hosts' schedule)
- 5:00 check-in, food, credits QR scan
- 5:20 welcome + QWELL briefs (Brad Hayden)
- 5:40 teams form (max five)
- 5:50 Ben from Anthropic (15 min)
- **6:05–8:00 build**
- 8:20 top-3 demos
- 8:45 winner
- 9:00 out.

Recruiting window 5:00–6:05. Mentors: Damon, Ian, Brad. ED Clayton Gibson joins remotely.

Our clock:
- 6:05 setup
- 6:20 minimum demo
- 6:55 Alex
- 7:40 feature freeze
- 8:00 submit.

## Minimum demo (build this first)
1. **Juniper Co-op** asked for a one-page sponsorship overview by Friday Dec 18 → personal draft reply, one next action + owner + date, director edits/approves → mock outbox.
2. **Blue Lantern** asked if $500 buys exclusive naming rights → routed to director with original question attached, **no send-ready message**.
3. **Cedar Studio** said stop contacting us → suppressed, opt-out recorded by the system itself.

## Second act: Alex
$25/month donor. Dec 1 gift appears twice in the export → recorded once. "Might give more," no amount → capacity is interest with no stated range. Dec 8: pause fundraising appeals, keep program updates → year-end appeal blocked, program update allowed. The system remembers.

## How it works
![Example architecture sketch](assets/architecture.png)

*Example only — a layered mind dump of how this could fit together, not concrete architecture. Stack, pages and scope are the team's to ratify or change at kickoff; the guardrails and the mock-API data flow are the parts we hold firm.*

```
Sources (notes · replies · exports · public pages · preferences)
  → Guardrails in code (opt-outs · per-purpose preferences · dedupe · terms→human)
  → Claude (classify · quote evidence · draft in QWELL voice · ED digest)
  → Human decides (approve / edit / hold) → mock outbox + portable export
Memory loop: every opt-out, pause, reply and approval writes back to the record.
```

## Start here (tonight)
- Starter pack: https://github.com/greaterqwell/claudeimpactlabATX — read `tracks/2-revenue-and-community/` (README, BRIEF, CLAUDE.md), `GUARDRAILS.md`, `JUDGING.md`
- `python tools/check_data.py` then `python mock-api/server.py` (127.0.0.1:8787) · Python 3.9+ for pack tools
- Scenario clock starts Nov 2 — advance it (`POST /clock/advance`) before demoing Alex, or the profile looks empty
- API keys in `.env.local` only (see `.env.example`), never committed, never `NEXT_PUBLIC_`

## Status
Judging /25: day-one impact 10 · technical execution 5 · feasibility/handoff 5 · responsible AI 5 (guardrail break = responsible AI 1). Guiding question: “we'd use this Monday?” Prep complete before doors: brief, roles, role-tagged tasks, mockups, design guidelines, Slack + canvas, MIT license. Architecture and scope are proposals for the team to ratify or change at kickoff — nothing here is locked. Everything built tonight is open source and donated to QWELL Community Foundation (MIT).
