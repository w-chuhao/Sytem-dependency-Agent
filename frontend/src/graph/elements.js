import { formatNodeLabel } from "../utils/formatters.js";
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
  return [
    ...graph.nodes.map(node => ({
      data: {
        id: node.id,
        label: formatNodeLabel(node.id),
        nodeTier: getNodeTier(node.properties?.systemType),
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
    })),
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
