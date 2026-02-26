import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import CytoscapeComponent from "react-cytoscapejs";
import "./style.css";

// Insert wrap opportunities for long system IDs (e.g. REPUBLIC-SINGAPORE-NAVY).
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

function App() {
  const [systems, setSystems] = useState([]);
  const [selected, setSelected] = useState("");
  const [affected, setAffected] = useState([]);
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const cyRef = useRef(null);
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
  }, [selected]);

  // Convert API nodes/edges into Cytoscape elements.
  const affectedSet = new Set(affected);
  const elements = [
    ...graph.nodes.map(n => ({
      data: {
        id: n.id,
        label: formatNodeLabel(n.id),
        status:
          n.id === selected
            ? "selected"
            : affectedSet.has(n.id)
            ? "affected"
            : "normal"
      }
    })),
    ...graph.edges.map(e => ({
      data: {
        id: `${e.from}->${e.to}`,
        source: e.from,
        target: e.to,
        label: e.protocol || "AFFECTS"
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

  return (
    <div className="page">
      <div className="topbar">
        <h1>System Impact</h1>
        <label className="field">
          <span>Down system</span>
          <select
            value={selected}
            onChange={e => setSelected(e.target.value)}
          >
            <option value="">Select a system</option>
            {systems.map(id => (
              <option key={id} value={id}>
                {id}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error ? <div className="error">{error}</div> : null}
      {loading ? <div className="status">Loading…</div> : null}

      <div className="layout">
        <div className="graph">
          <h2>Dependency graph</h2>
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
                  "background-color": cyTheme.nodeBg,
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
            }}
          />
        </div>

        <div className="results">
          <h2>Affected systems</h2>
          {selected && affected.length === 0 && !loading ? (
            <div className="status">No affected systems found.</div>
          ) : null}
          <ul>
            {affected.map(id => (
              <li key={id}>{id}</li>
            ))}
          </ul>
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
