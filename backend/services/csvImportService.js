import { upsertDependencyRow } from "./graphService.js";
import { resolveSystemReference } from "./textToCypherService.js";

function parseBoolean(value) {
  const normalized = String(value ?? "").trim().toLowerCase();

  if (normalized === "true") {
    return true;
  }

  if (normalized === "false") {
    return false;
  }

  return null;
}

function normalizeSystemType(value) {
  const normalized = String(value || "").trim().toLowerCase();

  if (normalized === "internal") {
    return "Internal";
  }

  if (normalized === "external") {
    return "External";
  }

  return String(value || "").trim();
}

function normalizeHeader(header) {
  return String(header || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

function normalizeIdentifier(value) {
  return String(value || "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "");
}

function splitCsvLine(line) {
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

/**
 * Parse CSV text into plain row objects with normalized headers.
 *
 * This keeps the import self-contained without requiring a dedicated CSV
 * parser dependency for the first implementation.
 *
 * @param {string} csvText
 * @returns {{ headers: string[], rows: Record<string, string>[] }}
 */
export function parseCsvText(csvText) {
  const normalizedText = String(csvText || "").replace(/^\uFEFF/, "");
  const lines = normalizedText
    .split(/\r?\n/)
    .map(line => line.trimEnd())
    .filter(line => line.trim().length > 0);

  if (lines.length === 0) {
    return { headers: [], rows: [] };
  }

  const headers = splitCsvLine(lines[0]).map(normalizeHeader);
  const rows = lines.slice(1).map(line => {
    const values = splitCsvLine(line);
    return headers.reduce((row, header, index) => {
      row[header] = values[index] || "";
      return row;
    }, {});
  });

  return { headers, rows };
}

function readFirstValue(row, patterns) {
  for (const [header, value] of Object.entries(row)) {
    if (!value) {
      continue;
    }

    if (patterns.some(pattern => pattern.test(header))) {
      return String(value).trim();
    }
  }

  return "";
}

function buildHeuristicImport(row) {
  // Deterministic mapping for predictable CSV headers.
  const sourceSystemId = readFirstValue(row, [
    /^(source|from|upstream)_?(system_?)?(id)?$/,
    /^system_a$/,
    /^parent(_system)?$/
  ]);
  const targetSystemId = readFirstValue(row, [
    /^(target|to|downstream)_?(system_?)?(id)?$/,
    /^system_b$/,
    /^child(_system)?$/,
    /^affected(_system)?$/
  ]);
  const sourceSystemType = readFirstValue(row, [
    /^source.*type$/,
    /^from.*type$/,
    /^system_a_type$/
  ]);
  const protocol = readFirstValue(row, [/protocol/, /interface/, /channel/]);
  const propagateValue = readFirstValue(row, [/propagate/, /cascade/, /transitive/]);
  const propagate = parseBoolean(propagateValue);
  const issues = [];

  if (!sourceSystemId) {
    issues.push("Missing source system identifier.");
  }

  if (!targetSystemId) {
    issues.push("Missing target system identifier.");
  }

  if (!propagateValue) {
    issues.push("Missing propagate value.");
  } else if (propagate === null) {
    issues.push(`Invalid propagate value "${propagateValue}". Use only true or false.`);
  }

  return {
    action: sourceSystemId && targetSystemId ? "upsert" : "skip",
    sourceSystemId,
    sourceSystemType: normalizeSystemType(sourceSystemType),
    targetSystemId,
    targetSystemType: "",
    protocol,
    propagate: propagate ?? true,
    confidence: issues.length === 0 ? 0.65 : 0.2,
    issues
  };
}

function sanitizeImportRecord(record) {
  return {
    action: record?.action === "skip" ? "skip" : "upsert",
    sourceSystemId: String(record?.sourceSystemId || "").trim(),
    sourceSystemType: normalizeSystemType(record?.sourceSystemType),
    targetSystemId: String(record?.targetSystemId || "").trim(),
    targetSystemType: normalizeSystemType(record?.targetSystemType),
    protocol: String(record?.protocol || "AFFECTS").trim() || "AFFECTS",
    propagate: typeof record?.propagate === "boolean" ? record.propagate : true,
    confidence: Number.isFinite(Number(record?.confidence)) ? Number(record.confidence) : 0,
    issues: Array.isArray(record?.issues)
      ? record.issues.map(issue => String(issue).trim()).filter(Boolean)
      : []
  };
}

function validateRawCsvRow(rawRow) {
  const issues = [];
  const sourceSystemId = readFirstValue(rawRow, [
    /^(source|from|upstream)_?(system_?)?(id)?$/,
    /^system_a$/,
    /^parent(_system)?$/
  ]);
  const targetSystemId = readFirstValue(rawRow, [
    /^(target|to|downstream)_?(system_?)?(id)?$/,
    /^system_b$/,
    /^child(_system)?$/,
    /^affected(_system)?$/
  ]);
  const protocol = readFirstValue(rawRow, [/protocol/, /interface/, /channel/]);
  const propagateValue = readFirstValue(rawRow, [/propagate/, /cascade/, /transitive/]);

  if (!sourceSystemId) {
    issues.push("Missing source system identifier.");
  }

  if (!targetSystemId) {
    issues.push("Missing target system identifier.");
  }

  if (!protocol) {
    issues.push("Missing protocol.");
  }

  if (!propagateValue) {
    issues.push("Missing propagate value.");
  } else if (parseBoolean(propagateValue) === null) {
    issues.push(`Invalid propagate value "${propagateValue}". Use only true or false.`);
  }

  return issues;
}

function buildEditableCsv(rows) {
  const escapeCell = value => {
    const text = String(value ?? "");
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, "\"\"")}"` : text;
  };
  const headers = [
    "source_system_id",
    "target_system_id",
    "source_system_type",
    "protocol",
    "propagate"
  ];

  return [
    headers.join(","),
    ...rows.map(row =>
      headers
        .map(header => {
          const mapped = row.mapped || {};
          const values = {
            source_system_id: mapped.sourceSystemId,
            target_system_id: mapped.targetSystemId,
            source_system_type: mapped.sourceSystemType,
            protocol: mapped.protocol,
            propagate: typeof mapped.propagate === "boolean" ? String(mapped.propagate) : mapped.propagate
          };
          return escapeCell(values[header]);
        })
        .join(",")
    )
  ].join("\n");
}

async function canonicalizeImportSystems(rawRow, mappedRecord, filename) {
  const resolvedRecord = { ...mappedRecord };
  const issues = [...mappedRecord.issues];
  const rowContext = [
    `CSV import row from ${filename || "unknown.csv"}.`,
    `Row data: ${JSON.stringify(rawRow)}`
  ].join("\n");

  if (resolvedRecord.sourceSystemId) {
    const sourceResolution = await resolveSystemReference(
      `${rowContext}\nResolve the source system reference.`,
      resolvedRecord.sourceSystemId
    );

    if (sourceResolution.status === "resolved" && sourceResolution.resolvedSystemId) {
      const originalSourceSystemId = resolvedRecord.sourceSystemId;
      if (normalizeIdentifier(sourceResolution.resolvedSystemId) === normalizeIdentifier(originalSourceSystemId)) {
        resolvedRecord.sourceSystemId = sourceResolution.resolvedSystemId;
      }
    } else if (sourceResolution.status === "ambiguous") {
      issues.push(
        `Source system "${resolvedRecord.sourceSystemId}" is ambiguous. Top matches: ${sourceResolution.candidates
          .slice(0, 3)
          .map(candidate => candidate.systemId)
          .join(", ")}.`
      );
    }
  }

  if (resolvedRecord.targetSystemId) {
    const targetResolution = await resolveSystemReference(
      `${rowContext}\nResolve the target system reference.`,
      resolvedRecord.targetSystemId
    );

    if (targetResolution.status === "resolved" && targetResolution.resolvedSystemId) {
      const originalTargetSystemId = resolvedRecord.targetSystemId;
      if (normalizeIdentifier(targetResolution.resolvedSystemId) === normalizeIdentifier(originalTargetSystemId)) {
        resolvedRecord.targetSystemId = targetResolution.resolvedSystemId;
      }
    } else if (targetResolution.status === "ambiguous") {
      issues.push(
        `Target system "${resolvedRecord.targetSystemId}" is ambiguous. Top matches: ${targetResolution.candidates
          .slice(0, 3)
          .map(candidate => candidate.systemId)
          .join(", ")}.`
      );
    }
  }

  return {
    ...resolvedRecord,
    issues
  };
}

function validateImportRecord(record) {
  const issues = [...new Set(record.issues)];

  if (record.action === "skip") {
    return issues;
  }

  if (!record.sourceSystemId) {
    issues.push("Mapped row is missing sourceSystemId.");
  }

  if (!record.targetSystemId) {
    issues.push("Mapped row is missing targetSystemId.");
  }

  if (!record.protocol) {
    issues.push("Mapped row is missing protocol.");
  }

  if (record.sourceSystemType && !["Internal", "External"].includes(record.sourceSystemType)) {
    issues.push("sourceSystemType must be Internal or External when provided.");
  }

  return issues;
}

/**
 * Parse CSV content, normalize each row into the graph schema, and optionally
 * persist the result to Neo4j.
 *
 * The import uses deterministic header mapping, validates each row, and
 * optionally writes valid rows to Neo4j.
 *
 * @param {{
 *   csvText: string,
 *   filename?: string,
 *   apply?: boolean
 * }} input
 * @returns {Promise<{
 *   parsedRowCount: number,
 *   importedCount: number,
 *   skippedCount: number,
 *   rows: {
 *     rowNumber: number,
 *     raw: Record<string, string>,
 *     mapped: {
 *       action: string,
 *       sourceSystemId: string,
 *       sourceSystemType: string,
 *       targetSystemId: string,
 *       targetSystemType: string,
 *       protocol: string,
 *       propagate: boolean,
 *       confidence: number,
 *       issues: string[]
 *     },
 *     issues: string[],
 *     persisted: Record<string, unknown> | null
 *   }[]
 * }>}
 */
export async function importDependenciesFromCsv(input) {
  const csvText = String(input?.csvText || "");
  const apply = Boolean(input?.apply);
  const filename = String(input?.filename || "").trim();
  const { rows } = parseCsvText(csvText);
  const results = [];
  let importedCount = 0;
  let skippedCount = 0;

  for (let index = 0; index < rows.length; index += 1) {
    const raw = rows[index];
    const rawIssues = validateRawCsvRow(raw);
    const heuristicRecord = sanitizeImportRecord(buildHeuristicImport(raw));
    const initialMapped = {
      ...heuristicRecord,
      issues: [...heuristicRecord.issues, ...rawIssues]
    };
    // Canonicalize imported system IDs against existing graph nodes before any
    // write. This lets messy CSV values reuse real nodes while still allowing
    // brand-new nodes when there is no plausible existing match.
    const mapped = await canonicalizeImportSystems(raw, initialMapped, filename);
    const issues = validateImportRecord(mapped);

    results.push({
      rowNumber: index + 2,
      raw,
      mapped,
      issues,
      persisted: null
    });
  }

  const hasValidationErrors = results.some(row => row.issues.length > 0);

  if (apply && !hasValidationErrors) {
    for (const row of results) {
      if (row.mapped.action === "upsert") {
        row.persisted = await upsertDependencyRow(row.mapped);
        importedCount += 1;
      } else {
        skippedCount += 1;
      }
    }
  } else {
    skippedCount = results.length;
  }

  return {
    parsedRowCount: rows.length,
    importedCount,
    skippedCount,
    hasValidationErrors,
    editableCsv: buildEditableCsv(results),
    rows: results
  };
}
