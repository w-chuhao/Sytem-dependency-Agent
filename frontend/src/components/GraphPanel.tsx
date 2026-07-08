/**
 * Defines React UI components for graph panel.
 */
import { useEffect, useMemo, useRef, useState } from "react";
import CytoscapeComponent from "react-cytoscapejs";
import { applyStableLayoutSeed, buildGraphLayoutOptions } from "../graph/layout.js";

/**
 * Renders the Cytoscape graph canvas and viewport control buttons.
 */
export function GraphPanel({ graph, elements, stylesheet, cyRef, fitSelected, resetView, resetGraphState }) {
  const [cyInstance, setCyInstance] = useState(null);
  const layoutTimerRef = useRef(null);
  /**
   * Provides initial layout.
   */
  const initialLayout = useMemo(() => buildGraphLayoutOptions(), []);
  /**
   * Provides layout key.
   */
  const layoutKey = useMemo(() => {
    const nodeIds = graph.nodes.map(node => node.id).sort();
    const edgeIds = graph.edges.map(edge => `${edge.from}->${edge.to}`).sort();
    return [...nodeIds, ...edgeIds].join("|");
  }, [graph.edges, graph.nodes]);

  useEffect(() => {
    if (!cyInstance || graph.nodes.length === 0) return undefined;

    /**
     * Provides run layout.
     */
    const runLayout = () => {
      cyInstance.resize();
      applyStableLayoutSeed(cyInstance);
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

  /**
   * Provides return.
   */
  return (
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
          setCyInstance(current => (current === cy ? current : cy));
        }}
      />
    </div>
  );
}
