/**
 * Renders ChatGPT-style session navigation for graph chat.
 */
export function ChatSessionList({
  sessions,
  activeSessionId,
  loading,
  onNewChat,
  onSelectSession
}) {
  /**
   * Provides return.
   */
  return (
    <aside className="chat-session-list" aria-label="Chat sessions">
      <div className="chat-session-list-head">
        <h2>Chats</h2>
        <button className="secondary-button" type="button" onClick={onNewChat}>
          New Chat
        </button>
      </div>

      <div className="chat-session-items">
        {loading ? <p className="chat-session-muted">Loading chats...</p> : null}
        {!loading && sessions.length === 0 ? <p className="chat-session-muted">No saved chats yet.</p> : null}
        {sessions.map(session => {
          const isActive = session.sessionId === activeSessionId;
          return (
            <button
              className={`chat-session-item${isActive ? " chat-session-item-active" : ""}`}
              type="button"
              key={session.sessionId}
              onClick={() => onSelectSession(session.sessionId)}
              title={session.title || "New chat"}
            >
              {session.title || "New chat"}
            </button>
          );
        })}
      </div>
    </aside>
  );
}
