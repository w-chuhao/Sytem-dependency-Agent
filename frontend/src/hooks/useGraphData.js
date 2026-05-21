import { useEffect, useState } from "react";
import {
  getAffectedSystems,
  getEdgesByProtocol,
  getFullGraph,
  getRootCauses,
  getSystems,
  getSystemsByType
} from "../api/graphApi.js";

export class GraphDataLoader {
  /**
   * Stores API loader functions used by the graph data hook.
   */
  constructor({
    fetchSystems = getSystems,
    fetchFullGraph = getFullGraph,
    fetchAffectedSystems = getAffectedSystems,
    fetchRootCauses = getRootCauses,
    fetchEdgesByProtocol = getEdgesByProtocol,
    fetchSystemsByType = getSystemsByType
  } = {}) {
    this.fetchSystems = fetchSystems;
    this.fetchFullGraph = fetchFullGraph;
    this.fetchAffectedSystems = fetchAffectedSystems;
    this.fetchRootCauses = fetchRootCauses;
    this.fetchEdgesByProtocol = fetchEdgesByProtocol;
    this.fetchSystemsByType = fetchSystemsByType;
  }

  /**
   * Loads all system IDs from the backend.
   */
  async loadSystems() {
    const data = await this.fetchSystems();
    return data.systems || [];
  }

  /**
   * Loads the full graph and normalizes missing arrays.
   */
  async loadGraph() {
    const data = await this.fetchFullGraph();
    return {
      nodes: data.nodes || [],
      edges: data.edges || []
    };
  }

  /**
   * Loads affected systems for one selected system.
   */
  async loadAffectedSystems(systemId) {
    const data = await this.fetchAffectedSystems(systemId);
    return data.affected || [];
  }

  /**
   * Loads upstream root-cause candidates for one selected system.
   */
  async loadRootCauses(systemId) {
    const data = await this.fetchRootCauses(systemId);
    return data.rootCauses || [];
  }

  /**
   * Loads edges filtered by protocol.
   */
  async loadEdgesByProtocol(protocol) {
    const data = await this.fetchEdgesByProtocol(protocol);
    return data.edges || [];
  }

  /**
   * Loads systems filtered by type.
   */
  async loadSystemsByType(systemType) {
    const data = await this.fetchSystemsByType(systemType);
    return data.systems || [];
  }
}

const graphDataLoader = new GraphDataLoader();

/**
 * Load and maintain the graph data required by the main page.
 *
 * The hook owns the async fetching logic for the search list, full graph, and the
 * per-query result sets so the page component can stay focused on UI coordination.
 *
 * @param {{ queryMode: string, selected: string, protocolQuery: string, systemTypeQuery: string }} input
 * @returns {{
 *   systems: string[],
 *   graph: { nodes: any[], edges: any[] },
 *   affected: string[],
 *   rootCauses: { systemId: string, minHops: number }[],
 *   protocolEdges: { fromSystem: string, toSystem: string, protocol: string }[],
 *   typedSystems: string[],
 *   loading: boolean,
 *   error: string,
 *   setError: (value: string) => void,
 *   refreshAll: () => Promise<void>
 * }}
 */
export function useGraphData({ queryMode, selected, protocolQuery, systemTypeQuery }) {
  const [systems, setSystems] = useState([]);
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [affected, setAffected] = useState([]);
  const [rootCauses, setRootCauses] = useState([]);
  const [protocolEdges, setProtocolEdges] = useState([]);
  const [typedSystems, setTypedSystems] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  /**
   * Load the search dropdown system ids.
   *
   * @returns {Promise<void>}
   */
  async function loadSystems() {
    setSystems(await graphDataLoader.loadSystems());
  }

  /**
   * Load the full graph used by Cytoscape.
   *
   * @returns {Promise<void>}
   */
  async function loadGraph() {
    setGraph(await graphDataLoader.loadGraph());
  }

  /**
   * Refresh both the search list and the graph after a write operation.
   *
   * @returns {Promise<void>}
   */
  async function refreshAll() {
    await Promise.all([loadSystems(), loadGraph()]);
  }

  useEffect(() => {
    refreshAll().catch(e => setError(e.message));
  }, []);

  /**
   * Loads impact-analysis results for the currently selected system.
   */
  async function loadAffectedSystemsForSelectedNode() {
    setLoading(true);
    setError("");

    try {
      const affectedSystems = await graphDataLoader.loadAffectedSystems(selected);
      setAffected(affectedSystems);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  }

  /**
   * Loads root-cause candidates for the currently selected system.
   */
  async function loadRootCausesForSelectedNode() {
    setLoading(true);
    setError("");

    try {
      const rootCauseSystems = await graphDataLoader.loadRootCauses(selected);
      setRootCauses(rootCauseSystems);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  }

  /**
   * Loads graph edges matching the active protocol filter.
   */
  async function loadProtocolEdges(protocol) {
    setLoading(true);
    setError("");

    try {
      const edges = await graphDataLoader.loadEdgesByProtocol(protocol);
      setProtocolEdges(edges);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
  }

  /**
   * Loads systems matching the active system-type filter.
   */
  async function loadSystemsMatchingType(systemType) {
    setLoading(true);
    setError("");

    try {
      const systemsByType = await graphDataLoader.loadSystemsByType(systemType);
      setTypedSystems(systemsByType);
    } catch (error) {
      setError(error.message);
    } finally {
      setLoading(false);
    }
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
    systems,
    graph,
    affected,
    rootCauses,
    protocolEdges,
    typedSystems,
    loading,
    error,
    setError,
    refreshAll
  };
}
