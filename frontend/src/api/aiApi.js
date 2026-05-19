import { fetchJson } from "./fetchJson.js";

const AI_API_BASE = "http://localhost:3001/api/ai";

/**
 * Requests an AI explanation for the current graph context.
 */
export function explainGraphContext(payload) {
  return fetchJson(`${AI_API_BASE}/explain`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
}

/**
 * Sends a natural-language graph question to the backend chatbot route.
 */
export function queryGraph(payload) {
  return fetchJson(`${AI_API_BASE}/query-graph`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
}
