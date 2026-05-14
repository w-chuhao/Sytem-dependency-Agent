import {
  CSV_FIELD_PATTERNS,
  normalizeSystemType,
  parseBoolean,
  readFirstValue
} from "./csvImportUtils.js";

export class CsvImportRowMapper {
  map(rawRow) {
    return this.sanitize(this.buildHeuristicRecord(rawRow));
  }

  buildHeuristicRecord(row) {
    const sourceSystemId = readFirstValue(row, CSV_FIELD_PATTERNS.sourceSystemId);
    const targetSystemId = readFirstValue(row, CSV_FIELD_PATTERNS.targetSystemId);
    const sourceSystemType = readFirstValue(row, CSV_FIELD_PATTERNS.sourceSystemType);
    const protocol = readFirstValue(row, CSV_FIELD_PATTERNS.protocol);
    const propagateValue = readFirstValue(row, CSV_FIELD_PATTERNS.propagate);
    const propagate = parseBoolean(propagateValue);
    const issues = [];

    if (!sourceSystemId) {
      issues.push("Missing source system identifier.");
    }

    if (!targetSystemId) {
      issues.push("Missing target system identifier.");
    }

    if (!propagateValue) {
      issues.push("Missing propagate value.");
    } else if (propagate === null) {
      issues.push(`Invalid propagate value "${propagateValue}". Use only true or false.`);
    }

    return {
      action: sourceSystemId && targetSystemId ? "upsert" : "skip",
      sourceSystemId,
      sourceSystemType: normalizeSystemType(sourceSystemType),
      targetSystemId,
      targetSystemType: "",
      protocol,
      propagate: propagate ?? true,
      confidence: issues.length === 0 ? 0.65 : 0.2,
      issues
    };
  }

  sanitize(record) {
    return {
      action: record?.action === "skip" ? "skip" : "upsert",
      sourceSystemId: String(record?.sourceSystemId || "").trim(),
      sourceSystemType: normalizeSystemType(record?.sourceSystemType),
      targetSystemId: String(record?.targetSystemId || "").trim(),
      targetSystemType: normalizeSystemType(record?.targetSystemType),
      protocol: String(record?.protocol || "AFFECTS").trim() || "AFFECTS",
      propagate: typeof record?.propagate === "boolean" ? record.propagate : true,
      confidence: Number.isFinite(Number(record?.confidence)) ? Number(record.confidence) : 0,
      issues: Array.isArray(record?.issues)
        ? record.issues.map(issue => String(issue).trim()).filter(Boolean)
        : []
    };
  }
}
