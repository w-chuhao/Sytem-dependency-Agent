export { CsvImportService, csvImportService } from "./import/CsvImportService.js";
export { parseCsvText } from "./import/CsvTextParser.js";
import { csvImportService } from "./import/CsvImportService.js";

/**
 * Convenience wrapper that keeps older callers on the public CSV import API.
 */
export function importDependenciesFromCsv(input) {
  return csvImportService.importDependencies(input);
}
