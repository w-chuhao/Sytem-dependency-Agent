const EDITABLE_IMPORT_HEADERS = [
  "source_system_id",
  "target_system_id",
  "source_system_type",
  "protocol",
  "propagate"
];

class CsvCell {
  value: unknown;

  /**
   * Stores a single value that can later be emitted as a valid CSV cell.
   */
  constructor(value) {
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

export class CsvImportRows {
  rows: any[];

  /**
   * Stores preview rows returned by the backend for CSV re-serialization.
   */
  constructor(rows) {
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
  serializeRow(row) {
    const mapped = row.mapped || {};
    const values = {
      source_system_id: mapped.sourceSystemId,
      target_system_id: mapped.targetSystemId,
      source_system_type: mapped.sourceSystemType,
      protocol: mapped.protocol,
      propagate: typeof mapped.propagate === "boolean" ? String(mapped.propagate) : mapped.propagate
    };

    return EDITABLE_IMPORT_HEADERS
      .map(header => new CsvCell(values[header]).toString())
      .join(",");
  }
}

/**
 * Builds editable CSV text from backend import preview rows.
 */
export function buildCsvFromImportRows(rows) {
  return new CsvImportRows(rows).toEditableCsv();
}
