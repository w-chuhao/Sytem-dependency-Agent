export class CsvImportRequest {
  /**
   * Captures the raw Express request pieces needed by the CSV import endpoint.
   */
  constructor(req) {
    this.isRawText = typeof req.body === "string";
    this.body = req.body;
    this.query = req.query;
  }

  /**
   * Reads CSV text from either a raw text body or a JSON body field.
   */
  get csvText() {
    return this.isRawText ? this.body : String(this.body?.csvText || "").trim();
  }

  /**
   * Reads the uploaded filename when provided, regardless of body format.
   */
  get filename() {
    return this.isRawText
      ? String(this.query?.filename || "")
      : String(this.body?.filename || "");
  }

  /**
   * Converts the apply flag into a boolean so the service can choose preview or write mode.
   */
  get apply() {
    return this.isRawText
      ? String(this.query?.apply || "").toLowerCase() === "true"
      : Boolean(this.body?.apply);
  }

  /**
   * Checks that the request contains CSV content before any parsing starts.
   */
  get isValid() {
    return Boolean(this.csvText);
  }

  /**
   * Produces the normalized input object expected by CsvImportService.
   */
  toServiceInput() {
    return {
      csvText: this.csvText,
      filename: this.filename,
      apply: this.apply
    };
  }
}
