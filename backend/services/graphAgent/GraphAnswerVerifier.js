function extractJson(text) {
  const trimmed = String(text || "").trim();
  const fenced = trimmed.match(/```json\s*([\s\S]*?)```/i);
  const candidate = fenced?.[1] || trimmed;
  return JSON.parse(candidate);
}

// The verifier is another model call, so its response is treated as untrusted
// until it has been parsed and normalized into the narrow shape the frontend
// understands.
function normalizeStatus(status) {
  return ["approved", "revised", "unverified"].includes(status) ? status : "unverified";
}

function normalizeIssues(issues) {
  return Array.isArray(issues)
    ? issues.map(issue => String(issue).trim()).filter(Boolean).slice(0, 5)
    : [];
}

function normalizeConfidence(confidence) {
  const parsed = Number(confidence);
  if (!Number.isFinite(parsed)) {
    return 0;
  }

  return Math.min(1, Math.max(0, parsed));
}

export class GraphAnswerVerifier {
  constructor({ modelClient, model, logger = console }) {
    this.modelClient = modelClient;
    this.model = model;
    this.logger = logger;
  }

  /**
   * Ask the verifier to compare the draft against real graph evidence only.
   * The prompt explicitly forbids using world knowledge or model assumptions as
   * evidence for systems, protocols, causes, severity, owners, or status.
   */
  buildPrompt({ question, answer, graphData, toolTrace, aiExplanation }) {
    return [
      "You are a verifier for a read-only Neo4j dependency graph chatbot.",
      "Check whether the draft answer is fully grounded in the provided tool trace and graph data.",
      "The tool trace and graph data are the only source of graph truth.",
      "Flag invented systems, protocols, causes, severity, owners, operational status, or business impact.",
      "Preserve useful wording when it is grounded.",
      "If the draft is grounded, approve it.",
      "If unsupported claims exist, revise the answer so every claim is supported by the provided data.",
      "If you cannot verify because the inputs are malformed or insufficient, return unverified.",
      "Return JSON only in this exact shape:",
      "{ \"status\": \"approved|revised|unverified\", \"issues\": [\"...\"], \"correctedAnswer\": \"...\", \"confidence\": 0.0 }",
      "",
      `Question: ${question}`,
      `Draft answer: ${answer}`,
      `AI explanation: ${aiExplanation || ""}`,
      `Tool trace: ${JSON.stringify(toolTrace || [])}`,
      `Graph data: ${JSON.stringify(graphData ?? null)}`
    ].join("\n");
  }

  normalizeVerification(parsed, fallbackAnswer) {
    const status = normalizeStatus(parsed?.status);
    const correctedAnswer = String(parsed?.correctedAnswer || "").trim();

    return {
      status: status === "revised" && !correctedAnswer ? "unverified" : status,
      model: this.model,
      issues: normalizeIssues(parsed?.issues),
      correctedAnswer,
      confidence: normalizeConfidence(parsed?.confidence),
      originalAnswerChanged: Boolean(
        status === "revised" && correctedAnswer && correctedAnswer !== fallbackAnswer
      )
    };
  }

  /**
   * If hallucination risk is found, the verifier returns status "revised" plus
   * a grounded correctedAnswer. That corrected answer replaces the draft answer,
   * while the original verification details remain available in raw result JSON
   * and in the UI verification section.
   */
  applyToResult(agentResult, verification) {
    if (verification.status === "revised" && verification.correctedAnswer) {
      return {
        ...agentResult,
        answer: verification.correctedAnswer,
        verification
      };
    }

    return {
      ...agentResult,
      verification
    };
  }

  logOutcome(verification) {
    this.logger.log(
      [
        "[Verifier]",
        `status=${verification.status}`,
        `model=${verification.model}`,
        `issues=${verification.issues.length}`,
        `changed=${verification.originalAnswerChanged}`,
        `confidence=${verification.confidence}`
      ].join(" ")
    );
  }

  async verify({ question, answer, graphData, toolTrace, aiExplanation = "" }) {
    try {
      const text = await this.modelClient.generateText(
        this.buildPrompt({ question, answer, graphData, toolTrace, aiExplanation }),
        "graph answer verification"
      );
      const verification = this.normalizeVerification(extractJson(text), answer);
      this.logOutcome(verification);
      return verification;
    } catch (error) {
      const verification = {
        status: "unverified",
        model: this.model,
        issues: [error?.message || "Verifier failed."],
        correctedAnswer: "",
        confidence: 0,
        originalAnswerChanged: false
      };
      this.logOutcome(verification);
      return verification;
    }
  }
}
