import { renderMarkdown } from "./ChatRenderers.js";

/**
 * Renders grounded recommendations attached to a detailed graph-chat answer.
 */
export function ChatToolExplanation({ explanation }) {
  const trimmed = String(explanation || "").trim();

  if (!trimmed) {
    return null;
  }

  return (
    <section className="chat-subsection chat-ai-explanation">
      <h3>Recommendations</h3>
      <div className="chat-ai-explanation-body">{renderMarkdown(trimmed)}</div>
    </section>
  );
}
