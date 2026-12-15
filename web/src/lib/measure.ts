// Counts shown to the director, measured from app state at render time. Never typed in.
import type { Decision, OutboxListing } from "../types";

export interface Measures {
  relationships: number;
  records: number;
  drafts: number;
  toApprove: Decision[];
  judgment: Decision[];
  scheduled: Decision[];
  suppressed: Decision[];
  approved: number;
  held: number;
  outboxRecorded: number | null;
  outboxRefused: number | null;
  dueNext: Decision | null;
}

export function measure(decisions: Decision[], outbox: OutboxListing | null): Measures {
  const by = (r: Decision["routing"]) => decisions.filter((d) => d.routing === r);
  const open = (d: Decision) => d.approval_status !== "approved";
  const dueNext =
    decisions
      .filter((d) => d.due_date && d.routing !== "suppressed" && open(d))
      .sort((a, b) => a.due_date!.localeCompare(b.due_date!))[0] ?? null;
  return {
    relationships: decisions.length,
    records: decisions.reduce((n, d) => n + (d.evidence?.length ?? 0), 0),
    drafts: decisions.filter((d) => d.draft_eligible).length,
    toApprove: by("ready_for_review").filter((d) => d.approval_status !== "approved" && d.approval_status !== "held"),
    judgment: by("needs_judgment"),
    scheduled: by("scheduled_later"),
    suppressed: by("suppressed"),
    approved: decisions.filter((d) => d.approval_status === "approved").length,
    held: decisions.filter((d) => d.approval_status === "held").length,
    outboxRecorded: outbox ? outbox.items.length : null,
    outboxRefused: outbox ? outbox.suppressed.length : null,
    dueNext,
  };
}

/** Most recent evidence first. */
export function latestEvidence(d: Decision) {
  return [...(d.evidence ?? [])].sort((a, b) => (b.at ?? b.date).localeCompare(a.at ?? a.date))[0];
}
