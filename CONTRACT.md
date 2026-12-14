# Shared contract — one decision object everywhere

Frontend, text chat, and future MCP tools consume the **same** canonical relationship decision object. No surface invents its own state.

```json
{
  "relationship_id": "BX01",
  "type": "business | donor | volunteer | person",
  "name": "Juniper Co-op",
  "stage": "introduced | curious | terms | partner | stewarding | lapsed | suppressed",
  "routing": "ready_for_review | needs_judgment | scheduled_later | suppressed",
  "decision_reason": "Asked for sponsorship overview by Friday",
  "evidence": [{ "quote": "exact words", "date": "2026-12-14", "source_id": "PN14" }],
  "contact_permissions": { "fundraising_appeals": "opted_in|paused|opted_out|no_record",
                            "program_updates": "...", "volunteer_asks": "...", "event_invites": "..." },
  "next_action": "Send one-page sponsorship overview",
  "owner": "Executive Director",
  "due_date": "2026-12-18",
  "draft_eligible": true,
  "approval_status": "none | draft | approved | held",
  "audit_history": [{ "at": "ISO time", "event": "routed|drafted|approved|suppressed", "by": "system|person" }]
}
```

## Routing states (exactly four)
1. **Ready for review** — draft prepared, human approves/edits/holds
2. **Needs your judgment** — terms, money, press, research, uncertainty (fail closed)
3. **Scheduled for later** — check back March, out of office, future follow-up date
4. **Suppressed** — opt-out / do-not-contact / paused purpose; no message generated

Plus a **Completed automatically** feed: measured counts from app state only — records processed, relationships researched, duplicates prevented, preferences reconciled, outreach suppressed, drafts prepared, decisions needing a human. Never hard-code counts.

## Data sources (mock API, 127.0.0.1:8787)
`/fundraising/prospect-notes` · `/story/alex/profile` · `/contact-preferences` · `/fundraising/platform-exports/{actblue|betterunite}` · `/fundraising/public-sources/{id}` · `/clock` + `POST /clock/advance` · `POST /outbox` → `recorded_not_sent`, 409 on paused/opted-out.

## Idempotency
Reprocessing identical data must not create duplicate messages, gifts, approvals, or tasks. Key records by source ID; check before write.
