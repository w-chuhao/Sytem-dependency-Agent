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
