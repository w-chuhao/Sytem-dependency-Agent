import assert from "node:assert/strict";
import test from "node:test";
import { GraphAnswerVerifier } from "../../../../backend/services/graphAgent/GraphAnswerVerifier.js";

/**
 * Builds a verifier with a stubbed model client response or failure.
 */
function createVerifier(responseOrError) {
  return new GraphAnswerVerifier({
    model: "gemini-2.5-flash-lite",
    modelClient: {
      async generateText() {
        if (responseOrError instanceof Error) {
          throw responseOrError;
        }

        return responseOrError;
      }
    }
  });
}

test("approved verifier leaves answer unchanged", async () => {
  const verifier = createVerifier(JSON.stringify({
    status: "approved",
    issues: [],
    correctedAnswer: "",
    confidence: 0.93
  }));

  const verification = await verifier.verify({
    question: "What systems are affected by AUTH-SVC?",
    answer: "AUTH-SVC affects PAYMENTS-SVC.",
    graphData: ["PAYMENTS-SVC"],
    toolTrace: [{ tool: "listAffectedSystems", result: ["PAYMENTS-SVC"] }]
  });

  assert.equal(verification.status, "approved");
  assert.equal(verification.correctedAnswer, "");
  assert.equal(verification.originalAnswerChanged, false);
});

test("revised verifier exposes corrected answer", async () => {
  const verifier = createVerifier(JSON.stringify({
    status: "revised",
    issues: ["Invented severity."],
    correctedAnswer: "AUTH-SVC affects PAYMENTS-SVC.",
    confidence: 0.87
  }));

  const verification = await verifier.verify({
    question: "What systems are affected by AUTH-SVC?",
    answer: "AUTH-SVC critically affects PAYMENTS-SVC.",
    graphData: ["PAYMENTS-SVC"],
    toolTrace: [{ tool: "listAffectedSystems", result: ["PAYMENTS-SVC"] }]
  });

  assert.equal(verification.status, "revised");
  assert.equal(verification.correctedAnswer, "AUTH-SVC affects PAYMENTS-SVC.");
  assert.deepEqual(verification.issues, ["Invented severity."]);
  assert.equal(verification.originalAnswerChanged, true);
});

test("revised verifier replaces answer when applied to graph result", async () => {
  const verifier = createVerifier(JSON.stringify({
    status: "revised",
    issues: ["Unsupported status claim."],
    correctedAnswer: "AUTH-SVC affects PAYMENTS-SVC.",
    confidence: 0.82
  }));
  const result = {
    answer: "AUTH-SVC is down and critically affects PAYMENTS-SVC.",
    data: ["PAYMENTS-SVC"],
    toolTrace: [{ tool: "listAffectedSystems", result: ["PAYMENTS-SVC"] }]
  };
  const verification = await verifier.verify({
    question: "What is affected by AUTH-SVC?",
    answer: result.answer,
    graphData: result.data,
    toolTrace: result.toolTrace
  });

  const applied = verifier.applyToResult(result, verification);

  assert.equal(applied.answer, "AUTH-SVC affects PAYMENTS-SVC.");
  assert.equal(applied.verification.status, "revised");
});

test("approved verifier keeps original answer when applied to graph result", async () => {
  const verifier = createVerifier(JSON.stringify({
    status: "approved",
    issues: [],
    correctedAnswer: "",
    confidence: 0.91
  }));
  const result = {
    answer: "AUTH-SVC affects PAYMENTS-SVC.",
    data: ["PAYMENTS-SVC"],
    toolTrace: [{ tool: "listAffectedSystems", result: ["PAYMENTS-SVC"] }]
  };
  const verification = await verifier.verify({
    question: "What is affected by AUTH-SVC?",
    answer: result.answer,
    graphData: result.data,
    toolTrace: result.toolTrace
  });

  const applied = verifier.applyToResult(result, verification);

  assert.equal(applied.answer, result.answer);
  assert.equal(applied.verification.status, "approved");
});

test("malformed verifier output becomes unverified", async () => {
  const verifier = createVerifier("not json");
  const verification = await verifier.verify({
    question: "List systems.",
    answer: "No answer.",
    graphData: [],
    toolTrace: []
  });

  assert.equal(verification.status, "unverified");
  assert.equal(verification.correctedAnswer, "");
  assert.equal(verification.confidence, 0);
  assert.equal(verification.originalAnswerChanged, false);
});

test("verifier failure does not throw", async () => {
  const verifier = createVerifier(new Error("network unavailable"));
  const verification = await verifier.verify({
    question: "List systems.",
    answer: "No answer.",
    graphData: [],
    toolTrace: []
  });

  assert.equal(verification.status, "unverified");
  assert.deepEqual(verification.issues, ["network unavailable"]);
});
