/**
 * Insert zero-width breaks so long labels wrap inside Cytoscape nodes.
 *
 * @param {string} id
 * @returns {string}
 */
export function formatNodeLabel(id) {
  return String(id)
    .replace(/-/g, "-​")
    .replace(/_/g, "_​")
    .replace(/\//g, "/​");
}

/**
 * Pre-wrap a node label with real line breaks before Cytoscape renders it.
 *
 * Cytoscape's own wrapping is width-based, but long service names often contain
 * compact identifiers. Breaking them here gives predictable wrapping for IDs
 * such as payment_gateway_service or AccountServiceAPI.
 *
 * @param {string} id
 * @param {number} maxLineLength
 * @returns {string}
 */
export function wrapNodeLabel(id, maxLineLength) {
  const label = String(id)
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[-_/]+/g, " ")
    .trim();

  if (!label) return "";

  const lines = [];
  let currentLine = "";

  label.split(/\s+/).forEach(word => {
    const chunks = word.match(new RegExp(`.{1,${maxLineLength}}`, "g")) || [word];

    chunks.forEach(chunk => {
      const nextLine = currentLine ? `${currentLine} ${chunk}` : chunk;

      if (nextLine.length > maxLineLength && currentLine) {
        lines.push(currentLine);
        currentLine = chunk;
      } else {
        currentLine = nextLine;
      }
    });
  });

  if (currentLine) {
    lines.push(currentLine);
  }

  return lines.join("\n");
}

/**
 * Normalize property values for display in the telemetry panel.
 *
 * @param {unknown} value
 * @returns {string}
 */
export function formatPropertyValue(value) {
  if (value === null) return "null";
  if (value === undefined) return "undefined";
  if (typeof value === "boolean") return value ? "true" : "false";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
