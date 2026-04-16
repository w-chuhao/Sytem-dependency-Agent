import { getSession } from "../neo4j.js";
import {
  GET_AFFECTED_QUERY,
  GET_DOWNSTREAM_QUERY,
  GET_EDGES_BY_PROTOCOL_QUERY,
  GET_FULL_EDGES_QUERY,
  GET_FULL_NODES_QUERY,
  GET_ROOT_CAUSES_QUERY,
  GET_SYSTEMS_BY_TYPE_QUERY,
  GET_SYSTEMS_QUERY,
  GET_SYSTEM_BY_ID_QUERY,
  MERGE_EDGE_QUERY,
  MERGE_SYSTEM_QUERY
} from "../queries/graphQueries.js";
import { toPlainValue } from "./plainValue.js";

/**
 * Normalize one edge payload from the request body into the backend schema.
 *
 * @param {any} edge
 * @returns {{ targetSystemId: string, protocol: string, propagate: any }}
 */
function mapEdgeInput(edge) {
  return {
    targetSystemId: String(edge?.targetSystemId || "").trim(),
    protocol: String(edge?.protocol || "").trim(),
    propagate: edge?.propagate
  };
}

/**
 * Remove completely empty edge rows before validation and persistence.
 *
 * This lets the frontend keep a flexible repeatable form without forcing every
 * partially opened row to become a backend error.
 *
 * @param {any[] | undefined} rawEdges
 * @returns {{ targetSystemId: string, protocol: string, propagate: any }[]}
 */
export function sanitizeEdgeInputs(rawEdges) {
  return (Array.isArray(rawEdges) ? rawEdges : [])
    .map(mapEdgeInput)
    .filter(edge => edge.targetSystemId || edge.protocol || edge.propagate !== undefined);
}

/**
 * Check whether any remaining edge row is still incomplete.
 *
 * @param {{ targetSystemId: string, protocol: string, propagate: any }[]} edges
 * @returns {boolean}
 */
export function hasInvalidEdges(edges) {
  return edges.some(
    edge => !edge.targetSystemId || !edge.protocol || typeof edge.propagate !== "boolean"
  );
}

/**
 * Merge the source node, then merge each outgoing AFFECTS relationship.
 *
 * Node merge key: `systemId`
 * Edge merge key: `(source)-[:AFFECTS]->(target)`
 *
 * @param {{ systemId: string, systemType: string, edges: { targetSystemId: string, protocol: string, propagate: boolean }[] }} input
 * @returns {Promise<{ system: { systemId: string, properties: Record<string, unknown> }, edgeCount: number }>}
 */
export async function createSystemWithEdges({ systemId, systemType, edges }) {
  const session = getSession();

  try {
    await session.run(MERGE_SYSTEM_QUERY, { systemId, systemType });

    for (const edge of edges) {
      await session.run(MERGE_EDGE_QUERY, {
        systemId,
        targetSystemId: edge.targetSystemId,
        protocol: edge.protocol,
        propagate: edge.propagate
      });
    }

    const result = await session.run(GET_SYSTEM_BY_ID_QUERY, { systemId });
    const record = result.records[0];

    return {
      system: {
        systemId: record.get("systemId"),
        properties: toPlainValue(record.get("properties") || {})
      },
      edgeCount: edges.length
    };
  } finally {
    await session.close();
  }
}

/**
 * Return one stored system by id, including its properties.
 *
 * @param {string} systemId
 * @returns {Promise<{ systemId: string, properties: Record<string, unknown> } | null>}
 */
export async function getSystemById(systemId) {
  const session = getSession();

  try {
    const result = await session.run(GET_SYSTEM_BY_ID_QUERY, { systemId });
    const record = result.records[0];

    if (!record) {
      return null;
    }

    return {
      systemId: record.get("systemId"),
      properties: toPlainValue(record.get("properties") || {})
    };
  } finally {
    await session.close();
  }
}

/**
 * Return all stored system ids for the search dropdown.
 *
 * @returns {Promise<string[]>}
 */
export async function listSystems() {
  const session = getSession();

  try {
    const result = await session.run(GET_SYSTEMS_QUERY);
    return result.records.map(record => record.get("systemId"));
  } finally {
    await session.close();
  }
}

/**
 * Return all direct AFFECTS edges that match one protocol.
 *
 * @param {string} protocol
 * @returns {Promise<{ fromSystem: string, toSystem: string, protocol: string }[]>}
 */
