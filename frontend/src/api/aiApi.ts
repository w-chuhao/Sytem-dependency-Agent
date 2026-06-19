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

/**
 * Lists saved graph-chat sessions for the current anonymous browser user.
 */
export function listChatSessions(userId) {
  const params = new URLSearchParams({ userId });
  return fetchJson(`${AI_API_BASE}/chat-sessions?${params.toString()}`, {
    method: "GET"
  });
}

/**
 * Loads visible stored history for one graph-chat session.
 */
export function getChatSessionHistory(userId, sessionId) {
  const params = new URLSearchParams({ userId });
  return fetchJson(`${AI_API_BASE}/chat-sessions/${sessionId}/history?${params.toString()}`, {
    method: "GET"
  });
}
