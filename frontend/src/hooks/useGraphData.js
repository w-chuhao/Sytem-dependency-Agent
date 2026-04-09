import { useEffect, useState } from "react";
import {
  getAffectedSystems,
  getEdgesByProtocol,
  getFullGraph,
  getRootCauses,
  getSystems,
  getSystemsByType
} from "../api/graphApi.js";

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
    const data = await getSystems();
    setSystems(data.systems || []);
  }

  /**
   * Load the full graph used by Cytoscape.
   *
   * @returns {Promise<void>}
   */
  async function loadGraph() {
    const data = await getFullGraph();
    setGraph({
      nodes: data.nodes || [],
      edges: data.edges || []
    });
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

  useEffect(() => {
    if (queryMode !== "impact-analysis") {
      setAffected([]);
      return;
    }

    if (!selected) {
      setAffected([]);
      return;
    }

    setLoading(true);
    setError("");
    getAffectedSystems(selected)
      .then(data => setAffected(data.affected || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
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

    setLoading(true);
    setError("");
    getRootCauses(selected)
      .then(data => setRootCauses(data.rootCauses || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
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

    setLoading(true);
    setError("");
    getEdgesByProtocol(protocol)
      .then(data => setProtocolEdges(data.edges || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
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

    setLoading(true);
    setError("");
    getSystemsByType(systemType)
      .then(data => setTypedSystems(data.systems || []))
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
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
