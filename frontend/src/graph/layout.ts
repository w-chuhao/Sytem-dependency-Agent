/**
 * Defines graph visualization helpers for layout.
 */
function getConcentricScore(node) {
  const degree = Number(node.data("degree")) || node.connectedEdges().length || 0;
  const tier = node.data("nodeTier");
  const tierScore = tier === "app" ? 2 : 1;

  return tierScore + Math.min(degree, 9) / 100;
}

/**
 * Builds the concentric Cytoscape layout used for dependency maps.
 */
function buildDependencyMapLayout() {
  return {
    name: "concentric",
    fit: true,
    padding: 72,
    animate: false,
    avoidOverlap: true,
    nodeDimensionsIncludeLabels: true,
    minNodeSpacing: 48,
    startAngle: -Math.PI / 2,
    sweep: 2 * Math.PI,
    clockwise: true,
    equidistant: false,
    concentric: node => getConcentricScore(node),
    levelWidth: () => 1,
    sort: (a, b) => {
      const scoreDelta = getConcentricScore(b) - getConcentricScore(a);
      if (scoreDelta !== 0) return scoreDelta;
      return String(a.id()).localeCompare(String(b.id()));
    }
  };
}

/**
 * Seeds nodes with stable radial positions before Cytoscape applies ring spacing.
 */
export function applyStableLayoutSeed(cy) {
  const nodes = cy.nodes().sort((a, b) => {
    const scoreDelta = getConcentricScore(b) - getConcentricScore(a);
    if (scoreDelta !== 0) return scoreDelta;
    return String(a.id()).localeCompare(String(b.id()));
  });
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  const spacing = 170;

  nodes.forEach((node, index) => {
    if (index === 0) {
      node.position({ x: 0, y: 0 });
      return;
    }

    const radius = spacing * Math.sqrt(index);
    const angle = index * goldenAngle;
    node.position({
      x: Math.cos(angle) * radius,
      y: Math.sin(angle) * radius
    });
  });
}

/**
 * Returns the active Cytoscape layout options for graph rendering.
 */
export function buildGraphLayoutOptions() {
  return buildDependencyMapLayout();
}
