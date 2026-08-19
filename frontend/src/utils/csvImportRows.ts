/** Serializes editable import rows using the optional stable source-ID column. */
const EDITABLE_IMPORT_HEADERS = [
  "source_system_id",
  "source_node_name",
  "source_node_type",
  "target_node_name",
  "target_node_type",
  "protocol",
  "propagate"
] as const;

type EditableImportHeader = typeof EDITABLE_IMPORT_HEADERS[number];
type CsvImportMappedRow = {
  sourceSystemId?: unknown;
  sourceNodeName?: unknown;
  sourceNodeType?: unknown;
  targetNodeName?: unknown;
  targetNodeType?: unknown;
  protocol?: unknown;
  propagate?: unknown;
};
type CsvImportPreviewRow = { mapped?: CsvImportMappedRow };

class CsvCell {
  constructor(public value: unknown) {}

  toString() {
    const text = String(this.value ?? "");
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, "\"\"")}"` : text;
  }
}

export class CsvImportRows {
  rows: CsvImportPreviewRow[];

  constructor(rows: unknown) {
    this.rows = Array.isArray(rows) ? rows : [];
  }

  toEditableCsv() {
    return [EDITABLE_IMPORT_HEADERS.join(","), ...this.rows.map(row => this.serializeRow(row))].join("\n");
  }

  serializeRow(row: CsvImportPreviewRow) {
    const mapped = row.mapped || {};
    const hasTarget = Boolean(mapped.targetNodeName);
    const values: Record<EditableImportHeader, unknown> = {
      source_system_id: mapped.sourceSystemId,
      source_node_name: mapped.sourceNodeName,
      source_node_type: mapped.sourceNodeType,
      target_node_name: hasTarget ? mapped.targetNodeName : "",
      target_node_type: hasTarget ? mapped.targetNodeType : "",
      protocol: hasTarget ? mapped.protocol : "",
      propagate: hasTarget && typeof mapped.propagate === "boolean" ? String(mapped.propagate) : ""
    };
    return EDITABLE_IMPORT_HEADERS.map(header => new CsvCell(values[header]).toString()).join(",");
  }
}

export function buildCsvFromImportRows(rows: unknown) {
  return new CsvImportRows(rows).toEditableCsv();
}
