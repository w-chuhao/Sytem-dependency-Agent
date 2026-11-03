/**
 * Defines graph visualization helpers for view state.
 */
import type { DependencyGraph, GraphEdge, GraphNode, ProtocolEdgeResult, RootCauseResult } from "./types.js";

/**
 * Counts the result set highlighted by the active graph query mode.
 */
export function getActiveMatchCount({
  queryMode,
  affected,
  rootCauses,
  protocolEdges,
  typedSystems
}: {
  queryMode: string;
  affected: string[];
  rootCauses: RootCauseResult[];
  protocolEdges: ProtocolEdgeResult[];
  typedSystems: string[];
}) {
  if (queryMode === "impact-analysis") {
    return affected.length;
  }

  if (queryMode === "root-cause-analysis") {
    return rootCauses.length;
  }

  if (queryMode === "edges-by-protocol") {
    return protocolEdges.length;
  }

  return typedSystems.length;
}

/**
 * Builds lookup sets used by graph element highlighting.
 */
export function buildGraphHighlightSets({
  affected,
  rootCauses,
  protocolEdges,
  typedSystems
}: {
  affected: string[];
  rootCauses: RootCauseResult[];
  protocolEdges: ProtocolEdgeResult[];
  typedSystems: string[];
}) {
  const protocolNodeSet = new Set<string>();
  for (const edge of protocolEdges) {
    if (edge.fromSystem) protocolNodeSet.add(edge.fromSystem);
    if (edge.toSystem) protocolNodeSet.add(edge.toSystem);
  }

  return {
    affectedSet: new Set(affected),
    rootCauseSet: new Set(rootCauses.map(item => item.systemId)),
    protocolNodeSet,
    typedSystemSet: new Set(typedSystems)
  };
}

/**
 * Builds node and edge lookup maps used by graph inspection.
 */
export function buildGraphLookups(graph: DependencyGraph) {
  return {
    nodeLookup: new Map<string, GraphNode>(
      graph.nodes.map(node => [node.id, node] as [string, GraphNode])
    ),
    edgeLookup: new Map<string, GraphEdge>(
      graph.edges.map(edge => [`${edge.from}->${edge.to}`, edge] as [string, GraphEdge])
    )
  };
}

/**
 * Returns the result heading that matches the active query mode.
 */
export function getSelectedResultsLabel(queryMode: string) {
  return queryMode === "root-cause-analysis" ? "Possible root causes" : "Affected systems";
}
