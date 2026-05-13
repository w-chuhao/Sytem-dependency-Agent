import { useEffect, useMemo, useRef, useState } from "react";
import { explainGraphContext, queryGraph } from "./api/aiApi.js";
import { createSystem, importDependenciesCsv } from "./api/graphApi.js";
import { AddSystemForm } from "./components/AddSystemForm.jsx";
import { ChatPanel } from "./components/ChatPanel.jsx";
import { CsvImportPanel } from "./components/CsvImportPanel.jsx";
import { GraphPanel } from "./components/GraphPanel.jsx";
import { QueryControls } from "./components/QueryControls.jsx";
import { ResultsPanel } from "./components/ResultsPanel.jsx";
import {
  NBA_PROTOCOL_OPTIONS,
  NBA_SYSTEM_TYPE_OPTIONS,
  QUERY_MODE_META,
  QUERY_MODE_OPTIONS
} from "./constants/graphOptions.js";
import { buildGraphElements } from "./graph/elements.js";
import { buildStylesheet } from "./graph/stylesheet.js";
import { readCyTheme } from "./graph/theme.js";
import { useGraphData } from "./hooks/useGraphData.js";
import { buildEdgePayload, createEmptyEdgeDraft } from "./utils/edgeDrafts.js";

// Main page container. This file coordinates state and passes smaller pieces down to components.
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
  const filteredSystems = useMemo(() => {
    const query = systemQuery.trim().toLowerCase();
    if (!query) return systems;
    return systems.filter(id => id.toLowerCase().includes(query));
  }, [systems, systemQuery]);
  const modeMeta = QUERY_MODE_META[queryMode];
  const isSystemSelectionMode =
    queryMode === "impact-analysis" || queryMode === "root-cause-analysis";
  const selectedSystemLabel =
    queryMode === "root-cause-analysis" ? "Failed system" : "Down system";
  const selectedResultsLabel =
    queryMode === "root-cause-analysis" ? "Possible root causes" : "Affected systems";
  const activeMatchCount =
    queryMode === "impact-analysis"
      ? affected.length
      : queryMode === "root-cause-analysis"
        ? rootCauses.length
        : queryMode === "edges-by-protocol"
          ? protocolEdges.length
          : typedSystems.length;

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

  // Show one node's properties in the telemetry panel.
  function inspectNode(id) {
    const node = nodeLookup.get(id);
    setInspected({
      type: "node",
      title: id,
      properties: {
        systemId: id,
        ...(node?.properties || {})
      }
    });
  }

  // Show one edge's properties in the telemetry panel.
  function inspectEdge(source, target) {
    const edge = edgeLookup.get(`${source}->${target}`);
    setInspected({
      type: "edge",
      title: `${source} -> ${target}`,
      properties: {
        source,
        target,
        protocol: edge?.protocol || "AFFECTS",
        protocal: edge?.protocal || "",
        propagate: typeof edge?.propagate === "boolean" ? edge.propagate : true,
        ...(edge?.properties || {})
      }
    });
  }

  // Clear telemetry when the user clicks empty canvas or resets the search selection.
  function clearInspection() {
    setInspected(null);
  }

  // Add one new relationship row to the form.
  function addEdgeDraft() {
    setEdgeDrafts(current => [...current, createEmptyEdgeDraft()]);
  }

  // Update a single field in one relationship row.
  function updateEdgeDraft(edgeId, field, value) {
    setEdgeDrafts(current =>
      current.map(edge => (edge.id === edgeId ? { ...edge, [field]: value } : edge))
    );
  }

  // Remove one relationship row from the form.
  function removeEdgeDraft(edgeId) {
    setEdgeDrafts(current => current.filter(edge => edge.id !== edgeId));
  }

  // Submit the source node plus any optional outgoing edges to the backend.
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

  // Fit the graph to the selected node and its immediate neighborhood.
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

  // Reset the graph camera to the full topology.
  function resetView() {
    const cy = cyRef.current;
    if (!cy) return;
    cy.fit(cy.elements(), 40);
    cy.zoom(1);
    cy.center();
  }

  // Collect the exact graph state visible in the UI and send it to the backend.
  // The browser never talks to Gemini directly, which keeps the API key out of
  // frontend code and lets the server control prompt construction.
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
  async function runGraphChat(question) {
    const trimmedQuestion = question.trim();
    if (!trimmedQuestion) {
      setChatError("Enter a question first.");
      return;
    }

    setChatLoading(true);
    setChatError("");

    try {
      const data = await queryGraph({ question: trimmedQuestion, history: chatHistory });
      setChatResult(data);
      setChatQuestion("");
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
      setChatQuestion(trimmedQuestion);
      setChatError(error.message);
    } finally {
      setChatLoading(false);
    }
  }

  // Ask the backend graph chatbot without changing the current manual controls
  // or the existing graph exploration flow.
  async function handleGraphChat() {
    await runGraphChat(chatQuestion);
  }

  // Rerun the chatbot with one suggested node candidate when entity resolution
  // finds multiple likely matches.
  // Candidate buttons send back a suggested question that already contains the
  // resolved node ID, which lets the backend execute the intended graph query.
  async function handleSuggestedGraphChat(question) {
    await runGraphChat(question);
  }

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

  function handleCsvTextChange(value) {
    setCsvText(value);
    setImportResult(null);
    setImportError("");
    setImportStatus("");
  }

  async function runCsvImport(apply) {
    const trimmedCsv = csvText.trim();
    if (!trimmedCsv) {
      setImportError("Paste CSV content or load a CSV file first.");
      return;
    }

    setImportLoading(true);
    setImportError("");
    setImportStatus("");

    try {
      const data = await importDependenciesCsv({
        csvText: trimmedCsv,
        filename: importFilename,
        apply
      });

      setImportResult(data);
      setImportStatus(
        data.hasValidationErrors
          ? `Validation found issues in ${data.rows.filter(row => row.issues?.length).length} row(s). Fix them before applying.`
          : apply
          ? `Imported ${data.importedCount} row(s); ${data.skippedCount} skipped.`
          : `Previewed ${data.parsedRowCount} row(s).`
      );

      if (apply && data.importedCount > 0) {
        await refreshAll();
      }
    } catch (error) {
      setImportError(error.message);
    } finally {
      setImportLoading(false);
    }
  }

  async function handlePreviewImport() {
    await runCsvImport(false);
  }

  async function handleApplyImport() {
    await runCsvImport(true);
  }

  function buildCsvFromImportRows(rows) {
    const headers = [
      "source_system_id",
      "target_system_id",
      "source_system_type",
      "protocol",
      "propagate"
    ];
    const escapeCell = value => {
      const text = String(value ?? "");
      return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, "\"\"")}"` : text;
    };

    return [
      headers.join(","),
      ...rows.map(row => {
        const mapped = row.mapped || {};
        return [
          mapped.sourceSystemId,
          mapped.targetSystemId,
          mapped.sourceSystemType,
          mapped.protocol,
          typeof mapped.propagate === "boolean" ? String(mapped.propagate) : mapped.propagate
        ].map(escapeCell).join(",");
      })
    ].join("\n");
  }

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

  async function handleApplyEditedImport() {
    if (!importResult?.rows?.length) {
      setImportError("Preview a CSV file before applying edited rows.");
      return;
    }

    const editedCsv = buildCsvFromImportRows(importResult.rows);
    setCsvText(editedCsv);
    setImportLoading(true);
    setImportError("");
    setImportStatus("");

    try {
      const data = await importDependenciesCsv({
        csvText: editedCsv,
        filename: importFilename,
        apply: true
      });

      setImportResult(data);
      setImportStatus(
        data.hasValidationErrors
          ? `Validation found issues in ${data.rows.filter(row => row.issues?.length).length} row(s). Fix them before applying.`
          : `Imported ${data.importedCount} edited row(s); ${data.skippedCount} skipped.`
      );

      if (data.importedCount > 0) {
        await refreshAll();
      }
    } catch (error) {
      setImportError(error.message);
    } finally {
      setImportLoading(false);
    }
  }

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

    // Tune COSE as an actual force layout: spread nodes more aggressively,
    // disable random starts, and give dense cores more room to settle.
    cy.layout({
      name: "cose",
      fit: true,
      padding: 72,
      animate: false,
      randomize: false,
      componentSpacing: 160,
      nodeRepulsion: node => {
        const id = node.data("id");
        const status = node.data("status");

        if (selected && id === selected) {
          return 22000;
        }

        if (status === "affected") {
          return 18000;
        }

        return 14000;
      },
      idealEdgeLength: edge => {
        const source = edge.data("source");
        const target = edge.data("target");
        return selected && (source === selected || target === selected) ? 180 : 145;
      },
      edgeElasticity: 90,
      nestingFactor: 0.8,
      gravity: 0.7,
      numIter: 1600,
      initialTemp: 140,
      coolingFactor: 0.96,
      minTemp: 1
    }).run();
  }, [graph.edges, graph.nodes, selected]);

  useEffect(() => {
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

      return {
        type: "node",
        title: selectedNode.id,
        properties: {
          systemId: selectedNode.id,
          ...(selectedNode.properties || {})
        }
      };
    });
  }, [nodeLookup, selected]);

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
    const handleNodeTap = event => {
      const id = event.target.data("id");
      if (typeof id !== "string") return;
      setSelected(id);
      setSystemQuery(id);
      inspectNode(id);
    };

    const handleEdgeTap = event => {
      const source = event.target.data("source");
      const target = event.target.data("target");
      if (typeof source !== "string" || typeof target !== "string") return;
      inspectEdge(source, target);
    };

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

      <QueryControls
        controlsRef={controlsRef}
        searchInputRef={searchInputRef}
        queryMode={queryMode}
        setQueryMode={setQueryMode}
        queryModeOptions={QUERY_MODE_OPTIONS}
        isSystemSelectionMode={isSystemSelectionMode}
        selectedSystemLabel={selectedSystemLabel}
        systemQuery={systemQuery}
        setSystemQuery={setSystemQuery}
        searchOpen={searchOpen}
        setSearchOpen={setSearchOpen}
        filteredSystems={filteredSystems}
        selected={selected}
        setSelected={setSelected}
        inspectNode={inspectNode}
        protocolQuery={protocolQuery}
        setProtocolQuery={setProtocolQuery}
        protocolOptions={NBA_PROTOCOL_OPTIONS}
        systemTypeQuery={systemTypeQuery}
        setSystemTypeQuery={setSystemTypeQuery}
        systemTypeOptions={NBA_SYSTEM_TYPE_OPTIONS}
        clearInspection={clearInspection}
      />

      <AddSystemForm
        createSystemId={createSystemId}
        setCreateSystemId={setCreateSystemId}
        createSystemType={createSystemType}
        setCreateSystemType={setCreateSystemType}
        systemTypeOptions={NBA_SYSTEM_TYPE_OPTIONS}
        edgeDrafts={edgeDrafts}
        addEdgeDraft={addEdgeDraft}
        updateEdgeDraft={updateEdgeDraft}
        removeEdgeDraft={removeEdgeDraft}
        protocolOptions={NBA_PROTOCOL_OPTIONS}
        handleCreateSystem={handleCreateSystem}
        creating={creating}
        createStatus={createStatus}
      />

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

      <ChatPanel
        question={chatQuestion}
        history={chatHistory}
        setQuestion={setChatQuestion}
        onSubmit={handleGraphChat}
        onUseSuggestion={handleSuggestedGraphChat}
        loading={chatLoading}
        error={chatError}
        result={chatResult}
      />
    </div>
  );
}

export default App;


