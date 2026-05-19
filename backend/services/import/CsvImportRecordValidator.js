import {
  CSV_FIELD_PATTERNS,
  parseBoolean,
  readFirstValue
} from "./csvImportUtils.js";

export class CsvImportRecordValidator {
  /**
   * Validates the original CSV row before mapping so missing or malformed fields
   * can be reported against the user's uploaded data.
   */
  validateRawRow(rawRow) {
    const issues = [];
    const sourceSystemId = readFirstValue(rawRow, CSV_FIELD_PATTERNS.sourceSystemId);
    const targetSystemId = readFirstValue(rawRow, CSV_FIELD_PATTERNS.targetSystemId);
    const protocol = readFirstValue(rawRow, CSV_FIELD_PATTERNS.protocol);
    const propagateValue = readFirstValue(rawRow, CSV_FIELD_PATTERNS.propagate);

    if (!sourceSystemId) {
      issues.push("Missing source system identifier.");
    }

    if (!targetSystemId) {
      issues.push("Missing target system identifier.");
    }

    if (!protocol) {
      issues.push("Missing protocol.");
    }

    if (!propagateValue) {
      issues.push("Missing propagate value.");
    } else if (parseBoolean(propagateValue) === null) {
      issues.push(`Invalid propagate value "${propagateValue}". Use only true or false.`);
    }

    return issues;
  }

  /**
   * Validates the normalized import record before it is previewed or persisted.
   */
  validateMappedRecord(record) {
    const issues = [...new Set(record.issues)];

    if (record.action === "skip") {
      return issues;
    }

    if (!record.sourceSystemId) {
      issues.push("Mapped row is missing sourceSystemId.");
    }

    if (!record.targetSystemId) {
      issues.push("Mapped row is missing targetSystemId.");
    }

    if (!record.protocol) {
      issues.push("Mapped row is missing protocol.");
    }

    if (record.sourceSystemType && !["Internal", "External"].includes(record.sourceSystemType)) {
      issues.push("sourceSystemType must be Internal or External when provided.");
    }

    return issues;
  }
}
