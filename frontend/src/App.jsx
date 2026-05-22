import { useEffect, useMemo, useRef, useState } from "react";
import { explainGraphContext, queryGraph } from "./api/aiApi.js";
import { createSystem, importDependenciesCsv } from "./api/graphApi.js";
import { ChatPanel } from "./components/ChatPanel.jsx";
import { CsvImportPanel } from "./components/CsvImportPanel.jsx";
import { GraphPanel } from "./components/GraphPanel.jsx";
import { ResultsPanel } from "./components/ResultsPanel.jsx";
import {
  NBA_PROTOCOL_OPTIONS,
  NBA_SYSTEM_TYPE_OPTIONS,
  QUERY_MODE_META,
  QUERY_MODE_OPTIONS
} from "./constants/graphOptions.js";
import { buildGraphElements } from "./graph/elements.js";
import { buildChatGraphAction } from "./graph/chatGraphAction.js";
import { GraphInspectionFactory } from "./graph/inspection.js";
import { buildGraphLayoutOptions } from "./graph/layout.js";
import { buildStylesheet } from "./graph/stylesheet.js";
import { readCyTheme } from "./graph/theme.js";
import { useGraphData } from "./hooks/useGraphData.js";
import { buildCsvFromImportRows } from "./utils/csvImportRows.js";
import { buildEdgePayload, createEmptyEdgeDraft } from "./utils/edgeDrafts.js";

/**
 * Counts the active result set for the currently selected query mode.
 */
function getActiveMatchCount({ queryMode, affected, rootCauses, protocolEdges, typedSystems }) {
  if (queryMode === "impact-analysis") {
    return affected.length;
  }

  if (queryMode === "root-cause-analysis") {
    return rootCauses.length;
  }

  if (queryMode === "edges-by-protocol") {
    return protocolEdges.length;
  }

  return typedSystems.length;
}

/**
 * Owns the main dependency-graph UI state and wires data, graph, import, and chat flows.
 */
