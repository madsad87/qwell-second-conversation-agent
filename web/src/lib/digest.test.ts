import { describe, expect, it } from "vitest";
import { digest } from "./digest";
import type { Decision } from "../types";

const d = (id: string, name: string, routing: Decision["routing"], extra: Partial<Decision> = {}): Decision => ({
  relationship_id: id, type: "business", name, stage: "curious", routing, decision_reason: "", evidence: [],
  contact_permissions: {}, next_action: null, owner: null, due_date: null, draft_eligible: false,
  approval_status: "none", audit_history: [], ...extra,
});

describe("director digest", () => {
  it("reads the morning from the decisions", () => {
    const lines = digest([
      d("BX01", "Juniper Co-op", "ready_for_review", { next_action: "Send the overview", due_date: "2026-12-18" }),
      d("BX02", "Blue Lantern", "needs_judgment"),
      d("BX03", "Cedar Studio", "suppressed"),
    ]);
    expect(lines[0]).toBe("One draft is ready for you to approve: Juniper Co-op.");
    expect(lines[1]).toBe("One conversation needs your call: Blue Lantern.");
    expect(lines[2]).toMatch(/^Next due: Send the overview for Juniper Co-op, /);
    expect(lines[3]).toBe("Cedar Studio is protected by an opt-out or the do-not-contact list, so no message was written.");
  });
  it("says so when nothing is waiting", () => {
    expect(digest([])).toEqual(["No drafts are waiting for you."]);
  });
});
