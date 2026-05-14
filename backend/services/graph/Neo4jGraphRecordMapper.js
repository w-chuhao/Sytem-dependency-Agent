import { toPlainValue } from "../plainValue.js";

export class Neo4jGraphRecordMapper {
  static system(record) {
    return {
      systemId: record.get("systemId"),
      properties: toPlainValue(record.get("properties") || {})
    };
  }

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

  static edgeByProtocol(record) {
    return {
      fromSystem: record.get("fromSystem"),
      toSystem: record.get("toSystem"),
      protocol: record.get("protocol")
    };
  }

  static rootCause(record) {
    return {
      systemId: record.get("systemId"),
      minHops: toPlainValue(record.get("minHops"))
    };
  }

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
