import type { ReactNode } from "react";

/** Both panels stay mounted so tab changes preserve the thread, draft, and scroll. */
export function GraphChatDock({ activeTab, onTabChange, inspected, chat, inspector }: {
  activeTab: string;
  onTabChange: (tab: string) => void;
  inspected: unknown;
  chat: ReactNode;
  inspector: ReactNode;
}) {
  const tabs = ["chat", "inspector"];
  return <aside className="graph-chat-dock" aria-label="Graph chat and inspection">
    <header className="graph-chat-dock-head">
      <div className="graph-chat-dock-title"><div><h2>Graph Chat</h2><p>Investigate the graph in plain language</p></div><span>Read-only</span></div>
      <div className="graph-chat-tabs" role="tablist" aria-label="Workspace panel">
        {tabs.map(tab => <button key={tab} id={`graph-${tab}-tab`} type="button" role="tab"
          aria-selected={activeTab === tab} aria-controls={`graph-${tab}-panel`} tabIndex={activeTab === tab ? 0 : -1}
          onClick={() => onTabChange(tab)}
          onKeyDown={event => {
            if (["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) {
              event.preventDefault();
              const next = event.key === "Home" ? "chat" : event.key === "End" ? "inspector" : tabs.find(item => item !== tab);
              onTabChange(next);
              document.getElementById(`graph-${next}-tab`)?.focus();
            }
          }}>
          {tab === "chat" ? "Chat" : "Inspector"}
          {tab === "inspector" && inspected ? <i className="graph-inspector-indicator" aria-label="Properties available" /> : null}
        </button>)}
      </div>
    </header>
    <div className="graph-dock-chat" id="graph-chat-panel" role="tabpanel" aria-labelledby="graph-chat-tab" hidden={activeTab !== "chat"}>{chat}</div>
    <div className="graph-dock-inspector" id="graph-inspector-panel" role="tabpanel" aria-labelledby="graph-inspector-tab" hidden={activeTab !== "inspector"}>{inspector}</div>
  </aside>;
}
