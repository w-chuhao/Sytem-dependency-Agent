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

export function normalizeHeader(header) {
  return String(header || "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "");
}

export function normalizeIdentifier(value) {
  return String(value || "")
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "");
}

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
