/**
 * Defines graph visualization helpers for elements.
 */
import { wrapNodeLabel } from "../utils/formatters.js";
import { getNodeScope, getNodeStatus, getNodeTier } from "./status.js";

const NODE_TIER_SIZES = {
  app: { size: 86, labelSize: 11, labelWidth: 78 },
  database: { size: 62, labelSize: 9, labelWidth: 58 },
  web: { size: 58, labelSize: 9, labelWidth: 56 },
  queue: { size: 58, labelSize: 9, labelWidth: 56 },
  external: { size: 60, labelSize: 9, labelWidth: 58 },
  customer: { size: 60, labelSize: 9, labelWidth: 58 },
  default: { size: 56, labelSize: 9, labelWidth: 54 }
};

/**
 * Returns node visual size.
 */
function getNodeVisualSize(tier, isPrimary, isConnectedHub) {
  const base = NODE_TIER_SIZES[tier] || NODE_TIER_SIZES.default;
  if (isPrimary) {
    return {
      size: Math.max(base.size + 18, tier === "app" ? 106 : 88),
      labelSize: Math.max(base.labelSize + 2, 12),
      labelWidth: Math.max(base.labelWidth + 16, 76)
    };
  }
  if (isConnectedHub) {
    return {
      size: base.size + 10,
      labelSize: base.labelSize + 1,
      labelWidth: base.labelWidth + 10
    };
  }
  return base;
}

/**
 * Convert backend graph records into the element format expected by Cytoscape.
 *
 * This is the last transformation step before rendering, so it attaches both
 * display labels and query-driven highlight metadata.
 *
 * @param {{
 *   graph: { nodes: { id: string, properties?: Record<string, unknown> }[], edges: { from: string, to: string, protocol?: string, protocal?: string, interactionType?: string, impact?: string, propagate?: boolean, reason?: string, properties?: Record<string, unknown> }[] },
 *   selected: string,
 *   queryMode: string,
 *   affectedSet: Set<string>,
 *   protocolNodeSet: Set<string>,
 *   typedSystemSet: Set<string>,
 *   rootCauseSet: Set<string>
 * }} input
 * @returns {{ data: Record<string, unknown> }[]}
 */
export function buildGraphElements({
  graph,
  selected,
  queryMode,
  affectedSet,
  protocolNodeSet,
  typedSystemSet,
  rootCauseSet,
  positions = new Map()
}) {
  const nodeDegrees = new Map<string, number>(
    graph.nodes.map(node => [node.id, 0] as [string, number])
  );

  graph.edges.forEach(edge => {
    nodeDegrees.set(edge.from, (nodeDegrees.get(edge.from) || 0) + 1);
    nodeDegrees.set(edge.to, (nodeDegrees.get(edge.to) || 0) + 1);
  });

  const sortedNodesByDegree = [...nodeDegrees.entries()].sort((a, b) => b[1] - a[1]);
  const sortedDegrees = sortedNodesByDegree.map(([, degree]) => degree);
  const primaryNodeId = sortedNodesByDegree[0]?.[1] > 0 ? sortedNodesByDegree[0][0] : "";
  const largeDegree = sortedDegrees[Math.min(4, sortedDegrees.length - 1)] || 0;

  return [
    ...graph.nodes.map(node => {
      const degree = nodeDegrees.get(node.id) || 0;
      const isPrimary = node.id === primaryNodeId;
      const isLarge = isPrimary || (degree >= 3 && degree >= largeDegree);
      const nodeTier = getNodeTier(undefined, node.properties?.systemType);
      const nodeSize = getNodeVisualSize(nodeTier, isPrimary, isLarge);
      const wrapLength = isPrimary ? 15 : isLarge ? 13 : nodeTier === "app" ? 12 : 10;

      return {
        data: {
          id: node.id,
          label: wrapNodeLabel(String(node.properties?.name || node.id), wrapLength),
          degree,
          nodeTier,
          nodeScope: getNodeScope(node.properties?.systemType),
          nodeRole: isPrimary ? "primary" : isLarge ? "large" : "standard",
          nodeSize: nodeSize.size,
          labelSize: nodeSize.labelSize,
          labelWidth: nodeSize.labelWidth,
          properties: node.properties || {},
          status: getNodeStatus({
            id: node.id,
            selected,
            queryMode,
            affectedSet,
            protocolNodeSet,
            typedSystemSet,
            rootCauseSet
          })
        },
        ...(positions.get(node.id) ? { position: positions.get(node.id) } : {})
      };
    }),
    ...graph.edges.map(edge => ({
      data: {
        id: `${edge.from}->${edge.to}`,
        source: edge.from,
        target: edge.to,
        label: String(edge.protocol || edge.properties?.protocol || "AFFECTS"),
        protocol: String(edge.protocol || edge.properties?.protocol || ""),
        propagate: typeof edge.propagate === "boolean" ? edge.propagate : true,
        properties: { protocol: edge.protocol || edge.properties?.protocol || "", ...(edge.properties || {}) }
      }
    }))
  ];
}
