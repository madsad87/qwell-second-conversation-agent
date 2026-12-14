# QWELL Conversation Agent — Submission
Track 2 · Revenue and Community Manager Agents · Claude Code Impact Lab, Austin · Dec 14, 2026

## Team
- Madison Sadler — agent lead / backend
- Vanessa Naredo — designer / UX + story
- _add teammates + roles_

## What we built
_One paragraph: ED queue (ready / needs judgment / suppressed), relationship scorecards, draft approval to mock outbox, Alex memory (dedupe, capacity evidence, per-purpose preferences), text chat briefing._

## How to run it
1. Clone starter pack; `python tools/check_data.py`; `python mock-api/server.py` (127.0.0.1:8787)
2. _App install/run commands_
3. Advance scenario clock before Alex demo: `POST /clock/advance`
4. API key via `.env.local` (see `.env.example`)

## Pause / resume
_Exact steps a volunteer can follow without us. Proposed QWELL owner + backup: name them._

## Without AI credits
_What still works if credits run out (queue, suppression, preferences, export are deterministic)._

## What a person must decide
- Sponsorship terms / naming / pricing (e.g. Blue Lantern)
- Every outgoing message (approve / edit / hold)
- _add_

## Guardrails enforced in code
- Opt-outs + do-not-contact suppression; per-purpose preferences (paused appeals ≠ paused updates)
- Gift de-duplication; capacity as evidence kinds, no wealth score
- Drafts to mock outbox only — nothing sent; synthetic data only

## Dedupe scorer output
```
_paste tools/score_dedupe.py output_
```

## Cost
- Model(s): _ · Tokens per run: _ · Cost per run: _ · Estimated weekly/monthly: _

## January success measures (align with QWELL)
Relevant replies · qualified conversations · suppressed duplicates · volunteer minutes per relationship advanced · preference violations (target zero) · director review workload. The 15–20 min/prospect figure is a planning estimate — do not present unverified savings as measured results.

## Export / handoff
_Relationship record format + how another volunteer runs this Monday._

## Demo
Deployed link OR 2-minute screen recording: _link_. Submit via event Google Form by 8:00 (team name, track, repo link, demo link).
