# Architecture — services, data flow, decision boundaries
Example sketch: `assets/architecture.png` (mind dump, not locked). This file is the boundary agreement.

## Vision
An autonomous relationship stewardship system: researching, remembering, monitoring, recommending, preparing communications, escalating exceptions. The Executive Director retains authority over communications, commitments, and sensitive decisions.
Principles: every relationship remembered · every boundary respected · every recommendation explainable · every important decision human-owned.

## Layers
1. **People** — Executive Director (browser dashboard + text chat), team (Slack/GitHub)
2. **Frontend** — browser dashboard, 3 pages: home queue/scorecards → person detail → settings/outbox; all-relationships table as scale view (SCALE.md)
3. **Service layer** — business logic separate from UI/chat; functions listed in MCP_ROADMAP.md; consumes/produces CONTRACT.md decision objects
4. **Guardrails engine (deterministic code)** — opt-outs, preferences, dedupe, suppression, approval enforcement, sponsorship restrictions, claim/number validation, persistent state, escalation
5. **Claude (language only)** — understanding, evidence extraction, summarization, personalization, drafts, briefings, natural-language queries. Cannot authorize outreach or override policy; uncertainty fails closed to a person
6. **Data** — starter-pack mock API (synthetic only); lightweight persistence (SQLite where compatible); mock outbox; portable export

## Executive briefing (text)
Answers: what happened since last review · what was handled automatically · what needs attention · what is due next · what outreach was prevented and why. Grounded in decision objects + measured counts, with evidence.

## Out of scope tonight
Voice input/dictation/TTS/ElevenLabs/voice approval (removed) · full MCP server · live QWELL systems · sending real messages · native app.
