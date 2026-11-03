import assert from "node:assert/strict";
import test, { before } from "node:test";

let GraphChatController;

before(async () => {
  process.env.NEO4J_URI ||= "bolt://localhost:7687";
  process.env.NEO4J_USER ||= "neo4j";
  process.env.NEO4J_PASSWORD ||= "password";
  ({ GraphChatController } = await import("../../../backend/controllers/GraphChatController.js"));
});

/**
 * Builds a minimal Express-like response object for controller assertions.
 */
function createResponse() {
  return {
    statusCode: 200,
    payload: null,
    status(code) {
      this.statusCode = code;
      return this;
    },
    json(payload) {
      this.payload = payload;
      return this;
    }
  };
}

test("queryGraph rejects blank questions before calling answerGraph", async () => {
  let called = false;
  const controller = new GraphChatController({
    answerGraph: async () => {
      called = true;
      return {};
    }
  });
  const res = createResponse();

  await controller.queryGraph({ body: { question: " " } }, res);

  assert.equal(called, false);
  assert.equal(res.statusCode, 400);
  assert.deepEqual(res.payload, { error: "question is required." });
});

test("queryGraph passes normalized question and history to injected answerGraph", async () => {
  const history = [{ role: "user", message: "List systems." }];
  let receivedQuestion = null;
  let receivedHistory = null;
  const controller = new GraphChatController({
    answerGraph: async (question, requestHistory) => {
      receivedQuestion = question;
      receivedHistory = requestHistory;
      return { status: "ok", answer: "Done." };
    }
  });
  const res = createResponse();

  await controller.queryGraph(
    { body: { question: "  Show AUTH-SVC.  ", history } },
    res
  );

  assert.equal(receivedQuestion, "Show AUTH-SVC.");
  assert.equal(receivedHistory, history);
  assert.equal(res.statusCode, 200);
  assert.deepEqual(res.payload, { status: "ok", answer: "Done." });
});
