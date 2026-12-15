import { describe, expect, it } from "vitest";
import { processSummary } from "./OpsControls";

describe("run it again summary", () => {
  it("says no duplicates when nothing was created", () => {
    expect(processSummary({ drafts: 0, approvals: 0, tasks: 0, opt_outs: 0 })).toBe(
      "Ran it again. Nothing new was created: no duplicates.",
    );
  });
  it("lists what was created", () => {
    expect(processSummary({ drafts: 1, approvals: 0, tasks: 2, opt_outs: 1 })).toBe(
      "Ran it again. Created 1 draft, 2 tasks, 1 opt-out.",
    );
  });
});
