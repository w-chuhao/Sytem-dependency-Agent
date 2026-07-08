/**
 * Defines frontend utility helpers for csv import rows.
 */
const EDITABLE_IMPORT_HEADERS = [
  "source_system_id",
  "source_display_name",
  "source_system_type",
  "source_tier",
  "source_component_kind",
  "source_owner_domain",
  "target_system_id",
  "protocol",
  "interaction_type",
  "impact",
  "propagate",
  "reason"
] as const;

type EditableImportHeader = typeof EDITABLE_IMPORT_HEADERS[number];

type CsvImportMappedRow = {
  sourceSystemId?: unknown;
  sourceDisplayName?: unknown;
  sourceSystemType?: unknown;
  sourceTier?: unknown;
  sourceComponentKind?: unknown;
  sourceOwnerDomain?: unknown;
  targetSystemId?: unknown;
  protocol?: unknown;
  interactionType?: unknown;
  impact?: unknown;
  propagate?: unknown;
  reason?: unknown;
};

type CsvImportPreviewRow = {
  mapped?: CsvImportMappedRow;
};

/**
 * Encapsulates csv cell behavior.
 */
class CsvCell {
  value: unknown;

  /**
   * Stores a single value that can later be emitted as a valid CSV cell.
   */
  constructor(value: unknown) {
    this.value = value;
  }

  /**
   * Serializes the cell, escaping it when CSV syntax requires quoting.
   */
  toString() {
    const text = String(this.value ?? "");
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, "\"\"")}"` : text;
  }
}

/**
 * Encapsulates csv import rows behavior.
 */
export class CsvImportRows {
  rows: CsvImportPreviewRow[];

  /**
   * Stores preview rows returned by the backend for CSV re-serialization.
   */
  constructor(rows: unknown) {
    this.rows = Array.isArray(rows) ? rows : [];
  }

  /**
   * Converts the import preview rows into editable CSV text.
   */
  toEditableCsv() {
    return [
      EDITABLE_IMPORT_HEADERS.join(","),
      ...this.rows.map(row => this.serializeRow(row))
    ].join("\n");
  }

  /**
   * Serializes one backend import row using the editable import header order.
   */
  serializeRow(row: CsvImportPreviewRow) {
    const mapped = row.mapped || {};
    const hasTarget = Boolean(mapped.targetSystemId);
    const values: Record<EditableImportHeader, unknown> = {
      source_system_id: mapped.sourceSystemId,
      source_display_name: mapped.sourceDisplayName,
      source_system_type: mapped.sourceSystemType,
      source_tier: mapped.sourceTier,
      source_component_kind: mapped.sourceComponentKind,
      source_owner_domain: mapped.sourceOwnerDomain,
      target_system_id: mapped.targetSystemId,
      protocol: hasTarget ? mapped.protocol : "",
      interaction_type: hasTarget ? mapped.interactionType : "",
      impact: hasTarget ? mapped.impact : "",
      propagate: hasTarget && typeof mapped.propagate === "boolean" ? String(mapped.propagate) : hasTarget ? mapped.propagate : "",
      reason: hasTarget ? mapped.reason : ""
    };

    return EDITABLE_IMPORT_HEADERS
      .map(header => new CsvCell(values[header]).toString())
      .join(",");
  }
}

/**
 * Builds editable CSV text from backend import preview rows.
 */
export function buildCsvFromImportRows(rows: unknown) {
  return new CsvImportRows(rows).toEditableCsv();
}
