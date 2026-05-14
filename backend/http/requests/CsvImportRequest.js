export class CsvImportRequest {
  constructor(req) {
    this.isRawText = typeof req.body === "string";
    this.body = req.body;
    this.query = req.query;
  }

  get csvText() {
    return this.isRawText ? this.body : String(this.body?.csvText || "").trim();
  }

  get filename() {
    return this.isRawText
      ? String(this.query?.filename || "")
      : String(this.body?.filename || "");
  }

  get apply() {
    return this.isRawText
      ? String(this.query?.apply || "").toLowerCase() === "true"
      : Boolean(this.body?.apply);
  }

  get isValid() {
    return Boolean(this.csvText);
  }

  toServiceInput() {
    return {
      csvText: this.csvText,
      filename: this.filename,
      apply: this.apply
    };
  }
}
