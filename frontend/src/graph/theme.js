/**
 * Read Cytoscape theme values from CSS custom properties.
 *
 * This lets the canvas styling stay aligned with the CSS theme without hardcoding
 * visual tokens directly inside React components.
 *
 * @returns {{
 *   nodeBg: string,
 *   nodeDefaultBg: string,
 *   nodeText: string,
 *   nodeBrightText: string,
 *   nodeSelectedBg: string,
 *   nodeAffectedBg: string,
 *   nodeHighlightText: string,
 *   edgeColor: string,
 *   nodeFontSize: number,
 *   edgeFontSize: number,
 *   nodeSize: number,
 *   labelMaxWidth: number
 * }}
 */
export function readCyTheme() {
  const root = getComputedStyle(document.documentElement);
  const get = (name, fallback) => root.getPropertyValue(name).trim() || fallback;
  const getNum = (name, fallback) => {
    const raw = root.getPropertyValue(name).trim();
    const parsed = Number(raw);
    return Number.isFinite(parsed) ? parsed : fallback;
  };

  return {
    nodeBg: get("--cy-node-bg", "#e3a33b"),
    nodeDefaultBg: get("--cy-node-default-bg", "#e7d34f"),
    nodeText: get("--cy-node-text", "#1b1b1b"),
    nodeBrightText: get("--cy-node-bright-text", "#1b1b1b"),
    nodeSelectedBg: get("--cy-node-selected-bg", "#1f3a63"),
    nodeAffectedBg: get("--cy-node-affected-bg", "#d43a3a"),
    nodeHighlightText: get("--cy-node-highlight-text", "#ffffff"),
    edgeColor: get("--cy-edge-color", "#95a3b5"),
    nodeFontSize: getNum("--cy-node-font-size", 11),
    edgeFontSize: getNum("--cy-edge-font-size", 9),
    nodeSize: getNum("--cy-node-size", 96),
    labelMaxWidth: getNum("--cy-label-max-width", 78)
  };
}
