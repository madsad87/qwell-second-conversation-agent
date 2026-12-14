# Scale view — how this grows past three cards

**Pitch line:** Cards for the ten who need her today. A table for the
hundreds who need her this year. Same memory underneath.

Real pack totals (verified in the starter data): 420 donors, 1,917 gifts,
14 prospect notes, 17 do-not-contact records.

## Two views, same data

1. **Today queue (home screen)** — only relationships needing a decision
   now: Ready to approve / Needs your judgment / Suppressed & why.
   The director's scarcest resource is attention, not information.
2. **All relationships (scale view)** — one filterable table over every
   donor and business. Filters match decisions, not demographics:
   needs action this week, ready to approve, needs judgment, appeals
   paused, opted out, partners awaiting reply, no contact in 90 days.
   Columns: name/type, stage, permissions, quoted evidence, next action
   + owner + date. Click a row → relationship scorecard.

## Bulk actions with a guardrail preview

The scalability unlock. Before any batch is approved, the preview splits
the audience: eligible for this purpose / excluded (paused, opted out,
do-not-contact) / duplicates merged. The director approves the batch and
its exclusions in one tap. Counts are computed from the data at runtime —
never typed into a slide or invented for a demo.

## Also in the production story (not tonight)

- Pipeline kanban for businesses: introduced → curious → terms →
  partner → renewing, stalled cards flagged by days since touch.
- Calendar layer: today's meetings matched to scorecards (meeting prep),
  follow-ups due. The table answers "who," the calendar answers "when."
- Saved views ("December follow-ups", "partners awaiting reply") and a
  density toggle: cards for the top 10, compact rows for the rest.

## Tonight's boundary

Stretch only, after the minimum demo (Juniper / Blue Lantern / Cedar) and
Alex are solid: a read-only All-relationships table over the 14 prospect
notes + donor list, with the filters above and row → scorecard. Bulk
preview is a pitch slide tonight, not a build item. Feature freeze 7:40
still holds.

## Guardrails that scale with it

- No wealth, political, or identity scoring at any size — evidence kinds
  only (past gifts, stated range, expressed interest, unknown).
- Permissions are per purpose at every row; opt-outs and pauses filter
  bulk actions automatically.
- Status is icon + words, never color alone; plain labels, no CRM jargon.
