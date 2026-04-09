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

function formatNodeLabel(id) {
  return String(id)
    .replace(/-/g, "-\u200b")
    .replace(/_/g, "_\u200b")
    .replace(/\//g, "/\u200b");
}

function readCyTheme() {
  const root = getComputedStyle(document.documentElement);
  const get = (name, fallback) => root.getPropertyValue(name).trim() || fallback;
  const getNum = (name, fallback) => {
    const raw = root.getPropertyValue(name).trim();
    const n = Number(raw);
    return Number.isFinite(n) ? n : fallback;
  };

  return {
    nodeBg: get("--cy-node-bg", "#62ddff"),
    nodeDefaultBg: get("--cy-node-default-bg", "#f4f3df"),
    nodeText: get("--cy-node-text", "#102033"),
    nodeBrightText: get("--cy-node-bright-text", "#08141f"),
    nodeSelectedBg: get("--cy-node-selected-bg", "#d783ff"),
    nodeAffectedBg: get("--cy-node-affected-bg", "#ff6b5f"),
    nodeHighlightText: get("--cy-node-highlight-text", "#fff8ff"),
    edgeColor: get("--cy-edge-color", "#7fcfff"),
    nodeFontSize: getNum("--cy-node-font-size", 11),
    edgeFontSize: getNum("--cy-edge-font-size", 9),
    nodeSize: getNum("--cy-node-size", 104),
    labelMaxWidth: getNum("--cy-label-max-width", 82)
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

  useEffect(() => {
    fetch("http://localhost:3001/api/graph/systems")
      .then(r => r.json())
      .then(data => setSystems(data.systems || []))
      .catch(e => setError(e.message));
  }, []);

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
  const modeMeta = {
    "impact-analysis": {
      eyebrow: "Impact Scan",
      title: "Trace downstream dependency fallout",
      description:
        "Select a system to reveal the blast radius across dependent services."
    },
    "root-cause-analysis": {
      eyebrow: "Root Cause Search",
      title: "Map upstream failure origins",
      description:
        "Inspect probable origin systems and shortest-hop failure paths."
    },
    "edges-by-protocol": {
      eyebrow: "Link Filter",
      title: "Isolate relationships by protocol",
      description:
        "Reduce the graph to specific interaction types and inspect the connected systems."
    },
    "systems-by-type": {
      eyebrow: "Node Filter",
      title: "Focus on systems by classification",
      description:
        "Surface systems that share the same type profile inside the graph."
    }
  }[queryMode];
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
  const activeMatchCount =
    queryMode === "impact-analysis"
      ? affected.length
      : queryMode === "root-cause-analysis"
        ? rootCauses.length
        : queryMode === "edges-by-protocol"
          ? protocolEdges.length
          : typedSystems.length;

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

      <section className="control-deck">
        <div className="controls-heading">
          <h2>Query controls</h2>
          <p>Tune the graph, isolate signals, and inspect impacted systems in real time.</p>
        </div>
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
            <label className="field field-search">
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
      </section>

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
        <div className="graph">
          <div className="graph-head">
            <div>
              <h2>Dependency graph</h2>
              <p className="panel-caption">Interactive topology with live inspection and query highlighting.</p>
            </div>
            <div className="graph-actions">
              <button type="button" onClick={fitSelected} disabled={!graph.nodes.length}>
                Fit selected
              </button>
              <button type="button" onClick={resetView} disabled={!graph.nodes.length}>
                Reset view
              </button>
            </div>
          </div>
          <CytoscapeComponent
            elements={elements}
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
                  height: cyTheme.nodeSize,
                  "border-width": 2,
                  "border-color": "rgba(198, 236, 255, 0.62)",
                  "text-outline-width": 1,
                  "text-outline-color": "rgba(255, 255, 255, 0.2)"
                }
              },
              {
                selector: "node[nodeTier = 'all-star']",
                style: {
                  "background-color": cyTheme.nodeBg,
                  color: cyTheme.nodeBrightText,
                  "border-color": "rgba(120, 233, 255, 0.92)",
                  "text-outline-width": 1,
                  "text-outline-color": "rgba(220, 248, 255, 0.28)"
                }
              },
              {
                selector: "node[status = 'selected']",
                style: {
                  "background-color": cyTheme.nodeSelectedBg,
                  color: cyTheme.nodeHighlightText,
                  "font-weight": "700",
                  "border-width": 4,
                  "border-color": "rgba(255, 244, 255, 0.95)",
                  "text-outline-width": 1,
                  "text-outline-color": "rgba(97, 38, 113, 0.4)"
                }
              },
              {
                selector: "node[status = 'affected']",
                style: {
                  "background-color": cyTheme.nodeAffectedBg,
                  color: cyTheme.nodeHighlightText,
                  "font-weight": "700",
                  "border-width": 3,
                  "border-color": "rgba(255, 221, 216, 0.95)",
                  "text-outline-width": 1,
                  "text-outline-color": "rgba(120, 20, 20, 0.28)"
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
                  color: "#9ab6cc",
                  "text-background-color": "rgba(3, 9, 18, 0.72)",
                  "text-background-opacity": 1,
                  "text-background-padding": "2px",
                  "text-rotation": "autorotate",
                  "text-margin-y": -10,
                  width: 1.6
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
          <div className="results-head">
            <h2>Telemetry</h2>
            <p className="panel-caption">Node and edge properties update from graph interactions.</p>
          </div>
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
            <section className="results-section">
              <h2 className="results-subtitle">{selectedResultsLabel}</h2>
              {selected && affected.length === 0 && !loading ? (
                <div className="status">No affected systems found.</div>
              ) : null}
              <ul>
                {affected.map(id => (
                  <li key={id}>{id}</li>
                ))}
              </ul>
            </section>
          ) : null}
          {queryMode === "root-cause-analysis" ? (
            <section className="results-section">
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
            </section>
          ) : null}
          {queryMode === "edges-by-protocol" ? (
            <section className="results-section">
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
            </section>
          ) : null}
          {queryMode === "systems-by-type" ? (
            <section className="results-section">
              <h2 className="results-subtitle">System type matches</h2>
              {systemTypeQuery.trim() && typedSystems.length === 0 && !loading ? (
                <div className="status">No systems found for that type.</div>
              ) : null}
              <ul>
                {typedSystems.map(id => (
                  <li key={id}>{id}</li>
                ))}
              </ul>
            </section>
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






