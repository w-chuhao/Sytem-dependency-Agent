import { TEXT_TO_CYPHER_SYSTEM_PROMPT } from "../../config/textToCypherPrompt.js";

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

  buildIntentPrompt(question, history) {
    // First Gemini call in the chat route: classify natural language into a
    // controlled intent and extract the small parameter set needed by that
    // intent. The system prompt requires JSON so the service can validate the
    // output before any database query is chosen.
    return [
      TEXT_TO_CYPHER_SYSTEM_PROMPT,
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`
    ].join("\n");
  }

  buildAnswerPrompt(question, classification, data, history) {
    // Second Gemini call for supported intents: turn the already-executed query
    // result into operator-friendly prose. The structured data is the source of
    // truth; this prompt prevents the model from adding graph facts that were
    // not returned by Neo4j.
    return [
      "You are a dependency graph assistant for an operator.",
      "Answer using only the grounded query result that is provided.",
      "Do not invent nodes, properties, counts, or causal claims not present in the data.",
      "Keep the answer concise, conversational, and easy to scan.",
      "If the result is empty, say so plainly and suggest one useful next question.",
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`,
      `Matched intent: ${classification.intent}`,
      `Resolved params: ${JSON.stringify(classification.params || {})}`,
      `Query result: ${JSON.stringify(data)}`,
      "",
      "Return plain text only."
    ].join("\n");
  }

  buildGeneralChatPrompt(question, history) {
    // Used only when the question does not map to a supported graph query. This
    // keeps the reply scoped to the product instead of pretending the backend
    // queried Neo4j.
    return [
      "You are the chatbot for a system dependency viewer project.",
      "The project lets operators inspect a Neo4j dependency graph, ask graph questions, add systems and edges, and import dependency CSV files.",
      "Answer like a helpful product assistant for this project.",
      "If the user asks about supported features, explain them in terms of this app.",
      "If the answer is not certain from the product context, give a concise best-effort answer and say that it is based on the current app behavior.",
      "Do not claim that you queried the database unless structured query results were provided.",
      "Do not list node IDs, system types, protocols, counts, or other database values unless structured query results were provided.",
      "If the user asks for graph data but no structured result was provided, say that the request needs to be handled by a supported graph query.",
      "Keep the reply concise and practical.",
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`,
      "",
      "Return plain text only."
    ].join("\n");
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
   * Build a focused recovery prompt for missing classifier parameters.
   *
   * The main classifier sometimes identifies the right intent but leaves a
   * required parameter empty. This prompt asks Gemini only to recover that
   * missing value from the user's wording. The service still validates and
   * resolves the recovered value against Neo4j before any query runs.
   *
   * @param {string} question
   * @param {{ role?: string, message?: string, answer?: string, intent?: string, params?: object }[]} history
   * @param {{ intent: string, missing: string[] }} context
   * @returns {string}
   */
  buildMissingParamsPrompt(question, history, context) {
    return [
      "You recover missing parameters for a Neo4j dependency graph chatbot.",
      "Do not answer the user.",
      "Do not generate Cypher.",
      "Return JSON only in the shape { \"params\": { \"systemId\": string | null, \"protocol\": string | null, \"systemType\": string | null }, \"confidence\": number, \"reason\": \"...\" }.",
      "Only extract values that are explicitly mentioned or clearly referred to in the current user question or recent conversation.",
      "For systemId, extract the user-mentioned system/node name exactly as a reference phrase, even if it is lowercase or multi-word.",
      "Examples:",
      "Question: is tide cdn a system -> systemId: tide cdn",
      "Question: is nimbus profile a node -> systemId: nimbus profile",
      "Question: does auth svc exist -> systemId: auth svc",
      "Question: do we have payment gateway -> systemId: payment gateway",
      "If no value is recoverable, use null and low confidence.",
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Matched intent: ${context.intent}`,
      `Missing params: ${JSON.stringify(context.missing || [])}`,
      `Current user question: ${question}`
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

  /**
   * Build the prompt for the controlled generated-Cypher fallback.
   *
   * The prompt narrows Gemini to the current graph schema and asks for JSON so
   * the service can parse and validate the query before execution. The prompt is
   * not treated as a security boundary; textToCypherService.js still validates
   * the returned Cypher before it reaches Neo4j.
   *
   * @param {string} question
   * @param {{ role?: string, message?: string, answer?: string, intent?: string, params?: object }[]} history
   * @returns {string}
   */
  buildGeneratedCypherPrompt(question, history) {
    return [
      "You generate read-only Cypher for a Neo4j dependency graph.",
      "Return JSON only in the shape { \"cypher\": \"...\", \"reason\": \"...\" }.",
      "Use only this schema:",
      "Node label: System",
      "System properties: systemId, systemType",
      "Relationship type: AFFECTS",
      "Relationship properties: protocol, protocal, propagate, label",
      "Interpret node/system existence questions as read-only lookups against System.systemId.",
      "Examples of existence questions: 'is X a node', 'does X exist', 'is there a system called X', 'do we have X'.",
      "For approximate names, use case-insensitive CONTAINS on s.systemId before returning results.",
      "Allowed clauses: MATCH, OPTIONAL MATCH, WITH, WHERE, RETURN, ORDER BY, LIMIT, SKIP, UNWIND.",
      "Do not use CREATE, MERGE, SET, REMOVE, DELETE, DETACH DELETE, DROP, CALL, LOAD CSV, APOC, FOREACH, USE, or any write/admin clause.",
      "Always include a RETURN clause.",
      "Prefer a LIMIT of 25 or less unless the question clearly asks for a count.",
      "If you cannot answer with the schema, return { \"cypher\": null, \"reason\": \"...\" }.",
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`
    ].join("\n");
  }
}

export const graphChatPromptBuilder = new GraphChatPromptBuilder();
