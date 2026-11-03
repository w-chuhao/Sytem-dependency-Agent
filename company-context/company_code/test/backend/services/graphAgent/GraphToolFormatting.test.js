import assert from "node:assert/strict";
import test from "node:test";
import { GraphToolAnswerFormatter } from "../../../../backend/services/graphAgent/GraphToolAnswerFormatter.js";
import { GraphToolResultSummarizer } from "../../../../backend/services/graphAgent/GraphToolResultSummarizer.js";

test("summarizer caps large arrays to a five item sample", () => {
  const summarizer = new GraphToolResultSummarizer();
  const summary = summarizer.summarize(["A", "B", "C", "D", "E", "F"]);

  assert.deepEqual(summary, {
    kind: "array",
    count: 6,
    sample: ["A", "B", "C", "D", "E"]
  });
});

test("summarizer reports graph result sizes and samples", () => {
  const summarizer = new GraphToolResultSummarizer();
  const summary = summarizer.summarize({
    nodes: [{ id: "A" }, { id: "B" }],
    edges: [{ from: "A", to: "B" }]
  });

  assert.equal(summary.kind, "graph");
  assert.equal(summary.nodeCount, 2);
  assert.equal(summary.edgeCount, 1);
  assert.deepEqual(summary.nodeSample, [{ id: "A" }, { id: "B" }]);
  assert.deepEqual(summary.edgeSample, [{ from: "A", to: "B" }]);
});

test("formatter normalizes invalid final answer status and follow-ups", () => {
  const formatter = new GraphToolAnswerFormatter({
    defaultFollowUps: ["List systems."]
  });

  const result = formatter.formatFinalAnswer(
    {
      status: "made_up",
      message: "",
      answer: "  AUTH-SVC affects PAYMENTS-SVC.  ",
      followUpSuggestions: [" A ", "", " B ", " C ", " D "]
    },
    ["PAYMENTS-SVC"],
    [{ tool: "listAffectedSystems" }]
  );

  assert.equal(result.status, "ok");
  assert.equal(result.intent, "graphToolAgent");
  assert.equal(result.message, "Answered via read-only graph agent.");
  assert.equal(result.answer, "AUTH-SVC affects PAYMENTS-SVC.");
  assert.deepEqual(result.followUpSuggestions, ["A", "B", "C"]);
});

test("formatter uses default follow-ups when model returns none", () => {
  const formatter = new GraphToolAnswerFormatter({
    defaultFollowUps: ["List systems."]
  });

  const result = formatter.formatFinalAnswer({}, null, []);

  assert.deepEqual(result.followUpSuggestions, ["List systems."]);
});
