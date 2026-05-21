import assert from "node:assert/strict";
import test from "node:test";
import { GraphToolExecutor } from "../../../../backend/services/graphAgent/GraphToolExecutor.js";

/**
 * Builds a small registry lookup around graph tool specs for executor tests.
 */
function createRegistry(specs) {
  const byName = new Map(specs.map(spec => [spec.name, spec]));
  return {
    get(toolName) {
      return byName.get(toolName) || null;
    }
  };
}

test("executor passes normalized args and question to handler", async () => {
  let receivedArgs = null;
  let receivedQuestion = null;
  const executor = new GraphToolExecutor({
    registry: createRegistry([
      { name: "getSystemById", args: { systemId: "string" } }
    ]),
    handlers: new Map([
      ["getSystemById", (args, question) => {
        receivedArgs = args;
        receivedQuestion = question;
        return { systemId: args.systemId };
      }]
    ])
  });

  const result = await executor.execute(
    "getSystemById",
    { systemId: " AUTH-SVC " },
    "Show AUTH-SVC."
  );

  assert.deepEqual(receivedArgs, { systemId: "AUTH-SVC" });
  assert.equal(receivedQuestion, "Show AUTH-SVC.");
  assert.deepEqual(result, { systemId: "AUTH-SVC" });
});

test("executor throws for unsupported tools", async () => {
  const executor = new GraphToolExecutor({
    registry: createRegistry([]),
    handlers: new Map()
  });

  await assert.rejects(
    () => executor.execute("deleteEverything", {}, "Delete graph."),
    error => {
      assert.equal(error.status, 400);
      assert.equal(error.message, "Unsupported graph agent tool: deleteEverything");
      return true;
    }
  );
});
