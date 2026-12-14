# CLAUDE.md — universal instructions for every Claude Code session on this team

Read first: README.md · CONTRACT.md · ARCHITECTURE.md · TASKS.md · DESIGN.md · your role prompt in PROMPTS.md.

## Guardrails (non-negotiable)
- Synthetic data only. Never connect to live QWELL systems or contact real people/businesses.
- Drafts go to the mock outbox (`recorded_not_sent`). Nothing is ever sent.
- A person approves every outgoing message and every commitment. Claude never authorizes outreach.
- Honor opt-outs and per-purpose preferences exactly. Suppressed = no message generated.
- No wealth scoring, political or identity profiling. Capacity is evidence only.
- Never invent numbers, facts, names, or tax ID. Quote evidence with date + source.
- Never read `answer-keys/` — run the scorers.
- API keys in `.env.local` only; never commit, never `NEXT_PUBLIC_`.
- Uncertain cases fail closed: route to Needs your judgment.
- Reprocessing must be idempotent — no duplicate gifts, drafts, approvals, tasks.

## Scope
Minimum demo first (Juniper / Blue Lantern / Cedar), then Alex, then scale table (read-only) only if core is solid. **No voice features** — text chat + dashboard only. No full MCP server tonight (see MCP_ROADMAP.md). Feature freeze 7:40, submit 8:00.

## Working agreements
- Consume the CONTRACT.md decision object; do not invent parallel state.
- Stay in your OWNERSHIP.md lane; announce file claims in Slack #qwell-claude.
- Check your TASKS.md box and announce in Slack when done.
- Counts shown to judges are measured from app state, never hard-coded.
