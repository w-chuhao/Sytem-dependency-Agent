import { useCallback, useEffect, useState } from "react";
import { queryGraph } from "../api/aiApi.js";

const USER_ID_STORAGE_KEY = "systemDependencyUserId";
const SESSION_ID_STORAGE_KEY = "systemDependencyGraphChatSessionId";
const HISTORY_STORAGE_KEY = "systemDependencyGraphChatHistory";

function createId(prefix) {
  const value = typeof crypto !== "undefined" && crypto.randomUUID
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  return `${prefix}-${value}`;
}

function readStoredJson(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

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
export function useGraphChat({ onGraphAction } = {}) {
  const [chatQuestion, setChatQuestion] = useState("");
  const [chatPendingQuestion, setChatPendingQuestion] = useState("");
  const [chatHistory, setChatHistory] = useState(() => readStoredJson(HISTORY_STORAGE_KEY, []));
  const [chatResult, setChatResult] = useState(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");
  const [userId] = useState(() => readOrCreateStoredId(USER_ID_STORAGE_KEY, "local-user"));
  const [sessionId, setSessionId] = useState(() => localStorage.getItem(SESSION_ID_STORAGE_KEY) || "");

  useEffect(() => {
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(chatHistory.slice(-50)));
  }, [chatHistory]);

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
            params: data.params || {}
          }
        ].slice(-12));
      } catch (error) {
        setChatError(error.message);
      } finally {
        setChatPendingQuestion("");
        setChatLoading(false);
      }
    },
    [chatHistory, onGraphAction, sessionId, userId]
  );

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
      chatResult
    }
  };
}
