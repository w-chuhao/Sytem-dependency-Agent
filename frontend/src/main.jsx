import { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import CytoscapeComponent from "react-cytoscapejs";
import "./style.css";

const NBA_PROTOCOL_OPTIONS = ["Rivals", "Non-Rivals", "Teammates"];
const NBA_SYSTEM_TYPE_OPTIONS = ["All-Star", "Non All-Star"];
const QUERY_MODE_OPTIONS = [
  { value: "impact-analysis", label: "Affected systems" },
  { value: "root-cause-analysis", label: "Possible root causes" },
  { value: "edges-by-protocol", label: "Edges by protocol" },
  { value: "systems-by-type", label: "Systems by type" }
];

// Insert wrap opportunities for long system IDs.
function formatNodeLabel(id) {
  return String(id)
    .replace(/-/g, "-\u200b")
    .replace(/_/g, "_\u200b")
    .replace(/\//g, "/\u200b");
}

// Read graph style tokens from CSS variables so styling is centralized in style.css.
function readCyTheme() {
  const root = getComputedStyle(document.documentElement);
  const get = (name, fallback) => root.getPropertyValue(name).trim() || fallback;
  const getNum = (name, fallback) => {
    const raw = root.getPropertyValue(name).trim();
    const n = Number(raw);
    return Number.isFinite(n) ? n : fallback;
  };

  return {
    nodeBg: get("--cy-node-bg", "#e3a33b"),
    nodeDefaultBg: get("--cy-node-default-bg", "#e7d34f"),
    nodeText: get("--cy-node-text", "#1b1b1b"),
    nodeSelectedBg: get("--cy-node-selected-bg", "#1f3a63"),
    nodeAffectedBg: get("--cy-node-affected-bg", "#d43a3a"),
    nodeHighlightText: get("--cy-node-highlight-text", "#ffffff"),
    edgeColor: get("--cy-edge-color", "#95a3b5"),
    nodeFontSize: getNum("--cy-node-font-size", 11),
    edgeFontSize: getNum("--cy-edge-font-size", 9),
    nodeSize: getNum("--cy-node-size", 96),
    labelMaxWidth: getNum("--cy-label-max-width", 78)
  };
}

function formatPropertyValue(value) {
  if (value === null) return "null";
  if (value === undefined) return "undefined";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function PropertyRows({ data }) {
  const entries = Object.entries(data || {});

  if (entries.length === 0) {
    return <div className="empty-properties">No properties available.</div>;
  }

  return (
    <dl className="property-list">
      {entries.map(([key, value]) => (
        <div className="property-row" key={key}>
          <dt>{key}</dt>
          <dd>{formatPropertyValue(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

function getNodeTier(systemType) {
  const normalized = String(systemType || "").trim().toLowerCase();
  if (!normalized) return "default";
  if (normalized.includes("non")) return "default";
  if (normalized.includes("all")) return "all-star";
  return "default";
}

function getNodeStatus({
  id,
  selected,
  queryMode,
  affectedSet,
  protocolNodeSet,
  typedSystemSet,
  rootCauseSet
}) {
  if (queryMode === "impact-analysis" || queryMode === "root-cause-analysis") {
    if (id === selected) return "selected";
    if (queryMode === "impact-analysis" && affectedSet.has(id)) return "affected";
    if (queryMode === "root-cause-analysis" && rootCauseSet.has(id)) return "affected";
    return "normal";
  }

  if (queryMode === "edges-by-protocol") {
    return protocolNodeSet.has(id) ? "affected" : "normal";
  }

  if (queryMode === "systems-by-type") {
    return typedSystemSet.has(id) ? "affected" : "normal";
  }

  return "normal";
}

function App() {
  const [systems, setSystems] = useState([]);
  const [queryMode, setQueryMode] = useState("impact-analysis");
  const [systemQuery, setSystemQuery] = useState("");
  const [protocolQuery, setProtocolQuery] = useState("");
  const [systemTypeQuery, setSystemTypeQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [selected, setSelected] = useState("");
  const [affected, setAffected] = useState([]);
  const [rootCauses, setRootCauses] = useState([]);
  const [protocolEdges, setProtocolEdges] = useState([]);
  const [typedSystems, setTypedSystems] = useState([]);
  const [inspected, setInspected] = useState(null);
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [cyInstance, setCyInstance] = useState(null);
  const cyRef = useRef(null);
  const controlsRef = useRef(null);
  const searchInputRef = useRef(null);
  const cyTheme = useState(() => readCyTheme())[0];

  // Load system list for the dropdown on mount.
  useEffect(() => {
    fetch("http://localhost:3001/api/graph/systems")
      .then(r => r.json())
      .then(data => setSystems(data.systems || []))
      .catch(e => setError(e.message));
  }, []);

  // Load the full graph once so it renders immediately.
  useEffect(() => {
    fetch("http://localhost:3001/api/graph/full")
      .then(r => r.json())
      .then(data =>
        setGraph({
          nodes: data.nodes || [],
          edges: data.edges || []
        })
      )
      .catch(e => setError(e.message));
  }, []);

  // Fetch affected systems when a selection changes.
  useEffect(() => {
    if (queryMode !== "impact-analysis") {
      setAffected([]);
      return;
    }

    if (!selected) {
      setAffected([]);
      return;
    }

    setLoading(true);
    setError("");
    // Fetch affected list for the summary panel.
    const affectedReq = fetch(
      `http://localhost:3001/api/graph/affected/${selected}`
    )
      .then(r => r.json())
      .then(data => setAffected(data.affected || []));

    Promise.all([affectedReq])
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [queryMode, selected]);

  useEffect(() => {
    if (queryMode !== "root-cause-analysis") {
      setRootCauses([]);
      return;
    }

    if (!selected) {
      setRootCauses([]);
      return;
    }

    setLoading(true);
    setError("");
    fetch(`http://localhost:3001/api/graph/root-causes/${encodeURIComponent(selected)}`)
      .then(r => r.json())
      .then(data => setRootCauses(data.rootCauses || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [queryMode, selected]);

  useEffect(() => {
    if (queryMode !== "edges-by-protocol") {
      setProtocolEdges([]);
      return;
    }

    const protocol = protocolQuery.trim();
    if (!protocol) {
      setProtocolEdges([]);
      return;
    }

    setLoading(true);
    setError("");
    fetch(`http://localhost:3001/api/graph/edges/protocol/${encodeURIComponent(protocol)}`)
      .then(r => r.json())
      .then(data => setProtocolEdges(data.edges || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [protocolQuery, queryMode]);

  useEffect(() => {
    if (queryMode !== "systems-by-type") {
      setTypedSystems([]);
      return;
    }

    const systemType = systemTypeQuery.trim();
    if (!systemType) {
      setTypedSystems([]);
      return;
    }

    setLoading(true);
    setError("");
    fetch(`http://localhost:3001/api/graph/systems/type/${encodeURIComponent(systemType)}`)
      .then(r => r.json())
      .then(data => setTypedSystems(data.systems || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [queryMode, systemTypeQuery]);

  // Convert API nodes/edges into Cytoscape elements.
  const affectedSet = new Set(affected);
  const rootCauseSet = useMemo(
    () => new Set(rootCauses.map(item => item.systemId)),
    [rootCauses]
  );
  const isSystemSelectionMode =
    queryMode === "impact-analysis" || queryMode === "root-cause-analysis";
  const selectedSystemLabel =
    queryMode === "root-cause-analysis" ? "Failed system" : "Down system";
  const selectedResultsLabel =
    queryMode === "root-cause-analysis" ? "Possible root causes" : "Affected systems";
  // Keep dropdown usable on large datasets by filtering IDs client-side.
  const filteredSystems = useMemo(() => {
    const q = systemQuery.trim().toLowerCase();
    if (!q) return systems;
    return systems.filter(id => id.toLowerCase().includes(q));
  }, [systems, systemQuery]);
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

  const elements = [
    ...graph.nodes.map(n => ({
      data: {
        id: n.id,
        label: formatNodeLabel(n.id),
        nodeTier: getNodeTier(n.properties?.systemType),
        properties: n.properties || {},
        status: getNodeStatus({
          id: n.id,
          selected,
          queryMode,
          affectedSet,
          protocolNodeSet,
          typedSystemSet,
          rootCauseSet
        })
      }
    })),
    ...graph.edges.map(e => ({
      data: {
        id: `${e.from}->${e.to}`,
        source: e.from,
        target: e.to,
        label: e.protocol || "AFFECTS",
        protocol: e.protocol || "AFFECTS",
        protocal: e.protocal || "",
        propagate: typeof e.propagate === "boolean" ? e.propagate : true,
        properties: e.properties || {}
      }
    }))
  ];

  // Re-run layout after elements change so nodes are positioned visibly.
  useEffect(() => {
    if (!cyRef.current || elements.length === 0) return;
    cyRef.current.layout({
      name: "cose",
      fit: true,
      padding: 24,
      animate: false,
      randomize: true
    }).run();
  }, [elements]);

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
        propagate:
          typeof edge?.propagate === "boolean" ? edge.propagate : true,
        ...(edge?.properties || {})
      }
    });
  }

  function fitSelected() {
    const cy = cyRef.current;
    if (!cy) return;

    // Focus selected node plus directly connected neighbors for context.
    if (selected) {
      const node = cy.getElementById(selected);
      if (node?.length) {
        cy.fit(node.closedNeighborhood(), 90);
        return;
      }
    }

    cy.fit(cy.elements(), 40);
  }

  function resetView() {
    const cy = cyRef.current;
    if (!cy) return;
    // Restore a neutral camera view over the whole graph.
    cy.fit(cy.elements(), 40);
    cy.zoom(1);
    cy.center();
  }

  useEffect(() => {
    function handleOutsideClick(event) {
      if (!controlsRef.current?.contains(event.target)) {
        setSearchOpen(false);
      }
    }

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
    // Close suggestions after any committed system selection.
    if (selected && isSystemSelectionMode) {
      setSearchOpen(false);
    }
  }, [isSystemSelectionMode, selected]);

  useEffect(() => {
    if (!cyInstance) return;

    const handleNodeTap = evt => {
      const id = evt.target.data("id");
      if (typeof id !== "string") return;
      setSelected(id);
      setSystemQuery(id);
      inspectNode(id);
    };

    const handleEdgeTap = evt => {
      const source = evt.target.data("source");
      const target = evt.target.data("target");
      if (typeof source !== "string" || typeof target !== "string") return;
      inspectEdge(source, target);
    };

    const handleCanvasTap = evt => {
      if (evt.target === cyInstance) {
        setInspected(null);
      }
    };

    cyInstance.off("tap", "node", handleNodeTap);
    cyInstance.off("tap", "edge", handleEdgeTap);
    cyInstance.off("tap", handleCanvasTap);
    cyInstance.on("tap", "node", handleNodeTap);
    cyInstance.on("tap", "edge", handleEdgeTap);
    cyInstance.on("tap", handleCanvasTap);

    return () => {
      cyInstance.off("tap", "node", handleNodeTap);
      cyInstance.off("tap", "edge", handleEdgeTap);
      cyInstance.off("tap", handleCanvasTap);
    };
  }, [cyInstance, edgeLookup, nodeLookup]);

  return (
    <div className="page">
      <div className="topbar">
        <h1>System Impact</h1>
        <div className="controls" ref={controlsRef}>
          <label className="field field-compact">
            <span>Query type</span>
            <select
              value={queryMode}
              onChange={e => {
                setQueryMode(e.target.value);
                setSearchOpen(false);
              }}
            >
              {QUERY_MODE_OPTIONS.map(option => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </label>
          {isSystemSelectionMode ? (
            <label className="field">
              <span>{selectedSystemLabel}</span>
              <input
                type="search"
                placeholder="Search and select a system ID"
                value={systemQuery}
                onChange={e => {
                  setSystemQuery(e.target.value);
                  setSearchOpen(true);
                }}
                onFocus={() => setSearchOpen(true)}
                onKeyDown={e => {
                  if (e.key === "Enter" && filteredSystems.length > 0) {
                    e.preventDefault();
                    const first = filteredSystems[0];
                    setSelected(first);
                    setSystemQuery(first);
                    inspectNode(first);
                    setSearchOpen(false);
                    searchInputRef.current?.blur();
                  }
                }}
                ref={searchInputRef}
              />
              {searchOpen ? (
                <div className="system-options" role="listbox" aria-label="System suggestions">
                  <button
                    type="button"
                    className={`system-option${selected === "" ? " active" : ""}`}
                    onMouseDown={e => e.preventDefault()}
                    onClick={() => {
                      setSelected("");
                      setSystemQuery("");
                      setInspected(null);
                      setSearchOpen(false);
                      searchInputRef.current?.blur();
                    }}
                  >
                    Select a system
                  </button>
                  {filteredSystems.length === 0 ? (
                    <div className="system-empty">No matching systems.</div>
                  ) : (
                    filteredSystems.map(id => (
                      <button
                        key={id}
                        type="button"
                        className={`system-option${selected === id ? " active" : ""}`}
                        onMouseDown={e => e.preventDefault()}
                        onClick={() => {
                          setSelected(id);
                          setSystemQuery(id);
                          inspectNode(id);
                          setSearchOpen(false);
                          searchInputRef.current?.blur();
                        }}
                      >
                        {id}
                      </button>
                    ))
                  )}
                </div>
              ) : null}
            </label>
          ) : null}
          {queryMode === "edges-by-protocol" ? (
            <label className="field">
              <span>Protocol</span>
              <select
                value={protocolQuery}
                onChange={e => setProtocolQuery(e.target.value)}
              >
                <option value="">Select a relationship type</option>
                {NBA_PROTOCOL_OPTIONS.map(option => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
          {queryMode === "systems-by-type" ? (
            <label className="field">
              <span>System type</span>
              <select
                value={systemTypeQuery}
                onChange={e => setSystemTypeQuery(e.target.value)}
              >
                <option value="">Select a player type</option>
                {NBA_SYSTEM_TYPE_OPTIONS.map(option => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
        </div>
      </div>

      <div className="meta">
        <div className="legend">
          <span><i className="dot normal" />Normal</span>
          <span><i className="dot selected" />Selected system</span>
          <span><i className="dot affected" />Query match</span>
        </div>
        <div className="counts">
          <span>Total systems: {graph.nodes.length}</span>
          <span>Affected: {affected.length}</span>
          <span>Possible roots: {rootCauses.length}</span>
          <span>Protocol matches: {protocolEdges.length}</span>
          <span>Type matches: {typedSystems.length}</span>
          <span>Selected: {selected || "None"}</span>
        </div>
      </div>

      {error ? <div className="error">{error}</div> : null}
      {loading ? <div className="status">Loading…</div> : null}

      <div className="layout">
        <div className="graph">
          <div className="graph-head">
            <h2>Dependency graph</h2>
            <div className="graph-actions">
              <button type="button" onClick={fitSelected} disabled={!graph.nodes.length}>
                Fit selected
              </button>
              <button type="button" onClick={resetView} disabled={!graph.nodes.length}>
                Reset view
              </button>
            </div>
          </div>
          {/* Cytoscape renders a draggable graph from nodes + edges. */}
          <CytoscapeComponent
            elements={elements}
            // Use a force-directed layout so nodes start separated.
            layout={{ name: "cose", fit: true, padding: 24, animate: false, randomize: true }}
            className="graph-canvas"
            stylesheet={[
              {
                selector: "node",
                style: {
                  "background-color": cyTheme.nodeDefaultBg,
                  label: "data(label)",
                  "text-valign": "center",
                  "text-halign": "center",
                  "text-wrap": "wrap",
                  "text-max-width": `${cyTheme.labelMaxWidth}px`,
                  color: cyTheme.nodeText,
                  "font-size": `${cyTheme.nodeFontSize}px`,
                  width: cyTheme.nodeSize,
                  height: cyTheme.nodeSize
                }
              },
              {
                selector: "node[nodeTier = 'all-star']",
                style: {
                  "background-color": cyTheme.nodeBg
                }
              },
              {
                selector: "node[status = 'selected']",
                style: {
                  "background-color": cyTheme.nodeSelectedBg,
                  color: cyTheme.nodeHighlightText,
                  "font-weight": "700"
                }
              },
              {
                selector: "node[status = 'affected']",
                style: {
                  "background-color": cyTheme.nodeAffectedBg,
                  color: cyTheme.nodeHighlightText,
                  "font-weight": "700"
                }
              },
              {
                selector: "edge",
                style: {
                  label: "data(label)",
                  "curve-style": "bezier",
                  "target-arrow-shape": "triangle",
                  "target-arrow-color": cyTheme.edgeColor,
                  "line-color": cyTheme.edgeColor,
                  "font-size": `${cyTheme.edgeFontSize}px`,
                  "text-rotation": "autorotate",
                  "text-margin-y": -8
                }
              }
            ]}
            cy={cy => {
              cyRef.current = cy;
              setCyInstance(cy);
            }}
          />
        </div>

        <div className="results">
          <h2>Details</h2>
          {inspected ? (
            <div className="relationship">
              <h3>{inspected.type === "node" ? "Selected node" : "Selected edge"}</h3>
              <div><strong>Name:</strong> {inspected.title}</div>
              <PropertyRows data={inspected.properties} />
            </div>
          ) : (
            <div className="status">Click a node or edge to inspect its properties.</div>
          )}
          {queryMode === "impact-analysis" ? (
            <>
              <h2 className="results-subtitle">{selectedResultsLabel}</h2>
              {selected && affected.length === 0 && !loading ? (
                <div className="status">No affected systems found.</div>
              ) : null}
              <ul>
                {affected.map(id => (
                  <li key={id}>{id}</li>
                ))}
              </ul>
            </>
          ) : null}
          {queryMode === "root-cause-analysis" ? (
            <>
              <h2 className="results-subtitle">{selectedResultsLabel}</h2>
              {selected && rootCauses.length === 0 && !loading ? (
                <div className="status">No possible root causes found.</div>
              ) : null}
              <ul>
                {rootCauses.map(item => (
                  <li key={item.systemId}>
                    {item.systemId} (min hops: {item.minHops})
                  </li>
                ))}
              </ul>
            </>
          ) : null}
          {queryMode === "edges-by-protocol" ? (
            <>
              <h2 className="results-subtitle">Protocol-matched edges</h2>
              {protocolQuery.trim() && protocolEdges.length === 0 && !loading ? (
                <div className="status">No edges found for that protocol.</div>
              ) : null}
              <ul>
                {protocolEdges.map(edge => (
                  <li key={`${edge.fromSystem}->${edge.toSystem}`}>
                    {edge.fromSystem} {"->"} {edge.toSystem} ({edge.protocol})
                  </li>
                ))}
              </ul>
            </>
          ) : null}
          {queryMode === "systems-by-type" ? (
            <>
              <h2 className="results-subtitle">System type matches</h2>
              {systemTypeQuery.trim() && typedSystems.length === 0 && !loading ? (
                <div className="status">No systems found for that type.</div>
              ) : null}
              <ul>
                {typedSystems.map(id => (
                  <li key={id}>{id}</li>
                ))}
              </ul>
            </>
          ) : null}
        </div>
      </div>
    </div>
  );
}

const root = document.getElementById("app");
if (root) {
  createRoot(root).render(<App />);
}

export default App;
