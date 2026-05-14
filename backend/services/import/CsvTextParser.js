import { normalizeHeader } from "./csvImportUtils.js";

export class CsvTextParser {
  parse(csvText) {
    const normalizedText = String(csvText || "").replace(/^\uFEFF/, "");
    const lines = normalizedText
      .split(/\r?\n/)
      .map(line => line.trimEnd())
      .filter(line => line.trim().length > 0);

    if (lines.length === 0) {
      return { headers: [], rows: [] };
    }

    const headers = this.splitLine(lines[0]).map(normalizeHeader);
    const rows = lines.slice(1).map(line => {
      const values = this.splitLine(line);
      return headers.reduce((row, header, index) => {
        row[header] = values[index] || "";
        return row;
      }, {});
    });

    return { headers, rows };
  }

  splitLine(line) {
    const cells = [];
    let current = "";
    let inQuotes = false;

    for (let index = 0; index < line.length; index += 1) {
      const char = line[index];
      const next = line[index + 1];

      if (char === "\"") {
        if (inQuotes && next === "\"") {
          current += "\"";
          index += 1;
        } else {
          inQuotes = !inQuotes;
        }
        continue;
      }

      if (char === "," && !inQuotes) {
        cells.push(current);
        current = "";
        continue;
      }

      current += char;
    }

    cells.push(current);
    return cells.map(cell => cell.trim());
  }
}

export const csvTextParser = new CsvTextParser();

export function parseCsvText(csvText) {
  return csvTextParser.parse(csvText);
}
