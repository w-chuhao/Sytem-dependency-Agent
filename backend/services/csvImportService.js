import { GoogleGenAI } from "@google/genai";
import { CSV_IMPORT_SYSTEM_PROMPT } from "../config/csvImportPrompt.js";
import { upsertDependencyRow } from "./graphService.js";
import { resolveSystemReference } from "./textToCypherService.js";

const GEMINI_MODEL = "gemini-2.5-flash-lite";
const RETRYABLE_STATUS_CODES = new Set([429, 500, 503]);
const MAX_RETRIES = 2;
const BASE_RETRY_DELAY_MS = 500;

function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

function getAiClient() {
  const apiKey = process.env.GEMINI_API_KEY?.trim();

  if (!apiKey) {
    return null;
  }

  return new GoogleGenAI({ apiKey });
}

function logGeminiCall(purpose) {
  console.log(`[Gemini] ${purpose} using ${GEMINI_MODEL}`);
}

function getErrorStatus(error) {
  const candidates = [
    error?.status,
    error?.statusCode,
    error?.code,
    error?.cause?.status,
    error?.cause?.statusCode,
    error?.response?.status
  ];

  for (const candidate of candidates) {
    const parsed = Number(candidate);
    if (Number.isInteger(parsed) && parsed >= 400 && parsed <= 599) {
      return parsed;
    }
  }

  return null;
}

function parseJsonResponse(text) {
  const trimmed = String(text || "").trim();
  const fenced = trimmed.match(/```json\s*([\s\S]*?)```/i);
  return JSON.parse(fenced?.[1] || trimmed);
}

function parseBoolean(value) {
  const normalized = String(value ?? "").trim().toLowerCase();

  if (!normalized) {
    return null;
  }

  if (["true", "yes", "y", "1"].includes(normalized)) {
    return true;
  }

  if (["false", "no", "n", "0"].includes(normalized)) {
    return false;
  }

  return null;
}

function normalizeHeader(header) {
  return String(header || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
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
  // Heuristic fallback for predictable CSV headers. Gemini is optional; this
  // path keeps imports working when the file already uses recognizable column
  // names or when the API key is unavailable.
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
  const targetSystemType = readFirstValue(row, [
    /^target.*type$/,
    /^to.*type$/,
    /^system_b_type$/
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

  return {
    action: sourceSystemId && targetSystemId ? "upsert" : "skip",
    sourceSystemId,
    sourceSystemType,
    targetSystemId,
    targetSystemType,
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
    sourceSystemType: String(record?.sourceSystemType || "").trim(),
    targetSystemId: String(record?.targetSystemId || "").trim(),
    targetSystemType: String(record?.targetSystemType || "").trim(),
    protocol: String(record?.protocol || "AFFECTS").trim() || "AFFECTS",
    propagate: typeof record?.propagate === "boolean" ? record.propagate : true,
    confidence: Number.isFinite(Number(record?.confidence)) ? Number(record.confidence) : 0,
    issues: Array.isArray(record?.issues)
      ? record.issues.map(issue => String(issue).trim()).filter(Boolean)
      : []
  };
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
      resolvedRecord.sourceSystemId = sourceResolution.resolvedSystemId;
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
      resolvedRecord.targetSystemId = targetResolution.resolvedSystemId;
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

async function mapRowWithGemini(row, filename) {
  const ai = getAiClient();

  if (!ai) {
    return null;
  }

  const prompt = [
    CSV_IMPORT_SYSTEM_PROMPT,
    "",
    `Filename: ${filename || "unknown.csv"}`,
    `CSV row: ${JSON.stringify(row)}`
  ].join("\n");

  for (let attempt = 0; attempt <= MAX_RETRIES; attempt += 1) {
    try {
      logGeminiCall("CSV row mapping");
      const response = await ai.models.generateContent({
        model: GEMINI_MODEL,
        contents: prompt
      });

      return sanitizeImportRecord(parseJsonResponse(response.text));
    } catch (error) {
      const status = getErrorStatus(error);
      const canRetry = RETRYABLE_STATUS_CODES.has(status) && attempt < MAX_RETRIES;

      if (!canRetry) {
        return null;
      }

      await delay(BASE_RETRY_DELAY_MS * 2 ** attempt);
    }
  }

  return null;
}

function validateImportRecord(record) {
  const issues = [...record.issues];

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

  return issues;
}

/**
 * Parse CSV content, normalize each row into the graph schema, and optionally
 * persist the result to Neo4j.
 *
 * The import uses Gemini as a mapper when available, but it always validates
 * and writes rows through deterministic backend logic.
 *
 * @param {{
 *   csvText: string,
 *   filename?: string,
 *   apply?: boolean,
 *   useAi?: boolean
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
  const useAi = input?.useAi !== false;
  const filename = String(input?.filename || "").trim();
  const { rows } = parseCsvText(csvText);
  const results = [];
  let importedCount = 0;
  let skippedCount = 0;

  for (let index = 0; index < rows.length; index += 1) {
    const raw = rows[index];
    const heuristicRecord = sanitizeImportRecord(buildHeuristicImport(raw));
    const aiRecord = useAi ? await mapRowWithGemini(raw, filename) : null;
    // Prefer the AI-mapped row only when it has enough structure to upsert.
    // Otherwise keep the deterministic header-based fallback.
    const initialMapped = aiRecord && aiRecord.action === "upsert" ? aiRecord : heuristicRecord;
    // Canonicalize imported system IDs against existing graph nodes before any
    // write. This lets messy CSV values reuse real nodes while still allowing
    // brand-new nodes when there is no plausible existing match.
    const mapped = await canonicalizeImportSystems(raw, initialMapped, filename);
    const issues = validateImportRecord(mapped);
    let persisted = null;

    if (mapped.action === "upsert" && issues.length === 0 && apply) {
      persisted = await upsertDependencyRow(mapped);
      importedCount += 1;
    } else {
      skippedCount += 1;
    }

    results.push({
      rowNumber: index + 2,
      raw,
      mapped,
      issues,
      persisted
    });
  }

  return {
    parsedRowCount: rows.length,
    importedCount,
    skippedCount,
    rows: results
  };
}
