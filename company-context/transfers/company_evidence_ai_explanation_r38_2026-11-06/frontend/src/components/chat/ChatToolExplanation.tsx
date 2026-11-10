import { renderMarkdown } from "./ChatRenderers.js";

/**
 * Renders additional evidence-based explanation for a non-simple chat answer.
 */
export function ChatToolExplanation({ explanation }) {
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
