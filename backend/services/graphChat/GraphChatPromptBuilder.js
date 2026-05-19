// Keep prompt construction in one small class so the main chat service can
// focus on orchestration instead of string assembly.
export class GraphChatPromptBuilder {
  /**
   * Serializes recent structured chat history for inclusion in model prompts.
   */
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
      "",
      "Graph schema:",
      "- Nodes use the Neo4j label System.",
      "- Each System node is identified by systemId.",
      "- System nodes may have displayName and systemType.",
      "- systemType is usually Internal or External.",
      "- Relationships use the directed AFFECTS type: (source:System)-[:AFFECTS]->(target:System).",
      "- A directed AFFECTS relationship from A to B means B may be affected if A is down, degraded, or changed.",
      "- Relationship properties include protocol and propagate.",
      "- protocol stores the dependency/interface type, such as HTTPS, gRPC, Kafka, AMQP, JDBC, SFTP, SQL, OIDC, SAML, mTLS, SMTP, SMPP, or Webhook.",
      "- propagate controls transitive impact.",
      "- Direct one-hop affected targets are included even when propagate=false.",
      "- Multi-hop impact/root-cause traversal may continue only through relationships where propagate=true.",
      "- If propagate is missing, treat it as true.",
      "- Impact analysis follows outgoing AFFECTS relationships from the failed/down system to downstream affected systems.",
      "- Root-cause analysis follows incoming/upstream AFFECTS paths into the failed system.",
      "- Root-cause results return candidate upstream systems and minHops, where lower minHops means a closer upstream candidate.",
      "- Downstream graph preview returns direct one-hop outgoing AFFECTS edges only.",
      "",
      "Grounding rules:",
      "- Final answers must be based only on Executed tool trace.",
      "- You may explain, summarize, group, and prioritize returned graph results, but only using facts present in Executed tool trace.",
      "- If a fact is not present in Executed tool trace, say it is not available in the current graph data.",
      "- Do not infer missing protocols, owners, causes, severity, operational status, or business impact.",
      "- If a tool result is empty, say no matching result was found.",
      "- Do not suggest possible system IDs unless resolveSystemReference returned a resolvedSystemId or candidates.",
      "",
      "Formatting rules:",
      "- When listing multiple systems, put each system on its own bullet point.",
      "- Use proper paragraphing, indentation, and punctuation to make the answer easy to read in the UI.",
      "",
      "Never invent tool results.",
      "Never claim a write/delete happened, because no write tools exist.",
      "If the request is blocked or unsupported, return a final answer instead of a tool call.",
      "If a tool result has status invalid_tool_args, either call the same tool again with valid arguments or ask the user for clarification.",
      "If a system name is approximate, call resolveSystemReference first.",
      "Use listProtocols when the user asks what protocols, interfaces, channels, or relationship types exist.",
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

  /**
   * Build a concise explanation prompt for grounded dependency/root-cause
   * chatbot results. The answer should explain the returned tool data, not
   * introduce new graph facts.
   *
   * @param {string} question
   * @param {{ role?: string, message?: string, answer?: string, intent?: string, params?: object }[]} history
   * @param {{ toolTrace: object[], graphData: unknown }} context
   * @returns {string}
   */
  buildGraphResultExplanationPrompt(question, history, context) {
    return [
      "You are explaining a system dependency graph result to an operator.",
      "Use only the provided tool trace and graph data.",
      "Do not invent systems, edges, protocols, or causes.",
      "Keep it concise: 2-4 bullets or short sentences.",
      "For affected-system questions, explain what will be impacted if the named system is down.",
      "For root-cause questions, explain why the returned upstream systems are possible causes.",
      "If no systems were returned, say that no matching dependency result was found in the current graph data.",
      "When returning a list of systems, return them in their own bullet point, for example:",
      "  - System A",
      "  - System B",
      "Use proper paragraphing, indentation, and punctuation to make the answer easy to read on the UI.",
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`,
      `Tool trace: ${JSON.stringify(context.toolTrace || [])}`,
      `Graph data: ${JSON.stringify(context.graphData ?? null)}`,
      "",
      "Return plain text only."
    ].join("\n");
  }

}

export const graphChatPromptBuilder = new GraphChatPromptBuilder();
