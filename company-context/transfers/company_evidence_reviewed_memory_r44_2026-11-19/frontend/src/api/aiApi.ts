/**
 * Defines frontend API helpers for ai api.
 */
import { fetchJson } from "./fetchJson.js";
import { API_ROOT } from "../constants/graphOptions.js";
import type {
  ChatHistoryItem,
  ChatSessionSummary,
  GraphChatResult,
  LongTermMemory
} from "../graph/types.js";

const AI_API_BASE = import.meta.env.VITE_AI_API_BASE || `${API_ROOT}/ai`;

/**
 * Requests an AI explanation for the current graph context.
 */
export function explainGraphContext(payload: unknown): Promise<{ text?: string }> {
  return fetchJson<{ text?: string }>(`${AI_API_BASE}/explain`, {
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
export function queryGraph(payload: unknown): Promise<GraphChatResult> {
  return fetchJson<GraphChatResult>(`${AI_API_BASE}/query-graph`, {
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
export function listChatSessions(userId: string): Promise<ChatSessionSummary[]> {
  const params = new URLSearchParams({ userId });
  return fetchJson<ChatSessionSummary[]>(`${AI_API_BASE}/chat-sessions?${params.toString()}`, {
    method: "GET"
  });
}

/**
 * Loads visible stored history for one graph-chat session.
 */
export function getChatSessionHistory(
  userId: string,
  sessionId: string
): Promise<{ history?: ChatHistoryItem[] }> {
  const params = new URLSearchParams({ userId });
  return fetchJson<{ history?: ChatHistoryItem[] }>(
    `${AI_API_BASE}/chat-sessions/${sessionId}/history?${params.toString()}`,
    {
    method: "GET"
    }
  );
}

/** Returns the current state of one asynchronous long-term-memory job. */
export function getMemoryJob(userId: string, jobId: string): Promise<any> {
  const params = new URLSearchParams({ userId });
  return fetchJson<any>(`${AI_API_BASE}/memory-jobs/${encodeURIComponent(jobId)}?${params.toString()}`, {
    method: "GET"
  });
}

/**
 * Lists long-term memories waiting for an explicit review decision.
 */
export function listPendingReviewMemories(userId: string): Promise<LongTermMemory[]> {
  const params = new URLSearchParams({ userId });
  return fetchJson<LongTermMemory[]>(`${AI_API_BASE}/memories/pending-review?${params.toString()}`, {
    method: "GET"
  });
}

/**
 * Approves a reviewed long-term memory for future recall.
 */
export function approvePendingMemory(userId: string, memoryId: string, confirmations: Record<string, boolean>): Promise<LongTermMemory> {
  return fetchJson<LongTermMemory>(`${AI_API_BASE}/memories/${memoryId}/approve`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ userId, confirmations })
  });
}

/**
 * Rejects a reviewed long-term memory so it is not recalled.
 */
export function rejectPendingMemory(userId: string, memoryId: string): Promise<LongTermMemory> {
  return fetchJson<LongTermMemory>(`${AI_API_BASE}/memories/${memoryId}/reject`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({ userId })
  });
}

/** Link a later active source and retire an undocumented outcome from recall. */
export function supersedeDocumentedMemory(userId: string, memoryId: string, documentedSourceId: string): Promise<LongTermMemory> {
  return fetchJson<LongTermMemory>(`${AI_API_BASE}/memories/${memoryId}/supersede`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ userId, documentedSourceId })
  });
}
