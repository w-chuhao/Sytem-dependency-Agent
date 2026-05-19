/**
 * Converts CSV boolean text into true, false, or null when the value is invalid.
 */
export function parseBoolean(value) {
  const normalized = String(value ?? "").trim().toLowerCase();

  if (normalized === "true") {
    return true;
  }

  if (normalized === "false") {
    return false;
  }

  return null;
}

/**
 * Normalizes recognized system type labels while preserving unknown text for validation.
 */
export function normalizeSystemType(value) {
  const normalized = String(value || "").trim().toLowerCase();

  if (normalized === "internal") {
    return "Internal";
  }

  if (normalized === "external") {
    return "External";
  }

  return String(value || "").trim();
}

/**
 * Converts a CSV header into the normalized snake_case form used for matching.
 */
export function normalizeHeader(header) {
  return String(header || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

/**
 * Produces a lowercase alphanumeric identifier for loose system ID comparisons.
 */
export function normalizeIdentifier(value) {
  return String(value || "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "");
}

/**
 * Finds the first non-empty row value whose normalized header matches one of the patterns.
 */
export function readFirstValue(row, patterns) {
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

export const CSV_FIELD_PATTERNS = {
  sourceSystemId: [
    /^(source|from|upstream)_?(system_?)?(id)?$/,
    /^system_a$/,
    /^parent(_system)?$/
  ],
  targetSystemId: [
    /^(target|to|downstream)_?(system_?)?(id)?$/,
    /^system_b$/,
    /^child(_system)?$/,
    /^affected(_system)?$/
  ],
  sourceSystemType: [
    /^source.*type$/,
    /^from.*type$/,
    /^system_a_type$/
  ],
  protocol: [/protocol/, /interface/, /channel/],
  propagate: [/propagate/, /cascade/, /transitive/]
};
