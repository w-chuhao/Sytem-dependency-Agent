import { NVL } from "@neo4j-nvl/base";
import { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const NBA_PROTOCOL_OPTIONS = ["Rivals", "Non-Rivals", "Teammates"];
const NBA_SYSTEM_TYPE_OPTIONS = ["All-Star", "Non All-Star"];
const QUERY_MODE_OPTIONS = [
  { value: "impact-analysis", label: "Affected systems" },
  { value: "root-cause-analysis", label: "Possible root causes" },
  { value: "edges-by-protocol", label: "Edges by protocol" },
  { value: "systems-by-type", label: "Systems by type" }
];

function readGraphTheme() {
  const root = getComputedStyle(document.documentElement);
  const get = (name, fallback) => root.getPropertyValue(name).trim() || fallback;
  const getNum = (name, fallback) => {
    const raw = root.getPropertyValue(name).trim();
    const value = Number(raw);
    return Number.isFinite(value) ? value : fallback;
  };

  return {
    nodeAccent: get("--graph-node-accent", "#cf9f33"),
    nodeDefault: get("--graph-node-default", "#7ab6ff"),
    nodeSelected: get("--graph-node-selected", "#0e2f56"),
    nodeAffected: get("--graph-node-affected", "#dc5b3f"),
    edgeDefault: get("--graph-edge-default", "#8aa0bd"),
    edgeAffected: get("--graph-edge-affected", "#1f5eff"),
    canvasBg: get("--graph-canvas-bg", "#f6f8fc"),
    panelBg: get("--graph-panel-bg", "#fffdfa"),
    nodeRadius: getNum("--graph-node-radius", 34),
    nodeCaption: getNum("--graph-node-caption", 12),
    edgeCaption: getNum("--graph-edge-caption", 10),
    edgeWidth: getNum("--graph-edge-width", 2),
    edgeWidthActive: getNum("--graph-edge-width-active", 4)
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

function getEdgeStatus({ edge, queryMode, protocolEdgeSet, inspected }) {
  if (inspected?.type === "edge" && inspected.title === `${edge.from} -> ${edge.to}`) {
    return "selected";
  }

  if (queryMode === "edges-by-protocol" && protocolEdgeSet.has(`${edge.from}->${edge.to}`)) {
    return "affected";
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
  const graphContainerRef = useRef(null);
  const nvlRef = useRef(null);
  const controlsRef = useRef(null);
  const searchInputRef = useRef(null);
  const graphTheme = useState(() => readGraphTheme())[0];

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
    fetch(`http://localhost:3001/api/graph/affected/${selected}`)
      .then(r => r.json())
      .then(data => setAffected(data.affected || []))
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

  const affectedSet = useMemo(() => new Set(affected), [affected]);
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

  const protocolEdgeSet = useMemo(
    () => new Set(protocolEdges.map(edge => `${edge.fromSystem}->${edge.toSystem}`)),
    [protocolEdges]
  );
  const typedSystemSet = useMemo(() => new Set(typedSystems), [typedSystems]);
  const nodeLookup = useMemo(
    () => new Map(graph.nodes.map(node => [node.id, node])),
    [graph.nodes]
  );
  const edgeLookup = useMemo(
    () => new Map(graph.edges.map(edge => [`${edge.from}->${edge.to}`, edge])),
    [graph.edges]
  );
  const neighborsByNode = useMemo(() => {
    const neighbors = new Map();
    for (const node of graph.nodes) {
      neighbors.set(node.id, new Set([node.id]));
    }
    for (const edge of graph.edges) {
      if (!neighbors.has(edge.from)) neighbors.set(edge.from, new Set([edge.from]));
      if (!neighbors.has(edge.to)) neighbors.set(edge.to, new Set([edge.to]));
      neighbors.get(edge.from).add(edge.to);
      neighbors.get(edge.from).add(edge.from);
      neighbors.get(edge.to).add(edge.from);
      neighbors.get(edge.to).add(edge.to);
    }
    return neighbors;
  }, [graph.edges, graph.nodes]);

  const nvlNodes = useMemo(
    () =>
      graph.nodes.map(node => {
        const status = getNodeStatus({
          id: node.id,
          selected,
          queryMode,
          affectedSet,
          protocolNodeSet,
          typedSystemSet,
          rootCauseSet
        });
        const tier = getNodeTier(node.properties?.systemType);
        const color =
          status === "selected"
            ? graphTheme.nodeSelected
            : status === "affected"
              ? graphTheme.nodeAffected
              : tier === "all-star"
                ? graphTheme.nodeAccent
                : graphTheme.nodeDefault;

        return {
          id: node.id,
          caption: node.id,
          selected: status === "selected",
          color,
          size: graphTheme.nodeRadius,
          captionSize: graphTheme.nodeCaption
        };
      }),
    [
      affectedSet,
      graph.nodes,
      graphTheme.nodeAccent,
      graphTheme.nodeAffected,
      graphTheme.nodeCaption,
      graphTheme.nodeDefault,
      graphTheme.nodeRadius,
      graphTheme.nodeSelected,
      protocolNodeSet,
      queryMode,
      rootCauseSet,
      selected,
      typedSystemSet
    ]
  );

  const nvlRelationships = useMemo(
    () =>
      graph.edges.map(edge => {
        const status = getEdgeStatus({
          edge,
          queryMode,
          protocolEdgeSet,
          inspected
        });
        return {
          id: `${edge.from}->${edge.to}`,
          from: edge.from,
          to: edge.to,
          caption: edge.protocol || "AFFECTS",
          type: edge.protocol || "AFFECTS",
          selected: status === "selected",
          color: status === "affected" ? graphTheme.edgeAffected : graphTheme.edgeDefault,
          width: status === "affected" ? graphTheme.edgeWidthActive : graphTheme.edgeWidth,
          captionSize: graphTheme.edgeCaption
        };
      }),
    [
      graph.edges,
      graphTheme.edgeAffected,
      graphTheme.edgeCaption,
      graphTheme.edgeDefault,
      graphTheme.edgeWidth,
      graphTheme.edgeWidthActive,
      inspected,
      protocolEdgeSet,
      queryMode
    ]
  );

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

  function fitToNodeIds(nodeIds) {
    const nvl = nvlRef.current;
    if (!nvl || nodeIds.length === 0) return;
    if (typeof nvl.fit === "function") {
      nvl.fit(nodeIds);
    }
  }

  function fitSelected() {
    if (selected) {
      const targetIds = Array.from(neighborsByNode.get(selected) || [selected]);
      fitToNodeIds(targetIds);
      return;
    }

    fitToNodeIds(graph.nodes.map(node => node.id));
  }

  function resetView() {
    const nvl = nvlRef.current;
    if (!nvl) return;
    if (typeof nvl.resetZoom === "function") {
      nvl.resetZoom();
    }
    if (typeof nvl.setPan === "function") {
      nvl.setPan(0, 0);
    }
    fitToNodeIds(graph.nodes.map(node => node.id));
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
    const container = graphContainerRef.current;
    if (!container || !graph.nodes.length) return undefined;

    container.innerHTML = "";
    const nvl = new NVL(container, nvlNodes, nvlRelationships, {
      layout: "d3Force",
      renderer: "canvas",
      disableTelemetry: true,
      disableWebWorkers: true,
      layoutOptions: {
        enableCytoscape: false
      },
      initialZoom: 0.9,
      allowDynamicMinZoom: true,
      styling: {
        defaultNodeColor: graphTheme.nodeDefault,
        defaultRelationshipColor: graphTheme.edgeDefault,
        nodeDefaultBorderColor: "#ffffff",
        selectedBorderColor: graphTheme.nodeSelected,
        selectedInnerBorderColor: "#ffffff",
        dropShadowColor: "rgba(14, 47, 86, 0.28)",

      }
    });

    const handleClick = event => {
      const hits = typeof nvl.getHits === "function" ? nvl.getHits(event) : null;
      const node = hits?.nodes?.[0];
      const relationship = hits?.relationships?.[0];

      if (node?.id) {
        setSelected(node.id);
        setSystemQuery(node.id);
        inspectNode(node.id);
        return;
      }

      if (relationship?.from && relationship?.to) {
        inspectEdge(relationship.from, relationship.to);
        return;
      }

      setInspected(null);
    };

    container.addEventListener("click", handleClick);
    nvlRef.current = nvl;
    fitToNodeIds(graph.nodes.map(node => node.id));

    return () => {
      container.removeEventListener("click", handleClick);
      if (typeof nvl.destroy === "function") {
        nvl.destroy();
      }
      if (nvlRef.current === nvl) {
        nvlRef.current = null;
      }
    };
  }, [graph.nodes.length]);

  useEffect(() => {
    const nvl = nvlRef.current;
    if (!nvl || !graph.nodes.length) return;

    if (typeof nvl.addAndUpdateElementsInGraph === "function") {
      nvl.addAndUpdateElementsInGraph(nvlNodes, nvlRelationships);
      return;
    }

    if (typeof nvl.addAndUpdateElements === "function") {
      nvl.addAndUpdateElements(nvlNodes, nvlRelationships);
    }
  }, [graph.nodes.length, nvlNodes, nvlRelationships]);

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
          <div className="graph-canvas">
            <div className="graph-viewport" ref={graphContainerRef} />
          </div>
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



