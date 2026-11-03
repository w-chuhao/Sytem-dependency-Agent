import assert from "node:assert/strict";
import test from "node:test";
import { buildChatGraphAction } from "../../../frontend/src/graph/chatGraphAction.js";

test("affected-system tool result maps to impact analysis", () => {
  const action = buildChatGraphAction({
    data: ["PAYMENTS-SVC"],
    toolTrace: [
      {
        tool: "listAffectedSystems",
        args: { systemId: "AUTH-SVC" },
        result: { kind: "array", count: 1, sample: ["PAYMENTS-SVC"] }
      }
    ]
  });

  assert.deepEqual(action, {
    type: "impact-analysis",
    selected: "AUTH-SVC",
    systemQuery: "AUTH-SVC",
    fit: "selected"
  });
});

test("downstream graph result maps to impact analysis with graph nodes", () => {
  const action = buildChatGraphAction({
    data: {
      nodes: [{ id: "AUTH-SVC" }, { id: "PAYMENTS-SVC" }],
      edges: [{ from: "AUTH-SVC", to: "PAYMENTS-SVC" }]
    },
    toolTrace: [
      {
        tool: "getDownstreamGraph",
        args: { systemId: "AUTH-SVC" },
        result: { kind: "graph", nodeCount: 2 }
      }
    ]
  });

  assert.deepEqual(action, {
    type: "impact-analysis",
    selected: "AUTH-SVC",
    systemQuery: "AUTH-SVC",
    fit: "nodes",
    nodeIds: ["AUTH-SVC", "PAYMENTS-SVC"]
  });
});

test("root-cause result maps to root-cause analysis", () => {
  const action = buildChatGraphAction({
    data: [{ systemId: "AUTH-SVC", minHops: 1 }],
    toolTrace: [
      {
        tool: "listRootCauses",
        args: { systemId: "PAYMENTS-SVC" },
        result: { kind: "array", count: 1 }
      }
    ]
  });

  assert.deepEqual(action, {
    type: "root-cause-analysis",
    selected: "PAYMENTS-SVC",
    systemQuery: "PAYMENTS-SVC",
    fit: "nodes",
    nodeIds: ["PAYMENTS-SVC", "AUTH-SVC"]
  });
});

test("system lookup result maps to selected system", () => {
  const action = buildChatGraphAction({
    data: { systemId: "AUTH-SVC", properties: {} },
    toolTrace: [
      {
        tool: "getSystemById",
        args: { systemId: "AUTH-SVC" },
        result: { systemId: "AUTH-SVC" }
      }
    ]
  });

  assert.deepEqual(action, {
    type: "select-system",
    selected: "AUTH-SVC",
    systemQuery: "AUTH-SVC",
    fit: "selected"
  });
});

test("systems-by-type result maps to type query", () => {
  const action = buildChatGraphAction({
    data: ["AUTH-SVC", "PAYMENTS-SVC"],
    toolTrace: [
      {
        tool: "getSystemsByType",
        args: { systemType: "Internal" },
        result: { kind: "array", count: 2 }
      }
    ]
  });

  assert.deepEqual(action, {
    type: "systems-by-type",
    systemTypeQuery: "Internal",
    fit: "nodes",
    nodeIds: ["AUTH-SVC", "PAYMENTS-SVC"]
  });
});

test("protocol result maps to protocol query", () => {
  const action = buildChatGraphAction({
    data: [
      { fromSystem: "AUTH-SVC", toSystem: "PAYMENTS-SVC", protocol: "HTTPS" }
    ],
    toolTrace: [
      {
        tool: "getEdgesByProtocol",
        args: { protocol: "HTTPS" },
        result: { kind: "array", count: 1 }
      }
    ]
  });

  assert.deepEqual(action, {
    type: "edges-by-protocol",
    protocolQuery: "HTTPS",
    fit: "nodes",
    nodeIds: ["AUTH-SVC", "PAYMENTS-SVC"]
  });
});

test("empty or unsupported tool traces return no action", () => {
  assert.equal(buildChatGraphAction({ toolTrace: [] }), null);
  assert.equal(
    buildChatGraphAction({
      toolTrace: [{ tool: "listSystems", args: {}, result: { kind: "array", count: 2 } }]
    }),
    null
  );
});

test("invalid tool arg results are ignored", () => {
  const action = buildChatGraphAction({
    toolTrace: [
      {
        tool: "listAffectedSystems",
        args: {},
        result: { status: "invalid_tool_args" }
      }
    ]
  });

  assert.equal(action, null);
});
