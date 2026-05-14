const EDITABLE_IMPORT_HEADERS = [
  "source_system_id",
  "target_system_id",
  "source_system_type",
  "protocol",
  "propagate"
];

class CsvCell {
  constructor(value) {
    this.value = value;
  }

  toString() {
    const text = String(this.value ?? "");
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, "\"\"")}"` : text;
  }
}

export class CsvImportRows {
  constructor(rows) {
    this.rows = Array.isArray(rows) ? rows : [];
  }

  toEditableCsv() {
    return [
      EDITABLE_IMPORT_HEADERS.join(","),
      ...this.rows.map(row => this.serializeRow(row))
    ].join("\n");
  }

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

export function buildCsvFromImportRows(rows) {
  return new CsvImportRows(rows).toEditableCsv();
}
