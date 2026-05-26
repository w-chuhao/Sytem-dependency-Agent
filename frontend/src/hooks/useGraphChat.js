import { useCallback, useState } from "react";
import { queryGraph } from "../api/aiApi.js";

/**
 * Owns graph-chat request state, compact history, and suggestion submission.
 */
export function useGraphChat({ onGraphAction } = {}) {
  const [chatQuestion, setChatQuestion] = useState("");
  const [chatPendingQuestion, setChatPendingQuestion] = useState("");
  const [chatHistory, setChatHistory] = useState([]);
  const [chatResult, setChatResult] = useState(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");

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
        const data = await queryGraph({ question: trimmedQuestion, history: chatHistory });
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
    [chatHistory, onGraphAction]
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
