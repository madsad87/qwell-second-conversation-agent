# Task list — check off in Slack as you go

## Setup (5:50–6:10)
- [ ] Team repo created from starter pack template; MIT LICENSE at root
- [ ] `python tools/check_data.py` passes; mock API running on 127.0.0.1:8787
- [ ] App scaffold runs locally; brand colors/type from `brand/BRAND.md`
- [ ] API key in `.env.local` (server-only), credits claimed to personal Console org
- [ ] SUBMISSION.md skeleton in repo, filled as we go — not at 7:55

## Minimum demo (6:10–6:45)
- [ ] Queue reads prospect notes; Juniper / Blue Lantern / Cedar routed correctly
- [ ] Every card shows exact quoted evidence + source + date
- [ ] Juniper draft reply in QWELL voice; edit + approve → POST /outbox `recorded_not_sent`
- [ ] Blue Lantern: needs-judgment card, original question attached, no draft
- [ ] Cedar: suppressed, opt-out recorded by system, no message generated
- [ ] Next action + owner + follow-up date on every card

## Alex second act (6:45–7:25)
- [ ] Platform exports ingested; duplicate Dec 1 gift recorded once
- [ ] Duplicates CSV export (`platform, platform_id, file_line`) → `tools/score_dedupe.py` output captured
- [ ] Capacity shown as evidence kinds, no score: past gifts / stated range / interest / unknown
- [ ] Clock advance: pause appeals → appeal blocked (409), program update allowed
- [ ] ED digest: progress, next action, needs-judgment list; tokens + cost per run shown

## Multimodal layer (only if above is solid)
- [ ] Chat: "Who needs me today?" answers from queue state
- [ ] Voice: browser push-to-talk + spoken brief; dictate an edit; approve by voice
- [ ] ElevenLabs TTS only if time and voice quality matters

## Ship (7:25–8:00)
- [ ] 7:40 feature freeze; fallback screen recording captured
- [ ] Demo rehearsed twice, timed under 3 minutes
- [ ] SUBMISSION.md complete: run/pause steps, monthly cost, human decisions, January measure, export
- [ ] Repo public, MIT, link submitted by 8:00
