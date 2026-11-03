import { ChatPanel } from "./chat/ChatPanel.js";
import { useRef, useState } from "react";
import { ChatSessionSelect } from "./chat/ChatSessionSelect.js";
import { GraphChatDock } from "./graph/GraphChatDock.js";
import { GraphPanel } from "./GraphPanel.js";
import { ResultsPanel } from "./ResultsPanel.js";

/**
 * Renders the primary graph route while keeping graph inspection and chat contextual.
 */
export function GraphWorkspace({
  graph,
  elements,
  stylesheet,
  cyRef,
  onCyReady,
  onClearSelectedSystem,
  onFocusSelectedSystem,
  onChatGraphAction,
  resetGraphState,
  inspected,
  queryMode,
  selected,
  loading,
  affected,
  rootCauses,
  protocolQuery,
  protocolEdges,
  systemTypeQuery,
  typedSystems,
  selectedResultsLabel,
  onExplain,
  aiSummary,
  aiLoading,
  aiError,
  activeMatchCount,
  error,
  chatQuestion,
  chatPendingQuestion,
  chatHistory,
  setChatQuestion,
  onGraphChat,
  onSuggestedGraphChat,
  chatLoading,
  chatError,
  chatResult,
  chatSessions,
  chatSessionsLoading,
  activeSessionId,
  onNewChat,
  onSelectChatSession
}) {
  const workspaceRef = useRef<HTMLElement>(null);
  const [activeTab, setActiveTab] = useState("chat");
  const [focusRequest, setFocusRequest] = useState(0);
  const selectedNode = graph.nodes.find(node => node.id === selected);
  const selectedName = String(selectedNode?.properties?.name || selected || "");
  const askAboutSelection = () => {
    if (!selected) return;
    setChatQuestion(`Which systems are affected by ${selected}?`);
    setActiveTab("chat");
    setFocusRequest(current => current + 1);
  };

  const openInspector = () => {
    setActiveTab("inspector");
    workspaceRef.current?.querySelector(".graph-chat-dock")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  return <main ref={workspaceRef} className="graph-workspace graph-workspace-docked">
    {error ? <div className="error" role="alert">{error}</div> : null}
    {loading ? <div className="graph-loading-status" role="status">Loading graph data…</div> : null}
    <div className="graph-chat-layout">
      <section className="graph-area">
        <section className="graph-status-row" aria-label="Graph summary">
          <div className="legend">
            <span><i className="dot internal" />Internal</span>
            <span><i className="dot external" />External</span>
            <span><i className="dot selected" />Down / selected</span>
            <span><i className="dot affected" />Affected</span>
          </div>
          <div className="counts"><span><strong>{activeMatchCount}</strong> active matches</span></div>
        </section>
        <GraphPanel graph={graph} elements={elements} stylesheet={stylesheet} cyRef={cyRef}
          onCyReady={onCyReady} resetGraphState={resetGraphState} inspected={inspected} selected={selected}
          onInspect={openInspector} />
      </section>
      <GraphChatDock activeTab={activeTab} onTabChange={setActiveTab} inspected={inspected}
        chat={<ChatPanel question={chatQuestion} pendingQuestion={chatPendingQuestion} history={chatHistory}
          setQuestion={setChatQuestion} onSubmit={onGraphChat} onUseSuggestion={onSuggestedGraphChat}
          loading={chatLoading} error={chatError} result={chatResult} showHeading={false}
          visible={activeTab === "chat"} focusRequest={focusRequest} selectedName={selectedName}
          onClearSelection={onClearSelectedSystem} onFocusSelected={selected ? onFocusSelectedSystem : undefined}
          onGraphAction={onChatGraphAction}
          sessionControls={<ChatSessionSelect sessions={chatSessions} activeSessionId={activeSessionId}
            loading={chatSessionsLoading} busy={chatLoading} onNewChat={onNewChat} onSelectSession={onSelectChatSession} />} />}
        inspector={<>
          {selected ? <button className="secondary-button graph-ask-selection" type="button" onClick={askAboutSelection}>Ask about this system</button> : null}
          <ResultsPanel inspected={inspected} queryMode={queryMode} selected={selected} loading={loading}
            affected={affected} rootCauses={rootCauses} protocolQuery={protocolQuery} protocolEdges={protocolEdges}
            systemTypeQuery={systemTypeQuery} typedSystems={typedSystems} selectedResultsLabel={selectedResultsLabel}
            onExplain={onExplain} aiSummary={aiSummary} aiLoading={aiLoading} aiError={aiError} />
        </>} />
    </div>
  </main>;
}
