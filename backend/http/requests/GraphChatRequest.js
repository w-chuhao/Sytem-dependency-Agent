export class GraphChatRequest {
  /**
   * Normalizes the graph chat question and optional conversation history.
   */
  constructor(body) {
    this.question = String(body?.question || "").trim();
    this.history = Array.isArray(body?.history) ? body.history : [];
  }

  /**
   * Checks whether the user submitted a non-empty question.
   */
  get isValid() {
    return Boolean(this.question);
  }
}
