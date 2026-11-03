import { useEffect, useMemo, useRef, useState } from "react";
import CytoscapeComponent from "react-cytoscapejs";
import { buildGraphLayoutOptions } from "../graph/layout.js";

/**
 * Renders the Cytoscape graph canvas and its reset control.
 */
export function GraphPanel({
  graph,
  elements,
  stylesheet,
  cyRef,
  resetGraphState,
  onCyReady,
  inspected,
  selected,
  onInspect
}) {
  const [cyInstance, setCyInstance] = useState(null);
  const layoutTimerRef = useRef(null);
  const initialLayout = useMemo(() => buildGraphLayoutOptions(), []);
  const containerRef = useRef<HTMLDivElement>(null);
  const layoutKey = useMemo(() => {
    const nodeIds = graph.nodes.map(node => node.id).sort();
    const edgeIds = graph.edges.map(edge => `${edge.from}->${edge.to}`).sort();
    return [...nodeIds, ...edgeIds].join("|");
  }, [graph.edges, graph.nodes]);

  useEffect(() => {
    if (!cyInstance || graph.nodes.length === 0) return undefined;

    const runLayout = () => {
      cyInstance.resize();
      cyInstance.layout(buildGraphLayoutOptions()).run();
    };

    const frameId = window.requestAnimationFrame(() => {
      runLayout();
      layoutTimerRef.current = window.setTimeout(runLayout, 120);
    });

    return () => {
      window.cancelAnimationFrame(frameId);
      if (layoutTimerRef.current) {
        window.clearTimeout(layoutTimerRef.current);
        layoutTimerRef.current = null;
      }
    };
  }, [cyInstance, graph.nodes.length, layoutKey]);

  // Resizing the dock must resize Cytoscape's renderer without moving the nodes.
  useEffect(() => {
    if (!cyInstance || !containerRef.current) return;
    const observer = new ResizeObserver(() => {
      if (!cyInstance.destroyed()) cyInstance.resize();
    });
    observer.observe(containerRef.current);
    return () => observer.disconnect();
  }, [cyInstance]);

  useEffect(() => {
    if (!cyInstance) return;
    return () => {
      if (cyRef.current === cyInstance) {
        cyRef.current = null;
        onCyReady?.(null);
      }
    };
  }, [cyInstance, cyRef, onCyReady]);

  return (
    <div className="graph" ref={containerRef}>
      <div className="graph-head">
        <div>
          <h2>Dependency graph</h2>
          <p className="panel-caption">Interactive topology with live inspection and query highlighting.</p>
        </div>
        <div className="graph-actions">
          <button type="button" onClick={resetGraphState} disabled={!graph.nodes.length}>
            Reset graph state
          </button>
        </div>
      </div>
      <CytoscapeComponent
        elements={elements}
        layout={initialLayout}
        className="graph-canvas"
        stylesheet={stylesheet}
        cy={cy => {
          cyRef.current = cy;
          onCyReady?.(cy);
          setCyInstance(current => (current === cy ? current : cy));
        }}
      />
      <div className="graph-selection-footer">
        <div><strong>{inspected?.properties?.name || inspected?.title || selected || "No system selected"}</strong>
          <p>{selected ? `Selected for investigation · ${selected}` : "Click a node or edge to inspect its properties."}</p></div>
        <button type="button" disabled={!inspected} onClick={onInspect}>Inspect properties →</button>
      </div>
    </div>
  );
}
