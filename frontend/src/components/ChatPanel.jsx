import { useEffect, useRef } from "react";

/**
 * Renders primitive values in a readable chat-data format.
 */
function renderPrimitive(value) {
  if (typeof value === "boolean") {
    return value ? "true" : "false";
  }

  if (value === null || value === undefined || value === "") {
    return "-";
  }

  return String(value);
}

/**
 * Extracts a displayable system identifier from graph node-like objects.
 */
function getSystemId(value) {
  if (!value || typeof value !== "object") {
    return "";
  }

  return String(value.systemId || value.id || value.properties?.systemId || "").trim();
}

/**
 * Returns system IDs from graph-shaped chat data without exposing full properties.
 */
function getSystemIdsFromResultData(data) {
  if (Array.isArray(data)) {
    return data.map(getSystemId).filter(Boolean);
  }

  if (Array.isArray(data?.nodes)) {
    return data.nodes.map(getSystemId).filter(Boolean);
  }

  const singleSystemId = getSystemId(data);
  return singleSystemId ? [singleSystemId] : [];
}

/**
 * Renders a compact system identifier list for graph chat results.
 */
function renderSystemList(systemIds) {
  if (systemIds.length === 0) {
    return <div className="status">No systems returned.</div>;
  }

  return (
    <ul className="chat-list">
      {systemIds.map(systemId => (
        <li key={systemId}>{systemId}</li>
      ))}
    </ul>
  );
}

/**
 * Recursively renders arrays, objects, and primitives returned by graph chat.
 */
function renderValue(value, keyPrefix = "value") {
  if (Array.isArray(value)) {
    if (value.length === 0) {
      return <div className="status">No items returned.</div>;
    }

    if (value.every(item => typeof item !== "object" || item === null)) {
      return (
        <ul className="chat-list">
          {value.map((item, index) => (
            <li key={`${keyPrefix}-${index}`}>{renderPrimitive(item)}</li>
          ))}
        </ul>
      );
    }

    return (
      <div className="chat-card-grid">
        {value.map((item, index) => (
          <div className="chat-data-card" key={`${keyPrefix}-${index}`}>
            {renderValue(item, `${keyPrefix}-${index}`)}
          </div>
        ))}
      </div>
    );
  }

  if (value && typeof value === "object") {
    const entries = Object.entries(value);

    if (entries.length === 0) {
      return <div className="status">No fields returned.</div>;
    }

    return (
      <dl className="chat-detail-list">
        {entries.map(([key, entryValue]) => (
          <div className="chat-detail-row" key={`${keyPrefix}-${key}`}>
            <dt>{key}</dt>
            <dd>{renderValue(entryValue, `${keyPrefix}-${key}`)}</dd>
          </div>
        ))}
      </dl>
    );
  }

  return <span>{renderPrimitive(value)}</span>;
}

/**
 * Renders chatbot capability prompts and supported intents.
 */
function renderCapabilityData(data) {
  return (
    <div className="chat-capabilities">
      <section className="chat-subsection">
        <h3>Example questions</h3>
        {renderValue(data?.prompts || [], "capability-prompts")}
      </section>
      <section className="chat-subsection">
        <h3>Supported intents</h3>
        {renderValue(data?.intents || [], "capability-intents")}
      </section>
    </div>
  );
}

/**
 * Renders ambiguous system candidate choices with suggestion buttons.
 */
function renderCandidateChoices(candidates, onUseSuggestion) {
  return (
    <section className="chat-subsection">
      <h3>Probable node matches</h3>
      <div className="chat-card-grid">
        {candidates.map(candidate => (
          <div className="chat-data-card" key={candidate.systemId}>
            <div className="chat-candidate-head">
              <strong>{candidate.systemId}</strong>
              {candidate.suggestedQuestion ? (
                <button
                  type="button"
                  className="secondary-button"
                  onClick={() => onUseSuggestion(candidate.suggestedQuestion)}
                >
                  Use this node
                </button>
              ) : null}
            </div>
            {candidate.reasons?.length ? renderValue(candidate.reasons, `${candidate.systemId}-reasons`) : null}
          </div>
        ))}
      </div>
    </section>
  );
}

/**
 * Renders clickable follow-up suggestions returned by the backend.
 */
function renderFollowUpSuggestions(suggestions, onUseSuggestion) {
  if (!Array.isArray(suggestions) || suggestions.length === 0) {
    return null;
  }

  return (
    <section className="chat-subsection">
      <h3>Suggested follow-ups</h3>
      <div className="chat-card-grid chat-suggestion-grid">
        {suggestions.map((suggestion, index) => (
          <button
            type="button"
            className="chat-suggestion-chip"
            key={`${suggestion}-${index}`}
            onClick={() => onUseSuggestion(suggestion)}
          >
            {suggestion}
          </button>
        ))}
      </div>
    </section>
  );
}

/**
 * Chooses the right renderer for structured graph-chat result data.
 */
function renderResultData(result, onUseSuggestion) {
  if (Array.isArray(result?.candidates) && result.candidates.length > 0) {
    return renderCandidateChoices(result.candidates, onUseSuggestion);
  }

  if (!result?.data) {
    return null;
  }

  if (result.intent === "listCapabilities") {
    return renderCapabilityData(result.data);
  }

  const systemIds = getSystemIdsFromResultData(result.data);
  if (systemIds.length > 0) {
    return (
      <section className="chat-subsection">
        <h3>Systems</h3>
        {renderSystemList(systemIds)}
      </section>
    );
  }

  return (
    <section className="chat-subsection">
      <h3>Result data</h3>
      {renderValue(result.data, "result-data")}
    </section>
  );
}

