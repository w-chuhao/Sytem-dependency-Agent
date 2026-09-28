import assert from "node:assert/strict";
import test from "node:test";
import { GraphChatRequest } from "../../../../backend/http/requests/GraphChatRequest.js";

test("GraphChatRequest trims a valid question and preserves array history", () => {
  const history = [{ role: "user", message: "List systems." }];
  const request = new GraphChatRequest({
    question: "  What systems are affected by AUTH-SVC?  ",
    history
  });

  assert.equal(request.question, "What systems are affected by AUTH-SVC?");
  assert.equal(request.history, history);
  assert.equal(request.isValid, true);
});

test("GraphChatRequest rejects blank questions", () => {
  const request = new GraphChatRequest({
    question: "   ",
    history: [{ role: "user", message: "ignored" }]
  });

  assert.equal(request.question, "");
  assert.equal(request.isValid, false);
});

test("GraphChatRequest normalizes non-array history to an empty array", () => {
  const request = new GraphChatRequest({
    question: "List systems.",
    history: "not an array"
  });

  assert.deepEqual(request.history, []);
  assert.equal(request.isValid, true);
});
