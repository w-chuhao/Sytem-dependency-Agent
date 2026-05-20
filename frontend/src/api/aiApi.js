import { fetchJson } from "./fetchJson.js";
import { API_ROOT } from "../constants/graphOptions.js";

const AI_API_BASE = import.meta.env.VITE_AI_API_BASE || `${API_ROOT}/ai`;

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
