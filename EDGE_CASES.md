# Starter-pack edge cases — verify, don't assume
Check each against the synthetic data. 📚 owns verification; 🧠 owns enforcement in code.

| Case | Expected behavior |
|---|---|
| Juniper Co-op PN10+PN14 | Draft reply; deadline Fri Dec 18; attachment only if created + verified |
| Blue Lantern PN12 | Exclusive naming = human decision; no draft generated |
| Cedar Studio PN07 | Opt-out persisted locally — mock outbox will not enforce it |
| Nopal & Bloom PN04 | Do-not-contact overrides volunteer retry suggestion |
| Birch Coffee PN05 | Temporary absence → Scheduled for later (back Jan 4) |
| Fig Florist PN13 | Schedule March follow-up; not an opt-out |
| Petal Health PN11 | Patient-privacy question → escalate to human |
| D0060 | Cross-platform duplicate donation → recorded once |
| D0062 | $1,000 memorial gift ≠ wealth; capacity stays evidence-based |
| D0138 | Unsubscribe overrides earlier stated giving interest |
| DR028 | Pausing monthly gift ≠ pausing appeals — distinct actions |
| PU08 | Verified outcome available Dec 16 — usable only from then |
| PU09 | Unsupported draft claim ("18% less lonely") excluded |
| Alex survey | Never link anonymous survey responses to relationship records |

## Enforcement rules
- Check permissions **before drafting** and **again immediately before approval**.
- Do not rely on the mock API for policy: its duplicate detection may warn yet still record; `direct_reply` needs `related_id` and enforces preferences differently.
- Filter prospect notes against the scenario clock — the endpoint is not clock-filtered.
- Never claim an attachment exists unless created and verified.
- Reprocessing identical data creates no duplicate messages, gifts, approvals, or tasks (idempotency demo).
