import { describe, expect, it } from "vitest";
import { measure, latestEvidence } from "./measure";
import { dueWords, permissionWords, scenarioTime, dayDate, initials } from "./format";
import type { Decision } from "../types";

function d(partial: Partial<Decision>): Decision {
  return {
    relationship_id: "X",
    type: "business",
    name: "X",
    stage: "curious",
    routing: "ready_for_review",
    decision_reason: "",
    evidence: [],
    contact_permissions: {},
    next_action: null,
    owner: null,
    due_date: null,
    draft_eligible: false,
    approval_status: "none",
    audit_history: [],
    ...partial,
  };
}

describe("measure", () => {
  const decisions = [
    d({ relationship_id: "A", draft_eligible: true, due_date: "2026-12-18", evidence: [{ quote: "a", date: "2026-12-14", source_id: "PN14" }, { quote: "b", date: "2026-12-10", source_id: "PN10" }] }),
    d({ relationship_id: "B", draft_eligible: true, approval_status: "approved" }),
    d({ relationship_id: "C", routing: "needs_judgment" }),
    d({ relationship_id: "D", routing: "suppressed", due_date: "2026-12-15" }),
    d({ relationship_id: "E", routing: "scheduled_later", due_date: "2027-01-04" }),
  ];

  it("counts from the decision objects and the outbox, nothing typed in", () => {
    const m = measure(decisions, { items: [{}], suppressed: [{}, {}] });
    expect(m.relationships).toBe(5);
    expect(m.records).toBe(2);
    expect(m.drafts).toBe(2);
    expect(m.toApprove.map((x) => x.relationship_id)).toEqual(["A"]);
    expect(m.judgment).toHaveLength(1);
    expect(m.suppressed).toHaveLength(1);
    expect(m.approved).toBe(1);
    expect(m.outboxRecorded).toBe(1);
    expect(m.outboxRefused).toBe(2);
  });

  it("never picks a suppressed or approved relationship as due next", () => {
    expect(measure(decisions, null).dueNext?.relationship_id).toBe("A");
  });

  it("shows unknown outbox counts as null, not zero", () => {
    expect(measure(decisions, null).outboxRecorded).toBeNull();
  });

  it("orders evidence newest first", () => {
    expect(latestEvidence(decisions[0]).source_id).toBe("PN14");
  });
});

describe("format", () => {
  it("reads scenario times in their own offset", () => {
    expect(scenarioTime("2026-12-14T10:00:00-06:00")).toBe("Mon Dec 14, 10:00 am");
    expect(dayDate("2026-12-18")).toBe("Fri Dec 18");
  });

  it("words due dates relative to the scenario clock", () => {
    expect(dueWords("2026-12-18", "2026-12-14T10:00:00-06:00")).toBe("Due in 4 days");
    expect(dueWords("2026-12-14", "2026-12-14T10:00:00-06:00")).toBe("Due today");
    expect(dueWords("2026-12-12", "2026-12-14T10:00:00-06:00")).toBe("Overdue by 2 days");
    expect(dueWords("2027-03-01", "2026-12-14T10:00:00-06:00")).toBe("Back Mon Mar 1");
  });

  it("always gives a permission words, never a bare color", () => {
    expect(permissionWords("paused", "2026-12-08T07:50:00-06:00").text).toBe("Paused Dec 8");
    expect(permissionWords("no_record").text).toBe("No record — ask first");
    expect(permissionWords(undefined).text).toBe("No record — ask first");
  });

  it("makes initials", () => {
    expect(initials("Nopal & Bloom")).toBe("NB");
    expect(initials("Juniper Co-op")).toBe("JC");
  });
});
