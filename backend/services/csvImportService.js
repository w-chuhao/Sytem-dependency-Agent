export { CsvImportService, csvImportService } from "./import/CsvImportService.js";
export { parseCsvText } from "./import/CsvTextParser.js";
import { csvImportService } from "./import/CsvImportService.js";

export function importDependenciesFromCsv(input) {
  return csvImportService.importDependencies(input);
}
