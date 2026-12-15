# QWELL Conversation Agent — Submission
Track 2 · Revenue and Community Manager Agents · Claude Code Impact Lab, Austin · Dec 14, 2026

## Team
- Madison Sadler — agent lead / backend (`backend/qwell_agent/`)
- Vanessa Naredo — designer / UX + story
- Godwyn (@goodguygoddy) — front-end builder (`web/`, `app/`) + data / QWELL liaison (`DATA_CHECKS.md`)
- Anil — backend data layer (ingest, dedupe, filtering)

## What we built
A morning queue for QWELL's Executive Director, Clayton Gibson. The agent reads every prospect note as of the scenario clock and routes each relationship to **Ready for review** (a draft is waiting), **Needs your judgment** (terms, money or privacy: no draft generated), **Scheduled for later** (out of office, "check back in March") or **Suppressed** (opted out or do-not-contact: no message generated). Each card quotes its evidence with date and source, says who owns the next step and when it's due, and shows per-purpose contact permissions. A draft can be edited, held or approved. Approval re-checks permissions and the draft rules, then records the message in the mock outbox as `recorded_not_sent`. Nothing is ever sent. Alex Reyes's card follows the story as the clock moves: gifts counted once, capacity as evidence (interest, no stated range), appeals paused while program updates continue. A chat panel answers grounded questions ("Who needs me today?", "Why was Cedar suppressed?") from the decision objects and can't bypass policy.

## How to run it
1. Starter pack: `python tools/check_data.py`, then `python mock-api/server.py` (127.0.0.1:8787).
2. Agent service: `python backend/service.py --port 8090`. Set `STARTER_PACK_DIR` to the starter pack folder if it isn't at `../starter-pack`.
3. Dashboard: `cd web`, `npm install`, then `npm run dev` with `QWELL_BACKEND_URL=http://127.0.0.1:8090` in the environment. Open http://localhost:5173. Without `QWELL_BACKEND_URL`, the dashboard runs on its own fixture, re-checked by the agent's rules.
4. Use the clock menu in the dashboard to jump to the event day (Dec 14, 10 am) or later story points. **Reset demo** resets the clock, the outbox and the agent's state.
5. API key: `ANTHROPIC_API_KEY` in `.env.local` (see `.env.example`), server-side only. Without it, drafts come from a labeled template.

Tests: `python -m unittest discover -s app/tests`, `python -m unittest discover -s backend/tests`, `python -m unittest discover -s tools/tests`, and `npm test` in `web/`.

## Pause / resume
- **Pause:** press **Pause** in the dashboard (`POST /pause` on the agent service). While paused, nothing is processed or recorded, approvals are refused, and the pause survives a restart. Stopping both processes (Ctrl+C) also stops everything; nothing runs on a schedule and nothing is sent.
- **Resume:** press **Resume** (`POST /resume`), or start the same commands again. Reprocessing is idempotent: **Run it again** (`POST /process`) reports what it created, and a second run creates nothing (tested).
- **Owner:** QWELL's Executive Director approves every message. A backup owner is for QWELL to name.

## Without AI credits
Routing, suppression, per-purpose preferences, de-duplication, the queue, approvals and the duplicates export are all deterministic code and keep working. Claude only writes draft wording. With no key, or if a Claude draft breaks a rule, the agent uses a plain template that's labeled `template` in the history.

## What a person must decide
- Sponsorship terms, naming rights and pricing (Blue Lantern, PN12)
- Questions about member, patient or partner data (Petal Health, PN11)
- Every outgoing message: approve, edit or hold
- Replies the agent can't classify (fail closed to Needs your judgment)

## Guardrails enforced in code
- Opt-outs and do-not-contact suppression, including Cedar Studio's opt-out that the mock outbox won't enforce. Per-purpose preferences: paused appeals ≠ paused updates.
- Permissions checked before drafting and again right before approval, on freshly recomputed state.
- Drafts must name QWELL and include an opt-out line. Any number, link or attachment claim not in the evidence blocks approval. `[placeholders]` block approval.
- Prospect notes filtered by the scenario clock (the endpoint isn't).
- Gift de-duplication; capacity as evidence kinds, no wealth score.
- Drafts go to the mock outbox only. Synthetic data only.

## Dedupe scorer output
`python tools/export_duplicates.py` writes `exports/duplicates.csv`. It flags ActBlue `AB44484415` line 161 (same receipt listed twice) and BetterUnite `BU-6992618` (Darnell Collins's $20 gift, also ActBlue `AB64482470`). Then, from the starter pack:
```
$ python tools/score_dedupe.py exports/duplicates.csv
Gifts listed more than once: 2. Flagged exactly once: 2.
Flagged on every copy (the gift would vanish): 0.
Separate gifts wrongly flagged as duplicates: 0.
PASS
```

## Cost
Measured with real API calls (`app/measure_cost.py`, results in `app/data/cost_report.json`, 2026-12-15). One run routes the 7 planted businesses with the agent's rules, and Claude drafts for each draft-eligible relationship (Juniper on the event day). Routing, checks and everything else use no tokens.

| Model | Tokens per run (in / out) | Cost per run | Drafts passing the rules |
|---|---|---|---|
| Claude Haiku 5.5 | 592 / 654 | $0.00039 | 1 of 3 |
| Claude Sonnet 5.5 | 592 / 286 | $0.0040 | 1 of 3 |

At these rates, 1,000 drafts cost about $0.39 on Haiku 5.5 or $4.04 on Sonnet 5.5. We didn't find a stated monthly volume in the brief, so there's no monthly estimate here; multiply by QWELL's real volume. Prices are the first-party API rates as of 2026-11-03.

Drafts that broke a rule (Haiku left a `[placeholder]`; Sonnet mentioned an attachment) were caught by `validate_draft`. The pipeline then uses the template, so a bad draft never reaches the queue. The prompt needs tuning before Claude drafting is worth paying for.

## January success measures (align with QWELL)
Relevant replies · qualified conversations · suppressed duplicates · volunteer minutes per relationship advanced · preference violations (target zero) · director review workload. The 15–20 min/prospect figure is a planning estimate — do not present unverified savings as measured results.

## Export / handoff
- Duplicates: `exports/duplicates.csv` (`platform, platform_id, file_line`, plus what it duplicates and which rule).
- Relationships: **Export CSV / Export JSON** in the dashboard (`GET /export` on the agent service, `?format=csv` for CSV): one row per relationship with routing, reason, evidence sources, contact permissions, next action, owner and due date, all read from state.
- Data checks: `DATA_CHECKS.md` lists what was verified against the starter pack, and `app/tests/test_data_accuracy.py` re-checks it.

## Demo
Deployed link OR 2-minute screen recording: _link_. Submit via event Google Form by 8:00 (team name, track, repo link, demo link).
