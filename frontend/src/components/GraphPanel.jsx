import CytoscapeComponent from "react-cytoscapejs";

/**
 * Renders the Cytoscape graph canvas and viewport control buttons.
 */
export function GraphPanel({ graph, elements, stylesheet, cyRef, fitSelected, resetView }) {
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
        </div>
      </div>
      <CytoscapeComponent
        elements={elements}
        layout={{ name: "preset", fit: false }}
        className="graph-canvas"
        stylesheet={stylesheet}
        cy={cy => {
          cyRef.current = cy;
        }}
      />
    </div>
  );
}
