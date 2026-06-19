/**
 * Renders one user or assistant message bubble.
 */
export function ChatBubble({ role, children, meta }) {
  return (
    <article className={`chat-message chat-message-${role}`}>
      <div className={`chat-bubble chat-bubble-${role}`}>
        {meta ? <div className="chat-bubble-meta">{meta}</div> : null}
        <div className="chat-bubble-body">{children}</div>
      </div>
    </article>
  );
}
