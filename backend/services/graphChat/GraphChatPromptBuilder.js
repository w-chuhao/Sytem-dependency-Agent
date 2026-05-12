// Keep prompt construction in one small class so the main chat service can
// focus on orchestration instead of string assembly.
export class GraphChatPromptBuilder {
  serializeHistory(history) {
    return history.length > 0
      ? JSON.stringify(
          history.map(turn => ({
            role: turn.role,
            message: turn.message,
            answer: turn.answer,
            intent: turn.intent,
            params: turn.params
          }))
        )
      : "[]";
  }

  /**
   * Build a conversational fallback prompt for requests that should not become
   * database queries.
   *
   * This is used for product/help responses such as disabled delete operations.
   * It lets the chatbot answer naturally while keeping the database boundary
   * closed: no Cypher is generated and no graph service function is called.
   *
   * @param {string} question
   * @param {{ role?: string, message?: string, answer?: string, intent?: string, params?: object }[]} history
   * @param {{ reason: string, policy: string, alternatives?: string[] }} context
   * @returns {string}
   */
  buildProductFallbackPrompt(question, history, context) {
    return [
      "You are the chatbot for a system dependency viewer project.",
      "Answer the user's request conversationally and directly.",
      "Do not claim you changed the database.",
      "Do not generate Cypher.",
      "If the backend could not safely run a query, say that plainly without inventing graph facts.",
      "Keep the answer concise and useful.",
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`,
      `Backend decision: ${context.reason}`,
      `Product policy: ${context.policy}`,
      `Safe alternatives: ${JSON.stringify(context.alternatives || [])}`,
      "",
      "Return plain text only."
    ].join("\n");
  }

  /**
   * Build the prompt for the read-only graph tool agent.
   *
   * The agent never receives direct database access. It can only ask for one of
   * the declared tools, then decide whether to call another tool or return a
   * final answer. This keeps the model flexible on language while preserving a
   * narrow backend execution surface.
   *
   * @param {string} question
   * @param {{ role?: string, message?: string, answer?: string, intent?: string, params?: object }[]} history
   * @param {{ tools: object[], toolTrace: object[], maxSteps: number }} context
   * @returns {string}
   */
  buildToolAgentPrompt(question, history, context) {
    return [
      "You are a read-only graph agent for a Neo4j dependency viewer.",
      "Use the provided tools to answer graph questions safely.",
      "Never invent tool results.",
      "Never claim a write/delete happened, because no write tools exist.",
      "If the request is blocked or unsupported, return a final answer instead of a tool call.",
      "If a system name is approximate, call resolveSystemReference first.",
      "If resolveSystemReference returns status ambiguous, return a final answer with status needs_clarification.",
      "Prefer the smallest tool sequence that can answer the question.",
      "Return JSON only in one of these shapes:",
      "{ \"type\": \"tool_call\", \"tool\": \"toolName\", \"args\": { ... }, \"reason\": \"...\" }",
      "{ \"type\": \"final_answer\", \"status\": \"ok|needs_clarification|unsupported\", \"message\": \"...\", \"answer\": \"...\", \"followUpSuggestions\": [\"...\"], \"intent\": \"graphToolAgent\" }",
      "",
      `Max remaining tool steps: ${context.maxSteps}`,
      `Available tools: ${JSON.stringify(context.tools || [])}`,
      `Executed tool trace: ${JSON.stringify(context.toolTrace || [])}`,
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`
    ].join("\n");
  }

}

export const graphChatPromptBuilder = new GraphChatPromptBuilder();
