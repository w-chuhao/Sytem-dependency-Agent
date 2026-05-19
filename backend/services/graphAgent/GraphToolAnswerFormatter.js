export class GraphToolAnswerFormatter {
  /**
   * Stores fallback follow-up suggestions for graph-agent answers.
   */
  constructor({ defaultFollowUps }) {
    this.defaultFollowUps = defaultFollowUps;
  }

  /**
   * Converts a model final-answer payload into the backend response shape.
   */
  formatFinalAnswer(finalAnswer, lastToolData, toolTrace, aiExplanation = "") {
    return {
      status: ["ok", "needs_clarification", "unsupported"].includes(finalAnswer?.status)
        ? finalAnswer.status
        : "ok",
      intent: "graphToolAgent",
      message: String(finalAnswer?.message || "Answered via read-only graph agent."),
      answer: String(finalAnswer?.answer || "").trim(),
      data: lastToolData,
      toolTrace,
      aiExplanation,
      followUpSuggestions: this.formatFollowUps(finalAnswer?.followUpSuggestions)
    };
  }

  /**
   * Normalizes model-proposed follow-up suggestions and limits the count.
   */
  formatFollowUps(followUpSuggestions) {
    return Array.isArray(followUpSuggestions) && followUpSuggestions.length > 0
      ? followUpSuggestions.map(item => String(item).trim()).filter(Boolean).slice(0, 3)
      : this.defaultFollowUps;
  }
}
