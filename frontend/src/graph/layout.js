/**
 * Builds the force-directed Cytoscape layout used for dependency maps.
 */
function buildDependencyMapLayout() {
  return {
    name: "cose",
    fit: true,
    padding: 64,
    animate: false,
    avoidOverlap: true,
    nodeDimensionsIncludeLabels: true,
    randomize: true,
    componentSpacing: 180,
    nodeRepulsion: node => {
      const role = node.data("nodeRole");
      if (role === "primary") return 56000;
      if (role === "large") return 43000;
      return 16000;
    },
    idealEdgeLength: edge => {
      const sourceRole = edge.source().data("nodeRole");
      const targetRole = edge.target().data("nodeRole");
      if (sourceRole === "primary" || targetRole === "primary") return 285;
      if (sourceRole === "large" || targetRole === "large") return 225;
      return 155;
    },
    edgeElasticity: 85,
    nestingFactor: 1.2,
    gravity: 0.42,
    numIter: 1500,
    initialTemp: 190,
    coolingFactor: 0.95,
    minTemp: 1
  };
}

/**
 * Returns the active Cytoscape layout options for graph rendering.
 */
export function buildGraphLayoutOptions() {
  return buildDependencyMapLayout();
}
