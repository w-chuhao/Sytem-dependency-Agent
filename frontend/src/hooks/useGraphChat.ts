/**
 * Defines React hooks for use graph chat.
 */
import { useCallback, useEffect, useState } from "react";
import { getChatSessionHistory, listChatSessions, queryGraph } from "../api/aiApi.js";
import type { ChatHistoryItem, ChatSessionSummary, GraphChatResult } from "../graph/types.js";

const USER_ID_STORAGE_KEY = "systemDependencyUserId";
const SESSION_ID_STORAGE_KEY = "systemDependencyGraphChatSessionId";
const HISTORY_STORAGE_KEY = "systemDependencyGraphChatHistory";
const HISTORY_STORAGE_LIMIT = 100;

/**
 * Provides create id.
 */
function createId(prefix) {
  const value = typeof crypto !== "undefined" && crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return `${prefix}-${value}`;
}

/**
 * Reads or create stored id.
 */
function readOrCreateStoredId(key, prefix) {
  const existing = localStorage.getItem(key);
  if (existing) return existing;
  const next = createId(prefix);
  localStorage.setItem(key, next);
  return next;
}

/**
 * Owns graph-chat request state, compact history, and suggestion submission.
 */
export function useGraphChat({
  onGraphAction
}: {
  onGraphAction?: (result: GraphChatResult) => void;
} = {}) {
  const [chatQuestion, setChatQuestion] = useState("");
  const [chatPendingQuestion, setChatPendingQuestion] = useState("");
  const [chatHistory, setChatHistory] = useState<ChatHistoryItem[]>([]);
  const [chatResult, setChatResult] = useState<GraphChatResult | null>(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");
  const [chatSessions, setChatSessions] = useState<ChatSessionSummary[]>([]);
  const [chatSessionsLoading, setChatSessionsLoading] = useState(false);
  const [userId] = useState(() => readOrCreateStoredId(USER_ID_STORAGE_KEY, "local-user"));
  const [sessionId, setSessionId] = useState("");

  /**
   * Provides refresh chat sessions.
   */
  const refreshChatSessions = useCallback(async () => {
    if (!userId) return;
    setChatSessionsLoading(true);
    try {
      const sessions = await listChatSessions(userId);
      setChatSessions(Array.isArray(sessions) ? sessions : []);
    } catch {
      setChatSessions([]);
    } finally {
      setChatSessionsLoading(false);
    }
  }, [userId]);

  useEffect(() => {
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(chatHistory.slice(-HISTORY_STORAGE_LIMIT)));
  }, [chatHistory]);

  useEffect(() => {
    refreshChatSessions();
  }, [refreshChatSessions]);

  useEffect(() => {
    localStorage.removeItem(SESSION_ID_STORAGE_KEY);
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify([]));
  }, []);

  /**
   * Provides start new chat.
   */
  const startNewChat = useCallback(() => {
    setSessionId("");
    setChatHistory([]);
    setChatResult(null);
    setChatError("");
    setChatQuestion("");
    localStorage.removeItem(SESSION_ID_STORAGE_KEY);
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify([]));
  }, []);

  /**
   * Provides select chat session.
   */
  const selectChatSession = useCallback(
    async nextSessionId => {
      const normalizedSessionId = String(nextSessionId || "").trim();
      if (!normalizedSessionId || normalizedSessionId === sessionId) return;
      setChatLoading(true);
      setChatError("");
      try {
        const data = await getChatSessionHistory(userId, normalizedSessionId);
        const history = Array.isArray(data.history) ? data.history : [];
        setSessionId(normalizedSessionId);
        setChatHistory(history);
        setChatResult(null);
        setChatQuestion("");
        localStorage.setItem(SESSION_ID_STORAGE_KEY, normalizedSessionId);
        localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(history.slice(-HISTORY_STORAGE_LIMIT)));
      } catch (error) {
        setChatError(error.message);
      } finally {
        setChatLoading(false);
      }
    },
    [sessionId, userId]
  );

  /**
   * Provides run graph chat.
   */
  const runGraphChat = useCallback(
    async question => {
      const trimmedQuestion = question.trim();
      if (!trimmedQuestion) {
        setChatError("Enter a question first.");
        return;
      }

      setChatPendingQuestion(trimmedQuestion);
      setChatQuestion("");
      setChatLoading(true);
      setChatError("");

      try {
        const data = await queryGraph({
          userId,
          sessionId,
          question: trimmedQuestion,
          history: chatHistory
        });
        if (data.sessionId) {
          setSessionId(data.sessionId);
          localStorage.setItem(SESSION_ID_STORAGE_KEY, data.sessionId);
        }
        setChatResult(data);
        onGraphAction?.(data);
        setChatHistory(current => [
          ...current,
          { role: "user", message: trimmedQuestion },
          {
            role: "assistant",
            message: data.message || "",
            answer: data.answer || "",
            intent: data.intent || null,
            params: data.params || {},
            result: data
          }
        ]);
        await refreshChatSessions();
      } catch (error) {
        setChatError(error.message);
      } finally {
        setChatPendingQuestion("");
        setChatLoading(false);
      }
    },
    [chatHistory, onGraphAction, refreshChatSessions, sessionId, userId]
  );

  /**
   * Handles graph chat.
   */
  const handleGraphChat = useCallback(
    async () => {
      await runGraphChat(chatQuestion);
    },
    [chatQuestion, runGraphChat]
  );

  return {
    chatProps: {
      chatQuestion,
      chatPendingQuestion,
      chatHistory,
      setChatQuestion,
      onGraphChat: handleGraphChat,
      onSuggestedGraphChat: runGraphChat,
      chatLoading,
      chatError,
      chatResult,
      chatSessions,
      chatSessionsLoading,
      activeSessionId: sessionId,
      onNewChat: startNewChat,
      onSelectChatSession: selectChatSession
    }
  };
}
