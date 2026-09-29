import { describe, expect, it } from "vitest";
import { getNodeStatus } from "./status.js";

const emptySet = new Set<string>();

function statusFor(
  id: string,
  overrides: Partial<Parameters<typeof getNodeStatus>[0]> = {}
) {
  return getNodeStatus({
    id,
    selected: "failed-system",
    queryMode: "impact-analysis",
    affectedSet: new Set(["dependent-system"]),
    protocolNodeSet: emptySet,
    typedSystemSet: emptySet,
    rootCauseSet: emptySet,
    ...overrides
  });
}

describe("getNodeStatus", () => {
  it("marks the failed system as down instead of affected", () => {
    expect(statusFor("failed-system")).toBe("down");
  });

  it("keeps downstream systems in the affected state", () => {
    expect(statusFor("dependent-system")).toBe("affected");
  });

  it("marks the investigated system as down during root-cause analysis", () => {
    expect(statusFor("failed-system", { queryMode: "root-cause-analysis" })).toBe("down");
    expect(
      statusFor("upstream-system", {
        queryMode: "root-cause-analysis",
        rootCauseSet: new Set(["upstream-system"])
      })
    ).toBe("affected");
  });
});
