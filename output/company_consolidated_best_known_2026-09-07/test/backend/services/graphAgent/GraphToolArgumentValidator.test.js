import assert from "node:assert/strict";
import test from "node:test";
import { GraphToolArgumentValidator } from "../../../../backend/services/graphAgent/GraphToolArgumentValidator.js";
import { GraphToolExecutor } from "../../../../backend/services/graphAgent/GraphToolExecutor.js";

const validator = new GraphToolArgumentValidator();

test("validates and trims required string args", () => {
  const result = validator.validate(
    { name: "listAffectedSystems", args: { systemId: "string" } },
    { systemId: " AUTH-SVC " }
  );

  assert.equal(result.valid, true);
  assert.deepEqual(result.args, { systemId: "AUTH-SVC" });
  assert.deepEqual(result.issues, []);
});

test("rejects missing required string args", () => {
  const result = validator.validate(
    { name: "listAffectedSystems", args: { systemId: "string" } },
    {}
  );

  assert.equal(result.valid, false);
  assert.deepEqual(result.issues, ["listAffectedSystems.systemId must be a string."]);
});

test("rejects unexpected args", () => {
  const result = validator.validate(
    { name: "listSystems", args: {} },
    { systemId: "AUTH-SVC" }
  );

  assert.equal(result.valid, false);
  assert.deepEqual(result.issues, ["listSystems does not accept arg \"systemId\"."]);
});

test("rejects non-object args", () => {
  const result = validator.validate(
    { name: "getEdgesByProtocol", args: { protocol: "string" } },
    ["HTTPS"]
  );

  assert.equal(result.valid, false);
  assert.deepEqual(result.issues, ["getEdgesByProtocol args must be an object."]);
});

test("executor returns invalid tool args without running handler", async () => {
  let handlerRan = false;
  const registry = {
    get(toolName) {
      return toolName === "listAffectedSystems"
        ? { name: "listAffectedSystems", args: { systemId: "string" } }
        : null;
    }
  };
  const executor = new GraphToolExecutor({
    registry,
    handlers: new Map([
      ["listAffectedSystems", () => {
        handlerRan = true;
        return ["PAYMENTS-SVC"];
      }]
    ])
  });

  const result = await executor.execute("listAffectedSystems", {}, "What is affected?");

  assert.equal(handlerRan, false);
  assert.equal(result.status, "invalid_tool_args");
  assert.deepEqual(result.issues, ["listAffectedSystems.systemId must be a string."]);
});
