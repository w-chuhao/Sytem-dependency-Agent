/**
 * Renders clickable follow-up suggestions returned by the backend.
 */
export function ChatFollowUps({ suggestions, onUseSuggestion }) {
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
