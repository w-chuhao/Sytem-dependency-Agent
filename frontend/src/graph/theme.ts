/**
 * Read Cytoscape theme values from CSS custom properties.
 *
 * This lets the canvas styling stay aligned with the CSS theme without hardcoding
 * visual tokens directly inside React components.
 *
 * @returns {{
 *   nodeWebBg: string,
 *   nodeAppBg: string,
 *   nodeDatabaseBg: string,
 *   nodeQueueBg: string,
 *   nodeExternalBg: string,
 *   nodeCustomerBg: string,
 *   nodeDefaultBg: string,
 *   nodeText: string,
 *   nodeBrightText: string,
 *   nodePrimaryBorder: string,
 *   nodeSelectedBg: string,
 *   nodeSelectedBorder: string,
 *   nodeAffectedBg: string,
 *   nodeAffectedBorder: string,
 *   nodeHighlightText: string,
 *   edgeColor: string,
 *   graphBorder: string,
 *   edgeText: string,
 *   nodeFontSize: number,
 *   edgeFontSize: number,
 *   labelMaxWidth: number
 * }}
 */
export function readCyTheme() {
  const root = getComputedStyle(document.documentElement);

  // Read a CSS custom property as a string token with a fallback.
  const get = (name, fallback) => root.getPropertyValue(name).trim() || fallback;

  // Read a CSS custom property as a number so Cytoscape can consume dimensions.
  const getNum = (name, fallback) => {
    const raw = root.getPropertyValue(name).trim();
    const parsed = Number(raw);
    return Number.isFinite(parsed) ? parsed : fallback;
  };

  return {
    nodeWebBg: get("--cy-node-web-bg", "#2F80ED"),
    nodeAppBg: get("--cy-node-app-bg", "#16A085"),
    nodeDatabaseBg: get("--cy-node-database-bg", "#7C3AED"),
    nodeQueueBg: get("--cy-node-queue-bg", "#D97706"),
    nodeExternalBg: get("--cy-node-external-bg", "#B45309"),
    nodeCustomerBg: get("--cy-node-customer-bg", "#C2410C"),
    nodeDefaultBg: get("--cy-node-default-bg", "#EEF0FF"),
    nodeText: get("--cy-node-text", "#1b1b1b"),
    nodeBrightText: get("--cy-node-bright-text", "#1b1b1b"),
    nodePrimaryBorder: get("--cy-node-primary-border", "#263241"),
    nodeSelectedBg: get("--cy-node-selected-bg", "#1f3a63"),
    nodeSelectedBorder: get("--cy-node-selected-border", "#d9f7ff"),
    nodeAffectedBg: get("--cy-node-affected-bg", "#d43a3a"),
    nodeAffectedBorder: get("--cy-node-affected-border", "#ffd2dc"),
    nodeHighlightText: get("--cy-node-highlight-text", "#ffffff"),
    edgeColor: get("--cy-edge-color", "#95a3b5"),
    graphBorder: get("--cy-graph-border", "rgba(121, 203, 255, 0.32)"),
    edgeText: get("--cy-edge-text", "#a9c4dc"),
    nodeFontSize: getNum("--cy-node-font-size", 10),
    edgeFontSize: getNum("--cy-edge-font-size", 8),
    labelMaxWidth: getNum("--cy-label-max-width", 64)
  };
}
