export class EditableCsvBuilder {
  /**
   * Stores the column order used when returning editable CSV content to the UI.
   */
  constructor(headers = [
    "source_system_id",
    "target_system_id",
    "source_system_type",
    "protocol",
    "propagate"
  ]) {
    this.headers = headers;
  }

  /**
   * Serializes mapped import rows back into CSV text with the configured headers.
   */
  build(rows) {
    return [
      this.headers.join(","),
      ...rows.map(row => this.buildRow(row))
    ].join("\n");
  }

  /**
   * Builds one CSV output line from a mapped import row.
   */
  buildRow(row) {
    const mapped = row.mapped || {};
    const values = {
      source_system_id: mapped.sourceSystemId,
      target_system_id: mapped.targetSystemId,
      source_system_type: mapped.sourceSystemType,
      protocol: mapped.protocol,
      propagate: typeof mapped.propagate === "boolean" ? String(mapped.propagate) : mapped.propagate
    };

    return this.headers
      .map(header => this.escapeCell(values[header]))
      .join(",");
  }

  /**
   * Escapes a CSV cell when it contains quotes, commas, or line breaks.
   */
  escapeCell(value) {
    const text = String(value ?? "");
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, "\"\"")}"` : text;
  }
}