export async function listEdgesByProtocol(protocol) {
  const session = getSession();

  try {
    const result = await session.run(GET_EDGES_BY_PROTOCOL_QUERY, { protocol });
    return result.records.map(record => ({
      fromSystem: record.get("fromSystem"),
      toSystem: record.get("toSystem"),
      protocol: record.get("protocol")
    }));
  } finally {
    await session.close();
  }
}

/**
 * Return all systems that share one stored systemType value.
 *
 * @param {string} systemType
 * @returns {Promise<string[]>}
 */
export async function listSystemsByType(systemType) {
  const session = getSession();

  try {
    const result = await session.run(GET_SYSTEMS_BY_TYPE_QUERY, { systemType });
    return result.records.map(record => record.get("systemId"));
  } finally {
    await session.close();
  }
}

/**
 * Build a one-hop downstream subgraph for a selected system.
 *
 * The response shape matches what the frontend expects for small graph previews.
 *
 * @param {string} systemId
 * @returns {Promise<{ nodes: { id: string }[], edges: { from: string, to: string, protocol: string }[] }>}
 */
export async function getDownstreamGraph(systemId) {
  const session = getSession();

  try {
    const result = await session.run(GET_DOWNSTREAM_QUERY, { id: systemId });
    const nodes = new Map();
    const edges = new Map();

    for (const record of result.records) {
      const path = record.get("p");
      if (!path) continue;

      for (const segment of path.segments) {
        const from = segment.start.properties.systemId;
        const to = segment.end.properties.systemId;
        const protocol =
          segment.relationship?.properties?.protocol ||
          segment.relationship?.properties?.protocal ||
          "AFFECTS";

        nodes.set(from, { id: from });
        nodes.set(to, { id: to });
        edges.set(`${from}->${to}`, { from, to, protocol });
      }
    }

    nodes.set(systemId, { id: systemId });

    return {
      nodes: [...nodes.values()],
      edges: [...edges.values()]
    };
  } finally {
    await session.close();
  }
}

/**
 * Return all reachable downstream systems under the current propagate rules.
 *
 * @param {string} systemId
 * @returns {Promise<string[]>}
 */
export async function listAffectedSystems(systemId) {
  const session = getSession();

  try {
    const result = await session.run(GET_AFFECTED_QUERY, { id: systemId });
    return result.records.map(record => record.get("systemId"));
  } finally {
    await session.close();
  }
}

/**
 * Return possible upstream origin systems and their minimum hop count.
 *
 * @param {string} systemId
 * @returns {Promise<{ systemId: string, minHops: number }[]>}
 */
export async function listRootCauses(systemId) {
  const session = getSession();

  try {
    const result = await session.run(GET_ROOT_CAUSES_QUERY, { id: systemId });
    return result.records.map(record => ({
      systemId: record.get("systemId"),
      minHops: toPlainValue(record.get("minHops"))
    }));
  } finally {
    await session.close();
  }
}

/**
 * Return the full graph payload used by the main Cytoscape canvas.
 *
 * @returns {Promise<{ nodes: { id: string, properties: Record<string, unknown> }[], edges: { from: string, to: string, protocol: string, protocal: unknown, propagate: unknown, properties: Record<string, unknown> }[] }>}
 */
export async function getFullGraph() {
  const session = getSession();

  try {
    // Neo4j sessions do not support parallel implicit transactions, so these
    // reads must run sequentially when they share one session.
    const nodeResult = await session.run(GET_FULL_NODES_QUERY);
    const edgeResult = await session.run(GET_FULL_EDGES_QUERY);

    return {
      nodes: nodeResult.records.map(record => ({
        id: record.get("id"),
        properties: {
          systemId: record.get("id"),
          ...toPlainValue(record.get("properties") || {})
        }
      })),
      edges: edgeResult.records.map(record => ({
        from: record.get("from"),
        to: record.get("to"),
        protocol: record.get("protocol") || "AFFECTS",
        protocal: record.get("protocal"),
        propagate: record.get("propagate"),
        properties: {
          source: record.get("from"),
          target: record.get("to"),
          protocol: record.get("protocol") || "AFFECTS",
          protocal: record.get("protocal"),
          propagate: toPlainValue(record.get("propagate")),
          ...toPlainValue(record.get("properties") || {})
        }
      }))
    };
  } finally {
    await session.close();
  }
}
