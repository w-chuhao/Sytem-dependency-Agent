/**
 * Parses a verifier JSON response, allowing optional fenced JSON output.
 */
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

/**
 * Normalizes verifier issue text and limits the number surfaced to the UI.
 */
function normalizeIssues(issues) {
  if (!Array.isArray(issues)) {
    return [];
  }

  const normalizedIssues = [];

  for (const issue of issues) {
    const normalizedIssue = String(issue).trim();

    if (normalizedIssue) {
      normalizedIssues.push(normalizedIssue);
    }

    if (normalizedIssues.length === 5) {
      break;
    }
  }

  return normalizedIssues;
}

/**
 * Clamps verifier confidence into the 0 to 1 range.
 */
function normalizeConfidence(confidence) {
  const parsed = Number(confidence);
  if (!Number.isFinite(parsed)) {
    return 0;
  }

  return Math.min(1, Math.max(0, parsed));
}

export class GraphAnswerVerifier {
  /**
   * Stores the verifier model client and logger.
   */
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

  /**
   * Converts parsed verifier JSON into the stable verification response shape.
   */
  normalizeVerification(parsed, fallbackAnswer) {
    const status = normalizeStatus(parsed?.status);
    const correctedAnswer = String(parsed?.correctedAnswer || "").trim();
    let normalizedStatus = status;

    if (status === "revised" && !correctedAnswer) {
      normalizedStatus = "unverified";
    }

    return {
      status: normalizedStatus,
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
   * Builds a safe unverified result when the verifier call or parsing fails.
   */
  buildUnverifiedResult(error) {
    return {
      status: "unverified",
      model: this.model,
      issues: [error?.message || "Verifier failed."],
      correctedAnswer: "",
      confidence: 0,
      originalAnswerChanged: false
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

  /**
   * Logs compact verifier metadata for backend diagnostics.
   */
  logOutcome(verification) {
    const status = `status=${verification.status}`;
    const model = `model=${verification.model}`;
    const issues = `issues=${verification.issues.length}`;
    const changed = `changed=${verification.originalAnswerChanged}`;
    const confidence = `confidence=${verification.confidence}`;

    this.logger.log(`[Verifier] ${status} ${model} ${issues} ${changed} ${confidence}`);
  }

  /**
   * Runs the verifier prompt and normalizes its JSON response.
   */
  async runVerification(input) {
    const text = await this.modelClient.generateText(
      this.buildPrompt(input),
      "graph answer verification"
    );

    return this.normalizeVerification(extractJson(text), input.answer);
  }

  /**
   * Verifies one graph-agent answer and falls back to an unverified result on error.
   */
  async verify({ question, answer, graphData, toolTrace, aiExplanation = "" }) {
    try {
      const verification = await this.runVerification({
        question,
        answer,
        graphData,
        toolTrace,
        aiExplanation
      });
      this.logOutcome(verification);
      return verification;
    } catch (error) {
      const verification = this.buildUnverifiedResult(error);
      this.logOutcome(verification);
      return verification;
    }
  }
}
