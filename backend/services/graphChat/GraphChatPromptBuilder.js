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
    return [
      TEXT_TO_CYPHER_SYSTEM_PROMPT,
      "",
      `Recent conversation: ${this.serializeHistory(history)}`,
      `Current user question: ${question}`
    ].join("\n");
  }

  buildAnswerPrompt(question, classification, data, history) {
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
    return [
      "You are the chatbot for a system dependency viewer project.",
      "The project lets operators inspect a Neo4j dependency graph, ask graph questions, add systems and edges, and import dependency CSV files.",
      "Answer like a helpful product assistant for this project.",
      "If the user asks about supported features, explain them in terms of this app.",
      "If the answer is not certain from the product context, give a concise best-effort answer and say that it is based on the current app behavior.",
      "Do not claim that you queried the database unless structured query results were provided.",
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
