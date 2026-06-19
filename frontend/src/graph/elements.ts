import { wrapNodeLabel } from "../utils/formatters.js";
import { getNodeStatus, getNodeTier } from "./status.js";

/**
 * Convert backend graph records into the element format expected by Cytoscape.
 *
 * This is the last transformation step before rendering, so it attaches both
 * display labels and query-driven highlight metadata.
 *
 * @param {{
 *   graph: { nodes: { id: string, properties?: Record<string, unknown> }[], edges: { from: string, to: string, protocol?: string, protocal?: string, propagate?: boolean, properties?: Record<string, unknown> }[] },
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
  rootCauseSet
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
      const wrapLength = isPrimary ? 15 : isLarge ? 13 : 10;

      return {
        data: {
          id: node.id,
          label: wrapNodeLabel(node.id, wrapLength),
          degree,
          nodeTier: getNodeTier(node.properties?.systemType),
          nodeRole: isPrimary ? "primary" : isLarge ? "large" : "standard",
          nodeSize: isPrimary ? 108 : isLarge ? 82 : 54,
          labelSize: isPrimary ? 13 : isLarge ? 11 : 8,
          labelWidth: isPrimary ? 96 : isLarge ? 76 : 52,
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
        }
      };
    }),
    ...graph.edges.map(edge => ({
      data: {
        id: `${edge.from}->${edge.to}`,
        source: edge.from,
        target: edge.to,
        label: edge.protocol || "AFFECTS",
        protocol: edge.protocol || "AFFECTS",
        protocal: edge.protocal || "",
        propagate: typeof edge.propagate === "boolean" ? edge.propagate : true,
        properties: edge.properties || {}
      }
    }))
  ];
}
