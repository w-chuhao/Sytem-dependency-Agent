import {
  CSV_FIELD_PATTERNS,
  normalizeSystemType,
  parseBoolean,
  readFirstValue
} from "./csvImportUtils.js";

export class CsvImportRowMapper {
  /**
   * Converts a raw CSV row into a sanitized dependency import record.
   */
  map(rawRow) {
    return this.sanitize(this.buildHeuristicRecord(rawRow));
  }

  /**
   * Reads known CSV header variants and builds the initial best-effort mapping.
   */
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

    let action = "skip";
    if (sourceSystemId && targetSystemId) {
      action = "upsert";
    }

    let confidence = 0.2;
    if (issues.length === 0) {
      confidence = 0.65;
    }

    return {
      action,
      sourceSystemId,
      sourceSystemType: normalizeSystemType(sourceSystemType),
      targetSystemId,
      targetSystemType: "",
      protocol,
      propagate: propagate ?? true,
      confidence,
      issues
    };
  }

  /**
   * Normalizes issue values into a clean string array.
   */
  sanitizeIssues(issues) {
    if (!Array.isArray(issues)) {
      return [];
    }

    const normalizedIssues = [];

    for (const issue of issues) {
      const normalizedIssue = String(issue).trim();

      if (normalizedIssue) {
        normalizedIssues.push(normalizedIssue);
      }
    }

    return normalizedIssues;
  }

  /**
   * Applies defaults and type coercion so downstream validation receives a stable record shape.
   */
  sanitize(record) {
    const confidence = Number(record?.confidence);

    return {
      action: record?.action === "skip" ? "skip" : "upsert",
      sourceSystemId: String(record?.sourceSystemId || "").trim(),
      sourceSystemType: normalizeSystemType(record?.sourceSystemType),
      targetSystemId: String(record?.targetSystemId || "").trim(),
      targetSystemType: normalizeSystemType(record?.targetSystemType),
      protocol: String(record?.protocol || "AFFECTS").trim() || "AFFECTS",
      propagate: typeof record?.propagate === "boolean" ? record.propagate : true,
      confidence: Number.isFinite(confidence) ? confidence : 0,
      issues: this.sanitizeIssues(record?.issues)
    };
  }
}
