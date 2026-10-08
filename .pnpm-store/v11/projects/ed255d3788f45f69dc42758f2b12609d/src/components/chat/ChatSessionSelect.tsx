/** Compact saved-session navigation that keeps the graph's full width available. */
export function ChatSessionSelect({ sessions, activeSessionId, loading, busy, onNewChat, onSelectSession }) {
  return <div className="chat-session-select">
    <select aria-label="Chat session" value={activeSessionId || ""} disabled={loading || busy}
      onChange={event => event.target.value && onSelectSession(event.target.value)}>
      <option value="">{loading ? "Loading chats…" : "New conversation"}</option>
      {activeSessionId && !sessions.some(session => session.sessionId === activeSessionId)
        ? <option value={activeSessionId}>Current conversation</option> : null}
      {sessions.map(session => <option key={session.sessionId} value={session.sessionId}>{session.title || "Untitled chat"}</option>)}
    </select>
    <button type="button" className="secondary-button" disabled={busy} onClick={onNewChat}>+ New chat</button>
  </div>;
}
