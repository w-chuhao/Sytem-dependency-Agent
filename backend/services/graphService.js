import { getSession } from "../neo4j.js";
import neo4j from "neo4j-driver";
import {
  GET_AFFECTED_QUERY,
  GET_DOWNSTREAM_QUERY,
  GET_EDGES_BY_PROTOCOL_QUERY,
  GET_FULL_EDGES_QUERY,
  GET_FULL_NODES_QUERY,
  GET_PROTOCOLS_QUERY,
  GET_ROOT_CAUSES_QUERY,
  GET_SYSTEM_CANDIDATES_QUERY,
  GET_SYSTEM_TYPES_QUERY,
  GET_SYSTEMS_BY_TYPE_QUERY,
  GET_SYSTEMS_QUERY,
  GET_SYSTEM_BY_ID_QUERY,
  MERGE_EDGE_QUERY,
  MERGE_SYSTEM_QUERY,
  UPSERT_DEPENDENCY_ROW_QUERY
} from "../queries/graphQueries.js";
import { toPlainValue } from "./plainValue.js";

// Even validated generated reads are capped again when converting records to
// response JSON. This keeps oversized results from flooding the chat response.
const GENERATED_CYPHER_ROW_LIMIT = 50;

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
 * Return each distinct stored systemType.
 *
 * This supports chat questions like "what system types are there?" and lets
 * the caller count the returned list when the user asks "how many".
 *
 * @returns {Promise<string[]>}
 */
export async function listSystemTypes() {
  const session = getSession();

  try {
    const result = await session.run(GET_SYSTEM_TYPES_QUERY);
    return result.records
      .map(record => record.get("systemType"))
      .filter(systemType => systemType !== null && systemType !== undefined && systemType !== "");
  } finally {
    await session.close();
  }
}

/**
 * Return each distinct stored AFFECTS relationship protocol.
 *
 * @returns {Promise<string[]>}
 */
export async function listProtocols() {
  const session = getSession();

  try {
    const result = await session.run(GET_PROTOCOLS_QUERY);
    return result.records
      .map(record => record.get("protocol"))
      .filter(protocol => protocol !== null && protocol !== undefined && protocol !== "");
  } finally {
    await session.close();
  }
}

/**
 * Upsert one dependency row that may create the source node, target node, and
 * their AFFECTS relationship in one deterministic write.
 *
 * This is the persistence primitive used by the CSV import flow after a row has
 * been normalized into the backend schema.
 *
 * @param {{
 *   sourceSystemId: string,
 *   sourceSystemType?: string,
 *   targetSystemId: string,
 *   targetSystemType?: string,
 *   protocol?: string,
 *   propagate?: boolean
 * }} input
 * @returns {Promise<{
 *   sourceSystemId: string,
 *   targetSystemId: string,
 *   sourceSystemType: string,
 *   targetSystemType: string,
 *   protocol: string,
 *   propagate: boolean
 * }>}
 */
export async function upsertDependencyRow(input) {
  const session = getSession();

  try {
    const result = await session.run(UPSERT_DEPENDENCY_ROW_QUERY, {
      sourceSystemId: String(input?.sourceSystemId || "").trim(),
      sourceSystemType: String(input?.sourceSystemType || "").trim(),
      targetSystemId: String(input?.targetSystemId || "").trim(),
      targetSystemType: String(input?.targetSystemType || "").trim(),
      protocol: String(input?.protocol || "AFFECTS").trim() || "AFFECTS",
      propagate: typeof input?.propagate === "boolean" ? input.propagate : true
    });
    const record = result.records[0];

    return {
      sourceSystemId: record.get("sourceSystemId"),
      targetSystemId: record.get("targetSystemId"),
      sourceSystemType: record.get("sourceSystemType"),
      targetSystemType: record.get("targetSystemType"),
      protocol: record.get("protocol"),
      propagate: toPlainValue(record.get("propagate"))
    };
  } finally {
    await session.close();
  }
}

/**
 * Return a ranked shortlist of candidate system ids from Neo4j for one
 * free-form user reference.
 *
 * This keeps entity resolution grounded in real nodes while avoiding sending
 * the full node list to Gemini on every request.
 *
 * @param {string} rawSystemId
 * @param {number} limit
 * @returns {Promise<string[]>}
 */
export async function listSystemCandidates(rawSystemId, limit = 40) {
  const queryLower = String(rawSystemId || "").toLowerCase().trim();
  if (!queryLower) {
    return [];
  }

  const queryCompact = queryLower.replace(/[^a-z0-9]+/g, "");
  const queryTokens = queryLower
    .split(/[^a-z0-9]+/)
    .map(token => token.trim())
    .filter(Boolean)
    .slice(0, 8);
  const safeLimit = Number.isFinite(limit) && limit > 0 ? Math.floor(limit) : 40;
  const session = getSession();

  try {
    const result = await session.run(GET_SYSTEM_CANDIDATES_QUERY, {
      queryLower,
      queryCompact,
      queryTokens,
      // Neo4j expects LIMIT parameters to be integers, not JS floating-point
      // numbers, so pass an explicit driver integer to avoid "40.0" errors.
      limit: neo4j.int(safeLimit)
    });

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

/**
 * Execute a validated read-only Cypher query generated by the chatbot fallback.
 *
 * This function assumes validation has already rejected write/admin clauses.
 * It still uses Neo4j's read transaction API so the driver routes the work as a
 * read and the database can enforce read semantics where configured.
 *
 * @param {string} cypher
 * @param {Record<string, unknown>} [params]
 * @returns {Promise<{ columns: string[], rows: Record<string, unknown>[], rowCount: number }>}
 */
export async function runReadOnlyCypher(cypher, params = {}) {
  const session = getSession();

  try {
    const result = await session.executeRead(tx => tx.run(cypher, params));
    const columns = result.records[0]?.keys || [];
    const rows = result.records.slice(0, GENERATED_CYPHER_ROW_LIMIT).map(record =>
      Object.fromEntries(record.keys.map(key => [key, toPlainValue(record.get(key))]))
    );

    return {
      columns,
      rows,
      rowCount: result.records.length
    };
  } finally {
    await session.close();
  }
}
