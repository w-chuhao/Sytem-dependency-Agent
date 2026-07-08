/**
 * Defines graph visualization helpers for chat graph action.
 */
import type { GraphChatResult, ProtocolEdgeResult, RootCauseResult } from "./types.js";

/**
 * Checks whether a graph-agent tool result failed argument validation.
 */
function isInvalidToolResult(result: { status?: string } | undefined) {
  return result?.status === "invalid_tool_args";
}

/**
 * Finds the newest successful graph-agent tool call in a trace.
 */
function getLatestSuccessfulToolCall(toolTrace: unknown) {
  if (!Array.isArray(toolTrace)) {
    return null;
  }

  for (let index = toolTrace.length - 1; index >= 0; index -= 1) {
    const toolCall = toolTrace[index];

    if (!toolCall?.tool) {
      continue;
    }

    if (isInvalidToolResult(toolCall.result)) {
      continue;
    }

    return toolCall;
  }

  return null;
}

/**
 * Normalizes optional action values into trimmed strings.
 */
function getString(value: unknown) {
  return typeof value === "string" ? value.trim() : "";
}

/**
 * Extracts unique source and target node IDs from edge results.
 */
function getNodeIdsFromEdges(edges: unknown) {
  if (!Array.isArray(edges)) {
    return [];
  }

  const ids = new Set<string>();
  for (const edge of edges) {
    const candidate = edge as ProtocolEdgeResult;
    let from = getString(candidate?.fromSystem);
    if (!from) {
      from = getString(candidate?.from);
    }

    let to = getString(candidate?.toSystem);
    if (!to) {
      to = getString(candidate?.to);
    }

    if (from) ids.add(from);
    if (to) ids.add(to);
  }

  return [...ids];
}

/**
 * Extracts highlighted node IDs from root-cause results.
 */
function getNodeIdsFromRootCauses(rootCauses: unknown, selected: string) {
  const ids = new Set<string>(selected ? [selected] : []);

  if (Array.isArray(rootCauses)) {
    for (const rootCause of rootCauses) {
      const systemId = getString((rootCause as RootCauseResult)?.systemId);
      if (systemId) ids.add(systemId);
    }
  }

  return [...ids];
}

/**
 * Extracts highlighted node IDs from a returned graph payload.
 */
function getNodeIdsFromGraph(graphData: unknown, selected: string) {
  const ids = new Set<string>(selected ? [selected] : []);
  const graph = graphData as { nodes?: unknown[] } | undefined;
  const nodes = Array.isArray(graph?.nodes) ? graph.nodes : [];

  for (const node of nodes) {
    const candidate = node as { id?: unknown; systemId?: unknown };
    let id = getString(candidate?.id);
    if (!id) {
      id = getString(candidate?.systemId);
    }

    if (id) ids.add(id);
  }

  return [...ids];
}

/**
 * Converts a chat result tool trace into frontend graph selection/highlight actions.
 */
export function buildChatGraphAction(result: GraphChatResult | null | undefined) {
  const latestTool = getLatestSuccessfulToolCall(result?.toolTrace);

  if (!latestTool) {
    return null;
  }

  switch (latestTool.tool) {
    case "listAffectedSystems": {
      const selected = getString(latestTool.args?.systemId);
      if (!selected) return null;
      return {
        type: "impact-analysis",
        selected,
        fit: "selected"
      };
    }

    case "getDownstreamGraph": {
      const selected = getString(latestTool.args?.systemId);
      if (!selected) return null;
      return {
        type: "impact-analysis",
        selected,
        fit: "nodes",
        nodeIds: getNodeIdsFromGraph(result?.data, selected)
      };
    }

    case "listRootCauses": {
      const selected = getString(latestTool.args?.systemId);
      if (!selected) return null;
      return {
        type: "root-cause-analysis",
        selected,
        fit: "nodes",
        nodeIds: getNodeIdsFromRootCauses(result?.data, selected)
      };
    }

    case "getSystemById": {
      let selected = getString((result?.data as { systemId?: unknown } | undefined)?.systemId);
      if (!selected) {
        selected = getString(latestTool.args?.systemId);
      }

      if (!selected) return null;
      return {
        type: "select-system",
        selected,
        fit: "selected"
      };
    }

    case "getSystemsByType": {
      const systemType = getString(latestTool.args?.systemType);
      if (!systemType) return null;
      const nodeIds: string[] = [];

      if (Array.isArray(result?.data)) {
        for (const item of result.data) {
          const nodeId = getString(item);
          if (nodeId) {
            nodeIds.push(nodeId);
          }
        }
      }

      return {
        type: "systems-by-type",
        systemTypeQuery: systemType,
        fit: "nodes",
        nodeIds
      };
    }

    case "getEdgesByProtocol": {
      const protocol = getString(latestTool.args?.protocol);
      if (!protocol) return null;
      return {
        type: "edges-by-protocol",
        protocolQuery: protocol,
        fit: "nodes",
        nodeIds: getNodeIdsFromEdges(result?.data)
      };
    }

    default:
      return null;
  }
}
