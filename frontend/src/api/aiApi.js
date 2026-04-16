import { fetchJson } from "./fetchJson.js";

const AI_API_BASE = "http://localhost:3001/api/ai";

// Keep the fetch logic in one helper so the page component can call the AI
// endpoint the same way it already calls the graph endpoints.
export function explainGraphContext(payload) {
  return fetchJson(`${AI_API_BASE}/explain`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
}

// Send a natural-language graph question to the backend chatbot route, which
// maps the request onto one of the existing read-only graph queries.
export function queryGraph(payload) {
  return fetchJson(`${AI_API_BASE}/query-graph`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
}
