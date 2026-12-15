import { describe, expect, it } from "vitest";
import { filterRelationships } from "./AllRelationships";
import type { Decision } from "../types";

const base = {
  type: "business" as const, stage: "curious", decision_reason: "", owner: "Clayton", draft_eligible: false,
  approval_status: "none" as const, audit_history: [],
};
const now = "2026-12-14T10:00:00-06:00";
const rows: Decision[] = [
  { ...base, relationship_id: "A", name: "Juniper Co-op", routing: "ready_for_review", next_action: "Send overview",
    due_date: "2026-12-18", contact_permissions: {}, evidence: [{ quote: "q", date: "2026-12-10", source_id: "PN01" }] },
  { ...base, relationship_id: "B", name: "Cedar Studio", routing: "suppressed", next_action: null, due_date: null,
    contact_permissions: { fundraising_appeals: "opted_out" }, evidence: [{ quote: "q", date: "2026-08-01", source_id: "PN02" }] },
  { ...base, relationship_id: "C", name: "Alex Reyes", routing: "needs_judgment", next_action: "Decide", due_date: "2027-01-12",
    contact_permissions: { fundraising_appeals: "paused" }, evidence: [{ quote: "q", date: "2026-12-08", source_id: "DR01" }] },
];

describe("all-relationships filters", () => {
  it("counts each filter from the decisions", () => {
    expect(filterRelationships(rows, "all", "", now)).toHaveLength(3);
    expect(filterRelationships(rows, "this_week", "", now).map((d) => d.name)).toEqual(["Juniper Co-op"]);
    expect(filterRelationships(rows, "ready", "", now).map((d) => d.name)).toEqual(["Juniper Co-op"]);
    expect(filterRelationships(rows, "judgment", "", now).map((d) => d.name)).toEqual(["Alex Reyes"]);
    expect(filterRelationships(rows, "paused", "", now).map((d) => d.name)).toEqual(["Alex Reyes"]);
    expect(filterRelationships(rows, "opted_out", "", now).map((d) => d.name)).toEqual(["Cedar Studio"]);
    expect(filterRelationships(rows, "quiet", "", now).map((d) => d.name)).toEqual(["Cedar Studio"]);
  });
  it("searches names and next actions", () => {
    expect(filterRelationships(rows, "all", "overview", now).map((d) => d.name)).toEqual(["Juniper Co-op"]);
    expect(filterRelationships(rows, "all", "alex", now).map((d) => d.name)).toEqual(["Alex Reyes"]);
  });
});
