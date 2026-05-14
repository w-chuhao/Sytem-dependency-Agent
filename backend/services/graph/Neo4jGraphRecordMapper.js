import { toPlainValue } from "../plainValue.js";

/**
 * Converts Neo4j driver records into plain JSON-safe response objects.
 *
 * Keeping this logic outside GraphService makes the service methods read like
 * use cases while all Neo4j-specific value conversion stays here.
 */
export class Neo4jGraphRecordMapper {
  /**
   * Map a single System node lookup result.
   *
   * @param {import("neo4j-driver").Record} record
   * @returns {{ systemId: string, properties: Record<string, unknown> }}
   */
  static system(record) {
    return {
      systemId: record.get("systemId"),
      properties: toPlainValue(record.get("properties") || {})
    };
  }

  /**
   * Map the write result returned after upserting one dependency row.
   */
  static dependencyRow(record) {
    return {
      sourceSystemId: record.get("sourceSystemId"),
      targetSystemId: record.get("targetSystemId"),
      sourceSystemType: record.get("sourceSystemType"),
      targetSystemType: record.get("targetSystemType"),
      protocol: record.get("protocol"),
      propagate: toPlainValue(record.get("propagate"))
    };
  }

  /**
   * Map one AFFECTS relationship returned by the protocol filter endpoint.
   */
  static edgeByProtocol(record) {
    return {
      fromSystem: record.get("fromSystem"),
      toSystem: record.get("toSystem"),
      protocol: record.get("protocol")
    };
  }

  /**
   * Map an upstream candidate plus its shortest path length to the failed node.
   */
  static rootCause(record) {
    return {
      systemId: record.get("systemId"),
      minHops: toPlainValue(record.get("minHops"))
    };
  }

  /**
   * Map one node for the full Cytoscape graph response.
   */
  static fullNode(record) {
    const id = record.get("id");

    return {
      id,
      properties: {
        systemId: id,
        ...toPlainValue(record.get("properties") || {})
      }
    };
  }

  /**
   * Map one relationship for the full Cytoscape graph response.
   *
   * `protocal` is preserved only for legacy database compatibility. New code
   * should read and write `protocol`.
   */
  static fullEdge(record) {
    const from = record.get("from");
    const to = record.get("to");
    const protocol = record.get("protocol") || "AFFECTS";
    const protocal = record.get("protocal");
    const propagate = record.get("propagate");

    return {
      from,
      to,
      protocol,
      protocal,
      propagate,
      properties: {
        source: from,
        target: to,
        protocol,
        protocal,
        propagate: toPlainValue(propagate),
        ...toPlainValue(record.get("properties") || {})
      }
    };
  }

  /**
   * Convert a validated read-only Cypher result into table-like JSON.
   *
   * The full row count is kept, but rows are sliced to the caller's limit so
   * generated chatbot queries cannot flood the response body.
   */
  static generatedCypherResult(result, rowLimit) {
    const columns = result.records[0]?.keys || [];
    const rows = result.records.slice(0, rowLimit).map(record =>
      Object.fromEntries(record.keys.map(key => [key, toPlainValue(record.get(key))]))
    );

    return {
      columns,
      rows,
      rowCount: result.records.length
    };
  }
}
