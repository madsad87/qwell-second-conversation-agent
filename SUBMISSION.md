# QWELL Conversation Agent — Submission
Track 2 · Revenue and Community Manager Agents · Claude Code Impact Lab, Austin · Dec 14, 2026

## Team
- Madison Sadler — agent lead / backend
- Vanessa Naredo — designer / UX + story
- _add teammates + roles_

## What we built
_One paragraph: ED queue (ready / needs judgment / suppressed), relationship scorecards, draft approval to mock outbox, Alex memory (dedupe, capacity evidence, per-purpose preferences), chat/voice if shipped._

## How to run it
1. Clone starter pack; `python tools/check_data.py`; `python mock-api/server.py` (127.0.0.1:8787)
2. _App install/run commands_
3. Advance scenario clock before Alex demo: `POST /clock/advance`
4. API key via `.env.local` (see `.env.example`)

## How to pause / stop it
_Exact steps a volunteer can follow without us._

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

## January measure of success
_One number QWELL can check in January (e.g. follow-ups completed within 7 days, zero asks after opt-out)._

## Export / handoff
_Relationship record format + how another volunteer runs this Monday._

## Demo
_Link to recording / repo_
