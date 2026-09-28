import { useEffect, useState } from "react";
import {
  getAffectedSystems,
  getEdgesByProtocol,
  getFullGraph,
  getRootCauses,
  getSystemsByType
} from "../api/graphApi.js";

export class GraphDataLoader {
  fetchFullGraph: typeof getFullGraph;
  fetchAffectedSystems: typeof getAffectedSystems;
  fetchRootCauses: typeof getRootCauses;
  fetchEdgesByProtocol: typeof getEdgesByProtocol;
  fetchSystemsByType: typeof getSystemsByType;

  constructor({
    fetchFullGraph = getFullGraph,
    fetchAffectedSystems = getAffectedSystems,
    fetchRootCauses = getRootCauses,
    fetchEdgesByProtocol = getEdgesByProtocol,
    fetchSystemsByType = getSystemsByType
  }: {
    fetchFullGraph?: typeof getFullGraph;
    fetchAffectedSystems?: typeof getAffectedSystems;
    fetchRootCauses?: typeof getRootCauses;
    fetchEdgesByProtocol?: typeof getEdgesByProtocol;
    fetchSystemsByType?: typeof getSystemsByType;
  } = {}) {
    this.fetchFullGraph = fetchFullGraph;
    this.fetchAffectedSystems = fetchAffectedSystems;
    this.fetchRootCauses = fetchRootCauses;
    this.fetchEdgesByProtocol = fetchEdgesByProtocol;
    this.fetchSystemsByType = fetchSystemsByType;
  }

  async loadGraph() {
    const data = await this.fetchFullGraph();
    return {
      nodes: data.nodes || [],
      edges: data.edges || []
    };
  }

  async loadAffectedSystems(systemId) {
    const data = await this.fetchAffectedSystems(systemId);
    return data.affected || [];
  }

  async loadRootCauses(systemId) {
    const data = await this.fetchRootCauses(systemId);
    return data.rootCauses || [];
  }

  async loadEdgesByProtocol(protocol) {
    const data = await this.fetchEdgesByProtocol(protocol);
    return data.edges || [];
  }

  async loadSystemsByType(systemType) {
    const data = await this.fetchSystemsByType(systemType);
    return data.systems || [];
  }
}

const graphDataLoader = new GraphDataLoader();

/**
 * Load and maintain the graph data required by the main page.
 *
 * The hook owns the async fetching logic for the full graph and per-query result
 * sets so the page component can stay focused on UI coordination.
 *
 * @param {{ queryMode: string, selected: string, protocolQuery: string, systemTypeQuery: string }} input
 * @returns {{
 *   graph: import("../graph/types.js").DependencyGraph,
 *   affected: string[],
 *   rootCauses: { systemId: string, minHops: number }[],
 *   protocolEdges: { fromSystem: string, toSystem: string, protocol: string, interactionType?: string, impact?: string, propagate?: boolean, reason?: string }[],
 *   typedSystems: string[],
 *   loading: boolean,
 *   error: string,
 *   refreshAll: () => Promise<void>
 * }}
 */
export function useGraphData({ queryMode, selected, protocolQuery, systemTypeQuery }) {
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [affected, setAffected] = useState([]);
  const [rootCauses, setRootCauses] = useState([]);
  const [protocolEdges, setProtocolEdges] = useState([]);
  const [typedSystems, setTypedSystems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function loadGraph() {
    setGraph(await graphDataLoader.loadGraph());
  }

  async function refreshAll() {
    await loadGraph();
  }

  useEffect(() => {
    refreshAll().catch(e => setError(e.message));
  }, []);

  async function loadQueryResult(loadResult, setResult) {
    setLoading(true);
    setError("");
    setResult([]);

    try {
      setResult(await loadResult());
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadAffectedSystemsForSelectedNode() {
    await loadQueryResult(
      () => graphDataLoader.loadAffectedSystems(selected),
      setAffected
    );
  }

  async function loadRootCausesForSelectedNode() {
    await loadQueryResult(
      () => graphDataLoader.loadRootCauses(selected),
      setRootCauses
    );
  }

  async function loadProtocolEdges(protocol) {
    await loadQueryResult(
      () => graphDataLoader.loadEdgesByProtocol(protocol),
      setProtocolEdges
    );
  }

  async function loadSystemsMatchingType(systemType) {
    await loadQueryResult(
      () => graphDataLoader.loadSystemsByType(systemType),
      setTypedSystems
    );
  }

  useEffect(() => {
    if (queryMode !== "impact-analysis") {
      setAffected([]);
      return;
    }

    if (!selected) {
      setAffected([]);
      return;
    }

    loadAffectedSystemsForSelectedNode();
  }, [queryMode, selected]);

  useEffect(() => {
    if (queryMode !== "root-cause-analysis") {
      setRootCauses([]);
      return;
    }

    if (!selected) {
      setRootCauses([]);
      return;
    }

    loadRootCausesForSelectedNode();
  }, [queryMode, selected]);

  useEffect(() => {
    if (queryMode !== "edges-by-protocol") {
      setProtocolEdges([]);
      return;
    }

    const protocol = protocolQuery.trim();
    if (!protocol) {
      setProtocolEdges([]);
      return;
    }

    loadProtocolEdges(protocol);
  }, [protocolQuery, queryMode]);

  useEffect(() => {
    if (queryMode !== "systems-by-type") {
      setTypedSystems([]);
      return;
    }

    const systemType = systemTypeQuery.trim();
    if (!systemType) {
      setTypedSystems([]);
      return;
    }

    loadSystemsMatchingType(systemType);
  }, [queryMode, systemTypeQuery]);

  return {
    graph,
    affected,
    rootCauses,
    protocolEdges,
    typedSystems,
    loading,
    error,
    refreshAll
  };
}
