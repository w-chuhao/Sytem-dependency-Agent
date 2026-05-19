/**
 * Map a stored system type into a smaller visual tier used by Cytoscape styling.
 *
 * @param {string | undefined} systemType
 * @returns {"default" | "internal" | "external"}
 */
export function getNodeTier(systemType) {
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
