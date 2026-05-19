import { upsertDependencyRow } from "../graphService.js";
import { resolveSystemReference } from "../textToCypherService.js";
import { CsvImportRecordValidator } from "./CsvImportRecordValidator.js";
import { CsvImportRowMapper } from "./CsvImportRowMapper.js";
import { csvTextParser } from "./CsvTextParser.js";
import { EditableCsvBuilder } from "./EditableCsvBuilder.js";
import { SystemReferenceCanonicalizer } from "./SystemReferenceCanonicalizer.js";

export class CsvImportService {
  /**
   * Wires the parser, mapper, validator, canonicalizer, CSV builder, and graph
   * persistence function used by the import workflow.
   */
  constructor({
    parser = csvTextParser,
    rowMapper = new CsvImportRowMapper(),
    validator = new CsvImportRecordValidator(),
    canonicalizer = new SystemReferenceCanonicalizer({ resolveSystemReference }),
    editableCsvBuilder = new EditableCsvBuilder(),
    persistDependency = upsertDependencyRow
  } = {}) {
    this.parser = parser;
    this.rowMapper = rowMapper;
    this.validator = validator;
    this.canonicalizer = canonicalizer;
    this.editableCsvBuilder = editableCsvBuilder;
    this.persistDependency = persistDependency;
  }

  /**
   * Runs the import pipeline in preview mode so no dependency rows are written.
   */
  async previewCsvImport(input) {
    return this.importDependencies({ ...input, apply: false });
  }

  /**
   * Runs the import pipeline in apply mode so valid rows can be persisted.
   */
  async applyCsvImport(input) {
    return this.importDependencies({ ...input, apply: true });
  }

  /**
   * Parses CSV text, maps each row, validates the result, and optionally writes
   * valid dependency relationships to the graph.
   */
  async importDependencies(input) {
    const csvText = String(input?.csvText || "");
    const apply = Boolean(input?.apply);
    const filename = String(input?.filename || "").trim();
    const { rows } = this.parser.parse(csvText);
    const results = [];

    for (let index = 0; index < rows.length; index += 1) {
      results.push(await this.mapImportRow(rows[index], index, filename));
    }

    const hasValidationErrors = results.some(row => row.issues.length > 0);
    const counts = await this.persistValidRows(results, { apply, hasValidationErrors });

    return {
      parsedRowCount: rows.length,
      importedCount: counts.importedCount,
      skippedCount: counts.skippedCount,
      hasValidationErrors,
      editableCsv: this.editableCsvBuilder.build(results),
      rows: results
    };
  }

  /**
   * Converts one parsed CSV row into the preview/apply result shown to users.
   */
  async mapImportRow(raw, index, filename) {
    const rawIssues = this.validator.validateRawRow(raw);
    const heuristicRecord = this.rowMapper.map(raw);
    const initialMapped = {
      ...heuristicRecord,
      issues: [...heuristicRecord.issues, ...rawIssues]
    };
    // Canonicalize imported system IDs against existing graph nodes before any
    // write. This lets messy CSV values reuse real nodes while still allowing
    // brand-new nodes when there is no plausible existing match.
    const mapped = await this.canonicalizer.canonicalize(raw, initialMapped, filename);

    return {
      rowNumber: index + 2,
      raw,
      mapped,
      issues: this.validator.validateMappedRecord(mapped),
      persisted: null
    };
  }

  /**
   * Writes valid mapped rows only when the request is in apply mode and the
   * entire preview is free of validation errors.
   */
  async persistValidRows(rows, { apply, hasValidationErrors }) {
    if (!apply || hasValidationErrors) {
      return {
        importedCount: 0,
        skippedCount: rows.length
      };
    }

    let importedCount = 0;
    let skippedCount = 0;

    for (const row of rows) {
      if (row.mapped.action === "upsert") {
        row.persisted = await this.persistDependency(row.mapped);
        importedCount += 1;
      } else {
        skippedCount += 1;
      }
    }

    return {
      importedCount,
      skippedCount
    };
  }
}

export const csvImportService = new CsvImportService();
