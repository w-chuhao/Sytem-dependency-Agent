/**
 * Checks whether a graph-agent tool result failed argument validation.
 */
function isInvalidToolResult(result) {
  return result?.status === "invalid_tool_args";
}

/**
 * Finds the newest successful graph-agent tool call in a trace.
 */
function getLatestSuccessfulToolCall(toolTrace) {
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
function getString(value) {
  return typeof value === "string" ? value.trim() : "";
}

/**
 * Extracts unique source and target node IDs from edge results.
 */
function getNodeIdsFromEdges(edges) {
  if (!Array.isArray(edges)) {
    return [];
  }

  const ids = new Set();
  for (const edge of edges) {
    let from = getString(edge?.fromSystem);
    if (!from) {
      from = getString(edge?.from);
    }

    let to = getString(edge?.toSystem);
    if (!to) {
      to = getString(edge?.to);
    }

    if (from) ids.add(from);
    if (to) ids.add(to);
  }

  return [...ids];
}

/**
 * Extracts highlighted node IDs from root-cause results.
 */
function getNodeIdsFromRootCauses(rootCauses, selected) {
  const ids = new Set(selected ? [selected] : []);

  if (Array.isArray(rootCauses)) {
    for (const rootCause of rootCauses) {
      const systemId = getString(rootCause?.systemId);
      if (systemId) ids.add(systemId);
    }
  }

  return [...ids];
}

/**
 * Extracts highlighted node IDs from a returned graph payload.
 */
function getNodeIdsFromGraph(graphData, selected) {
  const ids = new Set(selected ? [selected] : []);
  const nodes = Array.isArray(graphData?.nodes) ? graphData.nodes : [];

  for (const node of nodes) {
    let id = getString(node?.id);
    if (!id) {
      id = getString(node?.systemId);
    }

    if (id) ids.add(id);
  }

  return [...ids];
}

/**
 * Convert a grounded chatbot response into the same UI state changes used by
 * the manual graph controls. The model does not get to send arbitrary frontend
 * commands; only known read-only graph tools map to graph actions.
 */
/**
 * Converts a chat result tool trace into frontend graph selection/highlight actions.
 */
export function buildChatGraphAction(result) {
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
        systemQuery: selected,
        fit: "selected"
      };
    }

    case "getDownstreamGraph": {
      const selected = getString(latestTool.args?.systemId);
      if (!selected) return null;
      return {
        type: "impact-analysis",
        selected,
        systemQuery: selected,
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
        systemQuery: selected,
        fit: "nodes",
        nodeIds: getNodeIdsFromRootCauses(result?.data, selected)
      };
    }

    case "getSystemById": {
      let selected = getString(result?.data?.systemId);
      if (!selected) {
        selected = getString(latestTool.args?.systemId);
      }

      if (!selected) return null;
      return {
        type: "select-system",
        selected,
        systemQuery: selected,
        fit: "selected"
      };
    }

    case "getSystemsByType": {
      const systemType = getString(latestTool.args?.systemType);
      if (!systemType) return null;
      const nodeIds = [];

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
