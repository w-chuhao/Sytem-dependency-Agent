import { useEffect, useId, useRef, useState } from "react";

/** Saved-chat navigation rendered in HTML so labels do not depend on native popup painting. */
export function ChatSessionSelect({ sessions, activeSessionId, loading, busy, onNewChat, onSelectSession }) {
  const [open, setOpen] = useState(false);
  const pickerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuId = useId();
  const disabled = loading || busy;
  const chatTitle = session => String(session.title || "").trim() || "Untitled chat";
  const active = sessions.find(session => session.sessionId === activeSessionId);
  const label = loading ? "Loading chats…" : active ? chatTitle(active)
    : activeSessionId ? "Current conversation" : "New conversation";

  useEffect(() => {
    if (!open) return;
    const closeOutside = (event: PointerEvent) => {
      if (event.target instanceof Node && !pickerRef.current?.contains(event.target)) setOpen(false);
    };
    document.addEventListener("pointerdown", closeOutside);
    return () => document.removeEventListener("pointerdown", closeOutside);
  }, [open]);

  function handleKeyDown(event) {
    if (event.key === "Escape") {
      setOpen(false);
      triggerRef.current?.focus();
      event.preventDefault();
      return;
    }
    if (!open || disabled) return;
    const choices = Array.from(pickerRef.current?.querySelectorAll<HTMLButtonElement>(".chat-session-choice") || []);
    if (!choices.length) return;
    const current = choices.indexOf(document.activeElement as HTMLButtonElement);
    let next;
    if (event.key === "ArrowDown") next = (current + 1) % choices.length;
    else if (event.key === "ArrowUp") next = current <= 0 ? choices.length - 1 : current - 1;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = choices.length - 1;
    else return;
    event.preventDefault();
    choices[next].focus();
  }

  return <div className="chat-session-select">
    <div className="chat-session-picker" ref={pickerRef} onKeyDown={handleKeyDown}
      onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget as Node)) setOpen(false); }}>
      <button ref={triggerRef} type="button" className="chat-session-trigger" aria-label={`Chat session: ${label}`}
        aria-expanded={open && !disabled} aria-controls={menuId} disabled={disabled}
        onClick={() => setOpen(current => !current)}>
        <span className="chat-session-label" title={label}>{label}</span><span aria-hidden="true">▾</span>
      </button>
      <div id={menuId} className="chat-session-menu" role="group" aria-label="Saved conversations" hidden={!open || disabled}>
        {sessions.length ? sessions.map(session => <button key={session.sessionId} type="button"
          className="chat-session-choice" aria-current={session.sessionId === activeSessionId ? "true" : undefined}
          onClick={() => {
            setOpen(false);
            triggerRef.current?.focus();
            if (session.sessionId !== activeSessionId) onSelectSession(session.sessionId);
          }}>{chatTitle(session)}</button>) : <p className="chat-session-empty">No saved chats yet</p>}
      </div>
    </div>
    <button type="button" className="secondary-button" disabled={busy} onClick={onNewChat}>+ New chat</button>
  </div>;
}