/**
 * Renders inline code and bold markdown in chat answers.
 */
function renderInlineMarkdown(text) {
  const rawParts = String(text || "")
    .split(/(`[^`]+`|\*\*[^*]+\*\*)/g)
  const parts = rawParts.filter(Boolean);

  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }

    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={index}>{part.slice(1, -1)}</code>;
    }

    return <span key={index}>{part}</span>;
  });
}

/**
 * Converts backend answer markdown into block objects for controlled rendering.
 */
function buildMarkdownBlocks(markdown) {
  const lines = String(markdown || "")
    .replace(/\r/g, "")
    .split("\n");
  const blocks = [];
  let paragraph = [];
  let list = null;

  /**
   * Flushes accumulated paragraph text into the markdown block list.
   */
  function flushParagraph() {
    if (paragraph.length === 0) return;
    blocks.push({ type: "paragraph", text: paragraph.join(" ") });
    paragraph = [];
  }

  /**
   * Flushes the current markdown list into the markdown block list.
   */
  function flushList() {
    if (!list) return;
    blocks.push(list);
    list = null;
  }

  for (const rawLine of lines) {
    const line = rawLine.trim();

    if (!line) {
      flushParagraph();
      flushList();
      continue;
    }

    const heading = line.match(/^(#{1,4})\s+(.+)$/);
    if (heading) {
      flushParagraph();
      flushList();
      blocks.push({ type: "heading", text: heading[2] });
      continue;
    }

    const unordered = line.match(/^[-*]\s+(.+)$/);
    const ordered = line.match(/^\d+\.\s+(.+)$/);
    if (unordered || ordered) {
      flushParagraph();
      let type = "unordered-list";
      let item = unordered?.[1];

      if (ordered) {
        type = "ordered-list";
        item = ordered[1];
      }

      if (!list || list.type !== type) {
        flushList();
        list = { type, items: [] };
      }

      list.items.push(item);
      continue;
    }

    flushList();
    paragraph.push(line);
  }

  flushParagraph();
  flushList();
  return blocks;
}

/**
 * Renders parsed markdown blocks as chat-safe React elements.
 */
function renderMarkdown(markdown) {
  return buildMarkdownBlocks(markdown).map((block, index) => {
    if (block.type === "heading") {
      return <h4 key={index}>{renderInlineMarkdown(block.text)}</h4>;
    }

    if (block.type === "unordered-list") {
      return (
        <ul key={index}>
          {block.items.map((item, itemIndex) => (
            <li key={itemIndex}>{renderInlineMarkdown(item)}</li>
          ))}
        </ul>
      );
    }

    if (block.type === "ordered-list") {
      return (
        <ol key={index}>
          {block.items.map((item, itemIndex) => (
            <li key={itemIndex}>{renderInlineMarkdown(item)}</li>
          ))}
        </ol>
      );
    }

    return <p key={index}>{renderInlineMarkdown(block.text)}</p>;
  });
}

/**
 * Renders the optional AI explanation attached to a graph-chat answer.
 */
function renderAiExplanation(explanation) {
  const trimmed = String(explanation || "").trim();

  if (!trimmed) {
    return null;
  }

  return (
    <section className="chat-subsection chat-ai-explanation">
      <h3>AI explanation</h3>
      <div className="chat-ai-explanation-body">{renderMarkdown(trimmed)}</div>
    </section>
  );
}

/**
 * Maps verifier status codes to user-facing labels.
 */
function getVerificationLabel(status) {
  switch (status) {
    case "approved":
      return "Verified";
    case "revised":
      return "Revised by verifier";
    case "unverified":
      return "Verifier unavailable";
    default:
      return "";
  }
}

/**
 * Renders verifier status, confidence, and issue details for a chat answer.
 */
function renderVerification(verification) {
  const status = String(verification?.status || "").trim();
  const label = getVerificationLabel(status);

  if (!label) {
    return null;
  }

  return (
    <section className={`chat-subsection chat-verification chat-verification-${status}`}>
      <h3>{label}</h3>
      {Array.isArray(verification.issues) && verification.issues.length > 0 ? (
        <ul>
          {verification.issues.map((issue, index) => (
            <li key={`${status}-issue-${index}`}>{issue}</li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}

/**
 * Renders one user or assistant message bubble.
 */
function ChatBubble({ role, children, meta }) {
  return (
    <article className={`chat-message chat-message-${role}`}>
      <div className={`chat-bubble chat-bubble-${role}`}>
        {meta ? <div className="chat-bubble-meta">{meta}</div> : null}
        <div className="chat-bubble-body">{children}</div>
      </div>
    </article>
  );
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

  /**
   * Handles form submission by preventing page reload and delegating to the caller.
   */
  function handleSubmit(event) {
    event.preventDefault();
    if (loading || !question.trim()) {
      return;
    }
    onSubmit();
  }

  /**
   * Submits the chat form on Enter while allowing Shift+Enter line breaks.
   */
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

          return (
            <ChatBubble
              key={`${turn.role}-${index}`}
              role="assistant"
              meta="Graph assistant"
            >
              {turn.answer ? <p>{turn.answer}</p> : null}
              {isLatestAssistant ? renderResultData(result, onUseSuggestion) : null}
              {isLatestAssistant ? renderVerification(result.verification) : null}
              {isLatestAssistant ? renderAiExplanation(result.aiExplanation) : null}
              {isLatestAssistant ? renderFollowUpSuggestions(result.followUpSuggestions, onUseSuggestion) : null}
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
            placeholder="Ask about affected systems, root causes, protocols, or node details..."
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
