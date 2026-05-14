function isInvalidToolResult(result) {
  return result?.status === "invalid_tool_args";
}

function getLatestSuccessfulToolCall(toolTrace) {
  if (!Array.isArray(toolTrace)) {
    return null;
  }

  return [...toolTrace]
    .reverse()
    .find(item => item?.tool && !isInvalidToolResult(item?.result)) || null;
}

function getString(value) {
  return typeof value === "string" ? value.trim() : "";
}

function getNodeIdsFromEdges(edges) {
  if (!Array.isArray(edges)) {
    return [];
  }

  const ids = new Set();
  for (const edge of edges) {
    const from = getString(edge?.fromSystem || edge?.from);
    const to = getString(edge?.toSystem || edge?.to);
    if (from) ids.add(from);
    if (to) ids.add(to);
  }

  return [...ids];
}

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

function getNodeIdsFromGraph(graphData, selected) {
  const ids = new Set(selected ? [selected] : []);
  const nodes = Array.isArray(graphData?.nodes) ? graphData.nodes : [];

  for (const node of nodes) {
    const id = getString(node?.id || node?.systemId);
    if (id) ids.add(id);
  }

  return [...ids];
}

/**
 * Convert a grounded chatbot response into the same UI state changes used by
 * the manual graph controls. The model does not get to send arbitrary frontend
 * commands; only known read-only graph tools map to graph actions.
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
      const selected = getString(result?.data?.systemId || latestTool.args?.systemId);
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
      return {
        type: "systems-by-type",
        systemTypeQuery: systemType,
        fit: "nodes",
        nodeIds: Array.isArray(result?.data) ? result.data.map(getString).filter(Boolean) : []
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
