/**
 * Builds the concentric Cytoscape layout used for the graph's spider-web view.
 */
function buildSpiderWebLayout() {
  return {
    name: "concentric",
    fit: true,
    padding: 72,
    animate: false,
    avoidOverlap: true,
    nodeDimensionsIncludeLabels: true,
    minNodeSpacing: 80,
    startAngle: -Math.PI / 2,
    clockwise: true,
    // Put highly connected systems near the centre so the first render reads
    // like a spider web: hubs in the middle, leaves around the outside.
    concentric: node => node.connectedEdges().length,
    levelWidth: nodes => Math.max(1, Math.ceil(nodes.length / 5))
  };
}

/**
 * Returns the active Cytoscape layout options for graph rendering.
 */
export function buildGraphLayoutOptions() {
  return buildSpiderWebLayout();
}
