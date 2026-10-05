import { ChatPanel } from "./chat/ChatPanel.js";
import { ChatSessionList } from "./chat/ChatSessionList.js";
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
  fitSelected,
  resetView,
  resetGraphState,
  graphViewMode,
  onGraphViewModeChange,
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
  return (
    <main className="graph-workspace graph-workspace-with-sessions">
      <ChatSessionList
        sessions={chatSessions}
        activeSessionId={activeSessionId}
        loading={chatSessionsLoading}
        onNewChat={onNewChat}
        onSelectSession={onSelectChatSession}
      />

      <div className="graph-workspace-main">
        <section className="graph-status-row" aria-label="Graph summary">
          <div className="legend">
            <span><i className="dot web" />Web</span>
            <span><i className="dot app" />App</span>
            <span><i className="dot database" />Database</span>
            <span><i className="dot external" />External</span>
            <span><i className="dot normal" />Unclassified</span>
            <span><i className="dot selected" />Down / selected</span>
            <span><i className="dot affected" />Affected</span>
          </div>
          <div className="counts">
            <span><strong>{graph.nodes.length}</strong> systems</span>
            <span><strong>{graph.edges.length}</strong> links</span>
            <span><strong>{activeMatchCount}</strong> active matches</span>
          </div>
        </section>

        {error ? <div className="error">{error}</div> : null}
        {loading ? <div className="status">Loading graph data...</div> : null}

        <div className="graph-layout">
          <GraphPanel
            graph={graph}
            elements={elements}
            stylesheet={stylesheet}
            cyRef={cyRef}
            fitSelected={fitSelected}
            resetView={resetView}
            resetGraphState={resetGraphState}
            graphViewMode={graphViewMode}
            onGraphViewModeChange={onGraphViewModeChange}
          />
          <ResultsPanel
            inspected={inspected}
            queryMode={queryMode}
            selected={selected}
            loading={loading}
            affected={affected}
            rootCauses={rootCauses}
            protocolQuery={protocolQuery}
            protocolEdges={protocolEdges}
            systemTypeQuery={systemTypeQuery}
            typedSystems={typedSystems}
            selectedResultsLabel={selectedResultsLabel}
            onExplain={onExplain}
            aiSummary={aiSummary}
            aiLoading={aiLoading}
            aiError={aiError}
          />
        </div>

        <ChatPanel
          question={chatQuestion}
          pendingQuestion={chatPendingQuestion}
          history={chatHistory}
          setQuestion={setChatQuestion}
          onSubmit={onGraphChat}
          onUseSuggestion={onSuggestedGraphChat}
          loading={chatLoading}
          error={chatError}
          result={chatResult}
        />
      </div>
    </main>
  );
}
