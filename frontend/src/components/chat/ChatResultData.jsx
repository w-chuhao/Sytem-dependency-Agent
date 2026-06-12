import { renderValue } from "./ChatRenderers.jsx";

function CapabilityData({ data }) {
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

function CandidateChoices({ candidates, onUseSuggestion }) {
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
 * Renders structured graph-chat result data returned by the backend.
 */
export function ChatResultData({ result, onUseSuggestion }) {
  if (Array.isArray(result?.candidates) && result.candidates.length > 0) {
    return <CandidateChoices candidates={result.candidates} onUseSuggestion={onUseSuggestion} />;
  }

  if (!result?.data) {
    return null;
  }

  if (result.intent === "listCapabilities") {
    return <CapabilityData data={result.data} />;
  }

  return (
    <section className="chat-subsection">
      <h3>Result data</h3>
      {renderValue(result.data, "result-data")}
    </section>
  );
}
