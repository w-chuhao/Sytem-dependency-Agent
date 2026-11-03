import { describe, expect, it } from "vitest";
import {
  assignClusterMembers,
  buildClusteredPositions,
  getHubNodeIds,
  separateOverlappingPositions
} from "./layout.js";

function graph(nodeIds: string[], edges: [string, string][]) {
  return {
    nodes: nodeIds.map(id => ({ id })),
    edges: edges.map(([from, to]) => ({ from, to }))
  };
}

describe("multi-hub graph layout", () => {
  it("uses the highest-degree system as the primary hub", () => {
    const data = graph(
      ["payments", "orders", "identity", "a", "b", "c", "d", "e", "f", "g"],
      [
        ["payments", "a"], ["payments", "b"], ["payments", "c"],
        ["orders", "d"], ["orders", "e"], ["orders", "f"],
        ["identity", "g"], ["identity", "payments"], ["identity", "orders"]
      ]
    );

    expect(getHubNodeIds(data)).toEqual(["orders", "payments", "identity"]);
    const positions = buildClusteredPositions(data);

    expect(positions.get("orders")).toEqual({ x: 0, y: 0 });
    expect(positions.get("payments")?.x).toBeGreaterThan(0);
    expect(positions.get("identity")?.x).toBeGreaterThan(0);
  });

  it("keeps multi-hub systems as one shared boundary node", () => {
    const data = graph(
      ["hub-a", "hub-b", "a1", "a2", "b1", "b2", "shared"],
      [
        ["hub-a", "a1"], ["hub-a", "a2"], ["hub-a", "shared"],
        ["hub-b", "b1"], ["hub-b", "b2"], ["hub-b", "shared"]
      ]
    );
    const assignment = assignClusterMembers(data, ["hub-a", "hub-b"]);

    expect(assignment.exclusiveMembers.get("hub-a")).toEqual(["a1", "a2"]);
    expect(assignment.sharedMembers.get("shared")).toEqual(["hub-a", "hub-b"]);
    const positions = buildClusteredPositions(data);
    expect(positions.get("shared")).toBeDefined();
    expect(positions.get("shared")?.x).toBeGreaterThan(0);
  });

  it("keeps unclustered systems visible", () => {
    const data = graph(
      ["hub", "a", "b", "c", "isolated"],
      [["hub", "a"], ["hub", "b"], ["hub", "c"]]
    );

    expect(assignClusterMembers(data, ["hub"]).unclusteredIds).toEqual(["isolated"]);
    expect(buildClusteredPositions(data).get("isolated")).toBeDefined();
  });

  it("separates preset positions by the required node buffer", () => {
    const positions = separateOverlappingPositions(new Map([
      ["first", { x: 0, y: 0 }],
      ["second", { x: 0, y: 0 }],
      ["third", { x: 20, y: 0 }]
    ]));
    const values = [...positions.values()];

    for (let left = 0; left < values.length; left += 1) {
      for (let right = left + 1; right < values.length; right += 1) {
        expect(Math.hypot(values[right].x - values[left].x, values[right].y - values[left].y))
          .toBeGreaterThanOrEqual(141.9);
      }
    }
  });
});
