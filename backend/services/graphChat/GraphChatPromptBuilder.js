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
}

export const graphChatPromptBuilder = new GraphChatPromptBuilder();
