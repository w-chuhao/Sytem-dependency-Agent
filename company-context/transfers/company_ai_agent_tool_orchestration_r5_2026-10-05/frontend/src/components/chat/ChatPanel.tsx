import { useEffect, useRef } from "react";
import { ChatToolExplanation } from "./ChatToolExplanation.js";
import { ChatBubble } from "./ChatBubble.js";
import { ChatFollowUps } from "./ChatFollowUps.js";
import { ChatResultData } from "./ChatResultData.js";
import { getMemoryWriteStatusText, renderMarkdown } from "./ChatRenderers.js";

function hasDetailedPresentation(result) {
  if (String(result?.aiExplanation || "").trim()) return true;
  if (Array.isArray(result?.candidates) && result.candidates.length > 0) return true;
  if (Array.isArray(result?.data)) return true;
  if (!result?.data || typeof result.data !== "object") return false;
  return ["nodes", "edges", "groups", "systems"].some(key => Array.isArray(result.data[key]));
}

/**
 * Renders the graph chatbot thread, input box, and response metadata.
 */
export function ChatPanel({
  question,
  pendingQuestion,
  history,
  setQuestion,
  onSubmit,
  onUseSuggestion,
  loading,
  error,
  result
}) {
  const threadRef = useRef(null);

  function handleSubmit(event) {
    event.preventDefault();
    if (loading || !question.trim()) {
      return;
    }
    onSubmit();
  }

  function handleKeyDown(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (!loading && question.trim()) {
        onSubmit();
      }
    }
  }

  useEffect(() => {
    const thread = threadRef.current;
    if (!thread) return;
    thread.scrollTop = thread.scrollHeight;
  }, [history, loading, result, error]);

  return (
    <section className="chat-panel">
      <div className="chat-panel-head">
        <div>
          <h2>Graph Chat</h2>
          <p className="panel-caption">
            Ask in plain language. The backend stays grounded in graph queries while the UI behaves like a real chat.
          </p>
        </div>
      </div>

      <div className="chat-thread" ref={threadRef}>
        {history.length === 0 && !loading ? (
          <div className="chat-empty-state">
            <p>Start with something like “What systems are affected by PAYMENTS-SVC?”</p>
          </div>
        ) : null}

        {history.map((turn, index) => {
          if (turn.role === "user") {
            return (
              <ChatBubble key={`${turn.role}-${index}`} role="user" meta="You">
                <p>{turn.message}</p>
              </ChatBubble>
            );
          }

          const isLatestAssistant = index === history.length - 1 && turn.role === "assistant" && result;
          const turnResult = turn.result || (isLatestAssistant ? result : null);
          const assistantSummary = (turn.answer || turnResult?.message || turn.message || "").trim();
          const memoryWriteStatus = getMemoryWriteStatusText(turnResult);
          const showOverviewHeading = hasDetailedPresentation(turnResult);

          return (
            <ChatBubble key={`${turn.role}-${index}`} role="assistant" meta="Graph assistant">
              {assistantSummary ? (
                <section className="chat-subsection chat-response-summary">
                  {showOverviewHeading ? <h3>Overview</h3> : null}
                  <div className="chat-answer">{renderMarkdown(assistantSummary)}</div>
                </section>
              ) : null}
              {memoryWriteStatus ? (
                <section className="chat-subsection chat-memory-status">
                  <div className="chat-answer">{renderMarkdown(memoryWriteStatus)}</div>
                </section>
              ) : null}
              {turnResult ? <ChatResultData result={turnResult} onUseSuggestion={onUseSuggestion} /> : null}
              {turnResult ? <ChatToolExplanation explanation={turnResult.aiExplanation} /> : null}
              {turnResult ? (
                <ChatFollowUps suggestions={turnResult.followUpSuggestions} onUseSuggestion={onUseSuggestion} />
              ) : null}
            </ChatBubble>
          );
        })}

        {loading && pendingQuestion ? (
          <>
            <ChatBubble role="user" meta="You">
              <p>{pendingQuestion}</p>
            </ChatBubble>
            <ChatBubble role="assistant" meta="Graph assistant">
              <div className="chat-typing">
                <span />
                <span />
                <span />
              </div>
            </ChatBubble>
          </>
        ) : null}

        {error ? (
          <ChatBubble role="assistant" meta="Graph assistant">
            <div className="error">{error}</div>
          </ChatBubble>
        ) : null}
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <label className="chat-field">
          <span>Message</span>
          <textarea
            value={question}
            onChange={event => setQuestion(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about affected systems, root causes, system types, or node details..."
            rows={1}
            disabled={loading}
          />
        </label>

        <div className="chat-actions">
          <span className="chat-submit-hint">Press Enter to send. Use Shift+Enter for a new line.</span>
          <button className="primary-button" type="submit" disabled={loading || !question.trim()}>
            {loading ? "Thinking..." : "Send"}
          </button>
        </div>
      </form>
    </section>
  );
}
