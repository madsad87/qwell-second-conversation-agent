# MCP roadmap — future integration, not tonight's build

Goal: a director eventually queries QWELL's relationship system from their preferred AI assistant via Model Context Protocol. **Do not build a full MCP server during the hackathon** unless all core requirements are complete. Tonight we build the clean service layer those tools will wrap.

## Service functions (future MCP tools)
`get_director_briefing` · `list_pending_decisions` · `get_relationship` · `get_relationship_history` · `get_supporting_evidence` · `list_upcoming_followups` · `explain_suppression` · `get_contact_permissions` · `create_draft` · `update_draft` · `export_relationships` · `get_operational_metrics`

## Rules for any future MCP access
- Read-only by default; scoped authorization per tool
- Same deterministic guardrails as the dashboard — no bypass of approval, suppression, contact preferences, or privacy controls
- External agents can prepare and explain; only a person approves outreach or commitments
- Every tool returns evidence (exact quotes, dates, sources) with its answer

## Tonight's implication
Business logic lives in a service layer separate from frontend and text chat. Both consume the same canonical relationship decision object (see CONTRACT.md), so wrapping it as MCP tools later is an adapter, not a rewrite.
