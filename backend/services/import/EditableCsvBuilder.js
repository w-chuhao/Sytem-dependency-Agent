export class EditableCsvBuilder {
  constructor(headers = [
    "source_system_id",
    "target_system_id",
    "source_system_type",
    "protocol",
    "propagate"
  ]) {
    this.headers = headers;
  }

  build(rows) {
    return [
      this.headers.join(","),
      ...rows.map(row => this.buildRow(row))
    ].join("\n");
  }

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

  escapeCell(value) {
    const text = String(value ?? "");
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, "\"\"")}"` : text;
  }
}
