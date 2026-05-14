export const GRAPH_AGENT_TOOL_SPECS = [
  {
    name: "resolveSystemReference",
    description: "Resolve an approximate system or node name to a stored systemId.",
    args: {
      rawSystemId: "string"
    }
  },
  {
    name: "getSystemById",
    description: "Get one stored system by exact resolved systemId.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "listSystems",
    description: "List all stored systemIds.",
    args: {}
  },
  {
    name: "countSystems",
    description: "Count how many systems exist in the graph.",
    args: {}
  },
  {
    name: "listSystemTypes",
    description: "List distinct system types in the graph.",
    args: {}
  },
  {
    name: "listProtocols",
    description: "List distinct relationship protocols used by AFFECTS edges in the graph.",
    args: {}
  },
  {
    name: "getEdgesByProtocol",
    description: "List direct dependency edges for one protocol.",
    args: {
      protocol: "string"
    }
  },
  {
    name: "getSystemsByType",
    description: "List systems that match one system type.",
    args: {
      systemType: "string"
    }
  },
  {
    name: "getDownstreamGraph",
    description: "Get the direct downstream graph for one system.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "listAffectedSystems",
    description: "List downstream systems affected if one system is down.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "listRootCauses",
    description: "List upstream root-cause candidates for one system.",
    args: {
      systemId: "string"
    }
  },
  {
    name: "getFullGraph",
    description: "Return the full graph topology.",
    args: {}
  }
];