function App() {
  const [queryMode, setQueryMode] = useState("impact-analysis");
  const [systemQuery, setSystemQuery] = useState("");
  const [protocolQuery, setProtocolQuery] = useState("");
  const [systemTypeQuery, setSystemTypeQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [selected, setSelected] = useState("");
  const [inspected, setInspected] = useState(null);
  const [createSystemId, setCreateSystemId] = useState("");
  const [createSystemType, setCreateSystemType] = useState(NBA_SYSTEM_TYPE_OPTIONS[0]);
  const [edgeDrafts, setEdgeDrafts] = useState([]);
  const [createStatus, setCreateStatus] = useState("");
  const [creating, setCreating] = useState(false);
  const [aiSummary, setAiSummary] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [chatQuestion, setChatQuestion] = useState("");
  const [chatPendingQuestion, setChatPendingQuestion] = useState("");
  const [chatHistory, setChatHistory] = useState([]);
  const [chatResult, setChatResult] = useState(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");
  const [csvText, setCsvText] = useState("");
  const [importFilename, setImportFilename] = useState("");
  const [importLoading, setImportLoading] = useState(false);
  const [importStatus, setImportStatus] = useState("");
  const [importError, setImportError] = useState("");
  const [importResult, setImportResult] = useState(null);
  const cyRef = useRef(null);
  const controlsRef = useRef(null);
  const searchInputRef = useRef(null);
  const cyTheme = useState(() => readCyTheme())[0];

  const {
    systems,
    graph,
    affected,
    rootCauses,
    protocolEdges,
    typedSystems,
    loading,
    error,
    setError,
    refreshAll
  } = useGraphData({ queryMode, selected, protocolQuery, systemTypeQuery });

  // Precompute lookup structures so inspection and highlighting stay cheap.
  const affectedSet = useMemo(() => new Set(affected), [affected]);
  const rootCauseSet = useMemo(
    () => new Set(rootCauses.map(item => item.systemId)),
    [rootCauses]
  );
  const protocolNodeSet = useMemo(() => {
    const ids = new Set();
    for (const edge of protocolEdges) {
      if (edge.fromSystem) ids.add(edge.fromSystem);
      if (edge.toSystem) ids.add(edge.toSystem);
    }
    return ids;
  }, [protocolEdges]);
  const typedSystemSet = useMemo(() => new Set(typedSystems), [typedSystems]);
  const nodeLookup = useMemo(
    () => new Map(graph.nodes.map(node => [node.id, node])),
    [graph.nodes]
  );
  const edgeLookup = useMemo(
    () => new Map(graph.edges.map(edge => [`${edge.from}->${edge.to}`, edge])),
    [graph.edges]
  );
  const inspectionFactory = useMemo(
    () => new GraphInspectionFactory({ nodeLookup, edgeLookup }),
    [edgeLookup, nodeLookup]
  );
  const filteredSystems = useMemo(() => {
    const query = systemQuery.trim().toLowerCase();

    if (!query) {
      return systems;
    }

    const matchingSystems = systems.filter(id => id.toLowerCase().includes(query));
    return matchingSystems;
  }, [systems, systemQuery]);
  const modeMeta = QUERY_MODE_META[queryMode];
  const isSystemSelectionMode =
    queryMode === "impact-analysis" || queryMode === "root-cause-analysis";
  const selectedSystemLabel =
    queryMode === "root-cause-analysis" ? "Failed system" : "Down system";
  const selectedResultsLabel =
    queryMode === "root-cause-analysis" ? "Possible root causes" : "Affected systems";
  const activeMatchCount = getActiveMatchCount({
    queryMode,
    affected,
    rootCauses,
    protocolEdges,
    typedSystems
  });

  // Build Cytoscape input data from the current graph and active highlight state.
  const elements = useMemo(
    () => buildGraphElements({
      graph,
      selected,
      queryMode,
      affectedSet,
      protocolNodeSet,
      typedSystemSet,
      rootCauseSet
    }),
    [affectedSet, graph, protocolNodeSet, queryMode, rootCauseSet, selected, typedSystemSet]
  );

  // Build Cytoscape styling once per theme read.
  const stylesheet = useMemo(() => buildStylesheet(cyTheme), [cyTheme]);

  /**
   * Shows the inspection panel for a graph node.
   */
  function inspectNode(id) {
    setInspected(inspectionFactory.node(id));
  }

  /**
   * Shows the inspection panel for a graph edge.
   */
  function inspectEdge(source, target) {
    setInspected(inspectionFactory.edge(source, target));
  }

  /**
   * Clears the current graph inspection details.
   */
  function clearInspection() {
    setInspected(null);
  }

  /**
   * Adds an editable dependency edge row to the create-system form.
   */
  function addEdgeDraft() {
    setEdgeDrafts(current => [...current, createEmptyEdgeDraft()]);
  }

  /**
   * Updates one field in an editable dependency edge row.
   */
  function updateEdgeDraft(edgeId, field, value) {
    setEdgeDrafts(current =>
      current.map(edge => (edge.id === edgeId ? { ...edge, [field]: value } : edge))
    );
  }

  /**
   * Removes an editable dependency edge row from the create-system form.
   */
  function removeEdgeDraft(edgeId) {
    setEdgeDrafts(current => current.filter(edge => edge.id !== edgeId));
  }

  /**
   * Validates the create-system form, persists the system, and refreshes graph data.
   */
  async function handleCreateSystem(event) {
    event.preventDefault();

    const systemId = createSystemId.trim();
    const systemType = createSystemType.trim();

    if (!systemId || !systemType) {
      setCreateStatus("Source system ID and source system type are required.");
      return;
    }

    const edges = buildEdgePayload(edgeDrafts);
    const invalidEdge = edges.some(edge => !edge.targetSystemId || !edge.protocol);
    if (invalidEdge) {
      setCreateStatus("Each relationship row needs a target system ID and protocol.");
      return;
    }

    setCreating(true);
    setCreateStatus("");
    setError("");

    try {
      await createSystem({ systemId, systemType, edges });
      await refreshAll();
      setCreateSystemId("");
      setCreateSystemType(NBA_SYSTEM_TYPE_OPTIONS[0]);
      setEdgeDrafts([]);
      setCreateStatus(
        edges.length
          ? `Saved ${systemId} and merged ${edges.length} relationship(s).`
          : `Saved ${systemId}.`
      );
    } catch (error) {
      setCreateStatus(error.message);
    } finally {
      setCreating(false);
    }
  }

  /**
   * Fits the graph viewport around the selected node or the full graph.
   */
  function fitSelected() {
    const cy = cyRef.current;
    if (!cy) return;

    if (selected) {
      const node = cy.getElementById(selected);
      if (node?.length) {
        cy.fit(node.closedNeighborhood(), 90);
        return;
      }
    }

    cy.fit(cy.elements(), 40);
  }

  /**
   * Restores the graph viewport to the default centered full-graph view.
   */
  function resetView() {
    const cy = cyRef.current;
    if (!cy) return;
    cy.fit(cy.elements(), 40);
    cy.zoom(1);
    cy.center();
  }

  /**
   * Fits the graph viewport around nodes highlighted by a chat action.
   */
  function fitGraphAction(action) {
    const cy = cyRef.current;
    if (!cy || !action) return;

    if (action.fit === "selected" && action.selected) {
      const node = cy.getElementById(action.selected);
      if (node?.length) {
        cy.fit(node.closedNeighborhood(), 90);
        return;
      }
    }

    if (action.fit === "nodes" && action.nodeIds?.length) {
      const collection = action.nodeIds
        .map(id => cy.getElementById(id))
        .filter(node => node?.length)
        .reduce((items, node) => items.union(node), cy.collection());

      if (collection.length) {
        cy.fit(collection.closedNeighborhood(), 90);
        return;
      }
    }

    cy.fit(cy.elements(), 40);
  }

  /**
   * Applies backend chat results to graph selection, filters, and viewport state.
   */
  function applyChatGraphAction(result) {
    const action = buildChatGraphAction(result);
    if (!action) return;

    if (action.type === "impact-analysis" || action.type === "root-cause-analysis") {
      setQueryMode(action.type);
      setSelected(action.selected);
      setSystemQuery(action.systemQuery);
      setProtocolQuery("");
      setSystemTypeQuery("");
      inspectNode(action.selected);
    } else if (action.type === "select-system") {
      setSelected(action.selected);
      setSystemQuery(action.systemQuery);
      inspectNode(action.selected);
    } else if (action.type === "systems-by-type") {
      setQueryMode("systems-by-type");
      setSelected("");
      setSystemQuery("");
      setProtocolQuery("");
      setSystemTypeQuery(action.systemTypeQuery);
      clearInspection();
    } else if (action.type === "edges-by-protocol") {
      setQueryMode("edges-by-protocol");
      setSelected("");
      setSystemQuery("");
      setProtocolQuery(action.protocolQuery);
      setSystemTypeQuery("");
      clearInspection();
    }

    window.setTimeout(() => fitGraphAction(action), 150);
  }

  // Collect the exact graph state visible in the UI and send it to the backend.
  // The browser never talks to Gemini directly, which keeps the API key out of
  // frontend code and lets the server control prompt construction.
  /**
   * Requests an AI explanation for the currently visible graph query results.
   */
  async function handleExplainResults() {
    setAiLoading(true);
    setAiError("");

    try {
      const data = await explainGraphContext({
        queryMode,
        selected,
        inspected,
        affected,
        rootCauses,
        protocolQuery,
        protocolEdges,
        systemTypeQuery,
        typedSystems
      });
      setAiSummary(data.text || "");
    } catch (error) {
      setAiError(error.message);
    } finally {
      setAiLoading(false);
    }
  }

  // Ask the backend graph chatbot without changing the current manual controls
  // or the existing graph exploration flow.
  // Share one request path between the normal chat submit action and the
  // candidate-pick action so both stay consistent.
  /**
   * Sends a graph-chat question and appends the user/assistant turns to history.
   */
  async function runGraphChat(question) {
    const trimmedQuestion = question.trim();
    if (!trimmedQuestion) {
      setChatError("Enter a question first.");
      return;
    }

    setChatPendingQuestion(trimmedQuestion);
    setChatQuestion("");
    setChatLoading(true);
    setChatError("");

    try {
      const data = await queryGraph({ question: trimmedQuestion, history: chatHistory });
      setChatResult(data);
      applyChatGraphAction(data);
      // Persist a compact conversation log so later turns can resolve follow-up
      // references like "it" or "what about root causes?" without changing the
      // existing graph controls or storing arbitrary long transcripts.
      setChatHistory(current => [
        ...current,
        { role: "user", message: trimmedQuestion },
        {
          role: "assistant",
          message: data.message || "",
          answer: data.answer || "",
          intent: data.intent || null,
          params: data.params || {}
        }
      ].slice(-12));
    } catch (error) {
      setChatError(error.message);
    } finally {
      setChatPendingQuestion("");
      setChatLoading(false);
    }
  }

  // Ask the backend graph chatbot without changing the current manual controls
  // or the existing graph exploration flow.
  /**
   * Submits the current chat input text.
   */
  async function handleGraphChat() {
    await runGraphChat(chatQuestion);
  }

  // Rerun the chatbot with one suggested node candidate when entity resolution
  // finds multiple likely matches.
  // Candidate buttons send back a suggested question that already contains the
  // resolved node ID, which lets the backend execute the intended graph query.
  /**
   * Runs a chat question selected from a follow-up suggestion.
   */
  async function handleSuggestedGraphChat(question) {
    await runGraphChat(question);
  }

  /**
   * Loads the selected CSV file into state so it can be previewed or imported.
   */
  async function handleCsvFileChange(event) {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    setImportFilename(file.name);
    setImportError("");

    try {
      const text = await file.text();
      setCsvText(text);
      setImportResult(null);
      setImportStatus(`Loaded ${file.name}.`);
    } catch {
      setImportError("Failed to read the selected CSV file.");
    }
  }

  /**
   * Updates the CSV text field and clears stale preview/import status.
   */
  function handleCsvTextChange(value) {
    setCsvText(value);
    setImportResult(null);
    setImportError("");
    setImportStatus("");
  }

  /**
   * Counts import preview rows that currently have validation issues.
   */
  function countRowsWithIssues(rows) {
    return rows.filter(row => row.issues?.length).length;
  }

  /**
   * Builds the status message for a raw CSV preview or apply request.
   */
  function buildCsvImportStatus(data, apply) {
    if (data.hasValidationErrors) {
      const issueCount = countRowsWithIssues(data.rows);
      return `Validation found issues in ${issueCount} row(s). Fix them before applying.`;
    }

    if (apply) {
      return `Imported ${data.importedCount} row(s); ${data.skippedCount} skipped.`;
    }

    return `Previewed ${data.parsedRowCount} row(s).`;
  }

  /**
   * Builds the status message after applying edited preview rows.
   */
  function buildEditedCsvImportStatus(data) {
    if (data.hasValidationErrors) {
      const issueCount = countRowsWithIssues(data.rows);
      return `Validation found issues in ${issueCount} row(s). Fix them before applying.`;
    }

    return `Imported ${data.importedCount} edited row(s); ${data.skippedCount} skipped.`;
  }

  /**
   * Sends CSV text to the import API and updates UI state from the response.
   */
  async function submitCsvImport(csvTextToImport, apply, buildStatusMessage) {
    setImportLoading(true);
    setImportError("");
    setImportStatus("");

    try {
      const data = await importDependenciesCsv({
        csvText: csvTextToImport,
        filename: importFilename,
        apply
      });

      setImportResult(data);
      setImportStatus(buildStatusMessage(data));

      if (apply && data.importedCount > 0) {
        await refreshAll();
      }
    } catch (error) {
      setImportError(error.message);
    } finally {
      setImportLoading(false);
    }
  }

  /**
   * Sends CSV text to the backend in preview or apply mode and updates import feedback.
   */
  async function runCsvImport(apply) {
    const trimmedCsv = csvText.trim();
    if (!trimmedCsv) {
      setImportError("Paste CSV content or load a CSV file first.");
      return;
    }

    await submitCsvImport(trimmedCsv, apply, data => buildCsvImportStatus(data, apply));
  }

  /**
   * Starts a preview run without writing dependency rows to the graph.
   */
  async function handlePreviewImport() {
    await runCsvImport(false);
  }

  /**
   * Starts an apply run that writes valid dependency rows to the graph.
   */
  async function handleApplyImport() {
    await runCsvImport(true);
  }

  /**
   * Applies inline edits to one preview row and regenerates the editable CSV text.
   */
  function handleUpdateImportRow(rowNumber, field, value) {
    setImportResult(current => {
      if (!current?.rows) {
        return current;
      }

      const rows = current.rows.map(row =>
        row.rowNumber === rowNumber
          ? {
              ...row,
              mapped: {
                ...row.mapped,
                [field]: value
              }
            }
          : row
      );

      return {
        ...current,
        rows,
        editableCsv: buildCsvFromImportRows(rows)
      };
    });
  }

  /**
   * Converts edited preview rows back to CSV and applies that edited import.
   */
  async function handleApplyEditedImport() {
    if (!importResult?.rows?.length) {
      setImportError("Preview a CSV file before applying edited rows.");
      return;
    }

    const editedCsv = buildCsvFromImportRows(importResult.rows);
    setCsvText(editedCsv);
    await submitCsvImport(editedCsv, true, buildEditedCsvImportStatus);
  }

  /**
   * Clears the loaded CSV text, filename, preview rows, and import messages.
   */
  function handleClearCsvImport() {
    setCsvText("");
    setImportFilename("");
    setImportResult(null);
    setImportError("");
    setImportStatus("Removed CSV import file and cleared preview.");
  }

  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || graph.nodes.length === 0) return;

    cy.layout(buildGraphLayoutOptions()).run();
  }, [graph.edges, graph.nodes, selected]);

  useEffect(() => {
    /**
     * Closes the system search dropdown when the user clicks outside controls.
     */
    function handleOutsideClick(event) {
      if (!controlsRef.current?.contains(event.target)) {
        setSearchOpen(false);
      }
    }

    // Close the search suggestion list when the user clicks outside the controls.
    document.addEventListener("mousedown", handleOutsideClick);
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
    };
  }, []);

  useEffect(() => {
    if (!selected) {
      setInspected(current => (current?.type === "edge" ? current : null));
      return;
    }

    const selectedNode = nodeLookup.get(selected);
    if (!selectedNode) return;

    // Keep the telemetry panel in sync with the current node selection.
    setInspected(current => {
      if (current?.type === "edge") {
        return current;
      }

      return inspectionFactory.node(selectedNode.id);
    });
  }, [inspectionFactory, nodeLookup, selected]);

  useEffect(() => {
    if (selected && isSystemSelectionMode) {
      setSearchOpen(false);
    }
  }, [isSystemSelectionMode, selected]);

  useEffect(() => {
    // The AI summary only describes one exact state of the graph. If the user
    // changes the selected node, filters, or result lists, clear the old model
    // output so the UI does not imply that it still matches the new state.
    setAiSummary("");
    setAiError("");
  }, [
    affected,
    inspected,
    protocolEdges,
    protocolQuery,
    queryMode,
    rootCauses,
    selected,
    systemTypeQuery,
    typedSystems
  ]);

  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    // Wire Cytoscape interactions back into React state.
    // Select and inspect the tapped graph node.
    const handleNodeTap = event => {
      const id = event.target.data("id");
      if (typeof id !== "string") return;
      setSelected(id);
      setSystemQuery(id);
      inspectNode(id);
    };

    // Inspect the tapped relationship without changing the selected node.
    const handleEdgeTap = event => {
      const source = event.target.data("source");
      const target = event.target.data("target");
      if (typeof source !== "string" || typeof target !== "string") return;
      inspectEdge(source, target);
    };

    // Clear inspection when the user taps empty graph canvas space.
    const handleCanvasTap = event => {
      if (event.target === cy) {
        clearInspection();
      }
    };

    cy.off("tap", "node", handleNodeTap);
    cy.off("tap", "edge", handleEdgeTap);
    cy.off("tap", handleCanvasTap);
    cy.on("tap", "node", handleNodeTap);
    cy.on("tap", "edge", handleEdgeTap);
    cy.on("tap", handleCanvasTap);

    return () => {
      cy.off("tap", "node", handleNodeTap);
      cy.off("tap", "edge", handleEdgeTap);
      cy.off("tap", handleCanvasTap);
    };
  }, [edgeLookup, nodeLookup]);

  return (
    <div className="page">
      <header className="hero">
        <div className="hero-copy">
          <div className="eyebrow">{modeMeta.eyebrow}</div>
          <h1>System Impact Matrix</h1>
          <p className="hero-title">{modeMeta.title}</p>
          <p className="hero-description">{modeMeta.description}</p>
        </div>
        <div className="hero-signal">
          <span className="signal-label">Graph uplink</span>
          <strong>{graph.nodes.length ? "Live" : "Booting"}</strong>
          <span>{graph.nodes.length} nodes indexed</span>
        </div>
      </header>

      <ChatPanel
        question={chatQuestion}
        pendingQuestion={chatPendingQuestion}
        history={chatHistory}
        setQuestion={setChatQuestion}
        onSubmit={handleGraphChat}
        onUseSuggestion={handleSuggestedGraphChat}
        loading={chatLoading}
        error={chatError}
        result={chatResult}
      />

      <div className="meta">
        <div className="legend">
          <span><i className="dot normal" />Normal</span>
          <span><i className="dot selected" />Selected system</span>
          <span><i className="dot affected" />Query match</span>
        </div>
        <div className="counts">
          <span><strong>{graph.nodes.length}</strong> systems</span>
          <span><strong>{graph.edges.length}</strong> links</span>
          <span><strong>{activeMatchCount}</strong> active matches</span>
          <span><strong>{selected || "None"}</strong> selection</span>
        </div>
      </div>

      {error ? <div className="error">{error}</div> : null}
      {loading ? <div className="status">Loading...</div> : null}

      <div className="layout">
        <GraphPanel
          graph={graph}
          elements={elements}
          stylesheet={stylesheet}
          cyRef={cyRef}
          fitSelected={fitSelected}
          resetView={resetView}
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
          onExplain={handleExplainResults}
          aiSummary={aiSummary}
          aiLoading={aiLoading}
          aiError={aiError}
        />
      </div>

      <CsvImportPanel
        csvText={csvText}
        setCsvText={handleCsvTextChange}
        importFilename={importFilename}
        onFileChange={handleCsvFileChange}
        onPreviewImport={handlePreviewImport}
        onApplyImport={handleApplyImport}
        onApplyEditedImport={handleApplyEditedImport}
        onUpdateImportRow={handleUpdateImportRow}
        onClearImport={handleClearCsvImport}
        importLoading={importLoading}
        importStatus={importStatus}
        importError={importError}
        importResult={importResult}
      />

    </div>
  );
}

export default App;


