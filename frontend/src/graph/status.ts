/**
 * Map stored graph metadata into the visual runtime tier used by Cytoscape styling.
 *
 * @param {string | undefined} tier
 * @param {string | undefined} systemType
 * @returns {"default" | "web" | "app" | "database" | "queue" | "external" | "customer"}
 */
export function getNodeTier(tier, systemType) {
  const normalizedTier = String(tier || "").trim().toLowerCase();
  if (["web", "app", "database", "queue", "external", "customer"].includes(normalizedTier)) {
    return normalizedTier;
  }

  const normalized = String(systemType || "").trim().toLowerCase();
  if (normalized === "external") return "external";

  return "default";
}

/**
 * Map system type into an ownership/scope style that does not compete with tier color.
 *
 * @param {string | undefined} systemType
 * @returns {"default" | "internal" | "external"}
 */
export function getNodeScope(systemType) {
  const normalized = String(systemType || "").trim().toLowerCase();
  if (normalized === "internal") return "internal";
  if (normalized === "external") return "external";
  return "default";
}

/**
 * Decide how a node should be highlighted for the active query mode.
 *
 * @param {{
 *   id: string,
 *   selected: string,
 *   queryMode: string,
 *   affectedSet: Set<string>,
 *   protocolNodeSet: Set<string>,
 *   typedSystemSet: Set<string>,
 *   rootCauseSet: Set<string>
 * }} input
 * @returns {"selected" | "affected" | "normal"}
 */
export function getNodeStatus({
  id,
  selected,
  queryMode,
  affectedSet,
  protocolNodeSet,
  typedSystemSet,
  rootCauseSet
}) {
  if (queryMode === "impact-analysis" || queryMode === "root-cause-analysis") {
    if (id === selected) return "selected";
    if (queryMode === "impact-analysis" && affectedSet.has(id)) return "affected";
    if (queryMode === "root-cause-analysis" && rootCauseSet.has(id)) return "affected";
    return "normal";
  }

  if (queryMode === "edges-by-protocol") {
    return protocolNodeSet.has(id) ? "affected" : "normal";
  }

  if (queryMode === "systems-by-type") {
    return typedSystemSet.has(id) ? "affected" : "normal";
  }

  return "normal";
}
