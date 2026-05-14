export class GraphToolAnswerFormatter {
  constructor({ defaultFollowUps }) {
    this.defaultFollowUps = defaultFollowUps;
  }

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

  formatFollowUps(followUpSuggestions) {
    return Array.isArray(followUpSuggestions) && followUpSuggestions.length > 0
      ? followUpSuggestions.map(item => String(item).trim()).filter(Boolean).slice(0, 3)
      : this.defaultFollowUps;
  }
}
