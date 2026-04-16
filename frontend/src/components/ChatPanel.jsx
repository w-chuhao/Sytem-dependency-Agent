import { useState } from "react";

const EXAMPLE_QUESTIONS = [
  "What systems are affected by PAYMENTS-SVC?",
  "Show the full graph.",
  "What are the root causes of AUTH-SVC?"
];

function renderPrimitive(value) {
  if (typeof value === "boolean") {
    return value ? "true" : "false";
  }

  if (value === null || value === undefined || value === "") {
    return "-";
  }

  return String(value);
}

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

// Render disambiguation choices when the backend finds several probable nodes
// for one free-form name and needs the user to confirm which one they meant.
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

// Route each chatbot payload shape to a small renderer so capabilities,
// candidate picks, and normal graph data all display cleanly.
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

  return (
    <section className="chat-subsection">
      <h3>Result data</h3>
      {renderValue(result.data, "result-data")}
    </section>
  );
}

// Small chat surface for the read-only graph chatbot. It stays separate from
// the existing graph controls so the original workflow remains intact.
export function ChatPanel({
  question,
  setQuestion,
  onSubmit,
  onUseSuggestion,
  loading,
  error,
  result
}) {
  const [expanded, setExpanded] = useState(false);

  function handleSubmit(event) {
    event.preventDefault();
    onSubmit();
  }

  return (
    <section className="chat-panel">
      <div className="chat-panel-head">
        <div>
          <h2>Graph Chat</h2>
          <p className="panel-caption">
            Ask in plain language and the backend will map the request onto one of the existing
            graph queries.
          </p>
        </div>
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <label className="chat-field">
          <span>Question</span>
          <textarea
            value={question}
            onChange={event => setQuestion(event.target.value)}
            placeholder="Example: What systems are affected by PAYMENTS-SVC?"
            rows={3}
          />
        </label>

        <div className="chat-actions">
          <button className="primary-button" type="submit" disabled={loading || !question.trim()}>
            {loading ? "Thinking..." : "Ask graph"}
          </button>
        </div>
      </form>

      <div className="chat-examples">
        {EXAMPLE_QUESTIONS.map(example => (
          <button
            key={example}
            type="button"
            className="secondary-button"
            onClick={() => setQuestion(example)}
          >
            {example}
          </button>
        ))}
      </div>

      {error ? <div className="error">{error}</div> : null}

      {result ? (
        <div className="chat-result">
          <div className="chat-result-meta">
            <span><strong>Status:</strong> {result.status}</span>
            <span><strong>Intent:</strong> {result.intent || "None"}</span>
            {result.message ? <span><strong>Route:</strong> {result.message}</span> : null}
          </div>

          {renderResultData(result, onUseSuggestion)}

          <button
            type="button"
            className="secondary-button"
            onClick={() => setExpanded(current => !current)}
          >
            {expanded ? "Hide raw result" : "Show raw result"}
          </button>

          {expanded ? (
            <pre className="chat-result-json">{JSON.stringify(result, null, 2)}</pre>
          ) : null}
        </div>
      ) : (
        <div className="status">No chat result yet.</div>
      )}
    </section>
  );
}
