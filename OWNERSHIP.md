# Ownership — who owns what, to minimize merge conflicts

| Role | Person | Owns (files/areas) | Does not touch without asking |
|---|---|---|---|
| 🧠 Agent lead / backend | Madison | service layer, guardrails engine, routing, Claude prompts, API routes | frontend components |
| 🎨 Front-end builder | _open_ | dashboard pages, queue/scorecard/table components, chat panel UI | guardrail logic, prompts |
| ✏️ Designer / UX + story | Vanessa | copy, tone QA, demo script, pitch, SUBMISSION narrative | code |
| 📚 Data / QWELL liaison | _open_ | evidence verification, seed cases, accuracy checks, planted-case list | routing rules |
| 🔧 Integrations / QA / demo | _open_ | mock API run, tests, dedupe scorer, metrics counts, recording, submission | product copy |

Shared, change by agreement in Slack: CONTRACT.md (decision object), CLAUDE.md, TASKS.md checkboxes, README.
Claim a file in #qwell-claude before editing it. Small commits, push often, pull before you start.
