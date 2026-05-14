export class GraphChatRequest {
  constructor(body) {
    this.question = String(body?.question || "").trim();
    this.history = Array.isArray(body?.history) ? body.history : [];
  }

  get isValid() {
    return Boolean(this.question);
  }
}
