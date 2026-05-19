/**
 * Build the Cytoscape stylesheet from the current theme tokens.
 *
 * Keeping this in one function makes it easier to swap node colors, label rules,
 * or edge styling without mixing presentation rules into the main app component.
 *
 * @param {{
 *   nodeInternalBg: string,
 *   nodeExternalBg: string,
 *   nodeDefaultBg: string,
 *   nodeText: string,
 *   nodeBrightText: string,
 *   nodeSelectedBg: string,
 *   nodeAffectedBg: string,
 *   nodeHighlightText: string,
 *   edgeColor: string,
 *   graphBorder: string,
 *   edgeText: string,
 *   nodeFontSize: number,
 *   edgeFontSize: number,
 *   nodeSize: number,
 *   labelMaxWidth: number
 * }} cyTheme
 * @returns {object[]}
 */
export function buildStylesheet(cyTheme) {
  return [
    {
      selector: "node",
      style: {
        "background-color": cyTheme.nodeDefaultBg,
        label: "data(label)",
        "text-valign": "center",
        "text-halign": "center",
        "text-wrap": "wrap",
        "text-max-width": `${cyTheme.labelMaxWidth}px`,
        color: cyTheme.nodeText,
        "font-size": `${cyTheme.nodeFontSize}px`,
        "min-zoomed-font-size": 7,
        width: cyTheme.nodeSize,
        height: cyTheme.nodeSize,
        "border-width": 1.5,
        "border-color": cyTheme.graphBorder
      }
    },
    {
      selector: "node[nodeTier = 'internal']",
      style: {
        "background-color": cyTheme.nodeInternalBg,
        color: cyTheme.nodeBrightText,
        "border-color": cyTheme.graphBorder
      }
    },
    {
      selector: "node[nodeTier = 'external']",
      style: {
        "background-color": cyTheme.nodeExternalBg,
        color: cyTheme.nodeBrightText,
        "border-color": cyTheme.graphBorder
      }
    },
    {
      selector: "node[status = 'selected']",
      style: {
        label: "data(label)",
        "min-zoomed-font-size": 0,
        "background-color": cyTheme.nodeSelectedBg,
        color: cyTheme.nodeHighlightText,
        "font-weight": "700",
        "border-width": 3,
        "border-color": "#d9f7ff"
      }
    },
    {
      selector: "node[status = 'affected']",
      style: {
        "background-color": cyTheme.nodeAffectedBg,
        color: cyTheme.nodeHighlightText,
        "font-weight": "700",
        "border-width": 2.5,
        "border-color": "#ffd2dc"
      }
    },
    {
      selector: "edge",
      style: {
        label: "data(label)",
        "min-zoomed-font-size": 8,
        "curve-style": "bezier",
        "target-arrow-shape": "triangle",
        "target-arrow-color": cyTheme.edgeColor,
        "line-color": cyTheme.edgeColor,
        "font-size": `${cyTheme.edgeFontSize}px`,
        color: cyTheme.edgeText,
        "text-rotation": "autorotate",
        "text-margin-y": -8,
        width: 2.2,
        opacity: 0.9,
        "target-arrow-opacity": 0.98,
        "arrow-scale": 1.25
      }
    },
    {
      selector: "edge:selected",
      style: {
        width: 3,
        opacity: 1,
        "target-arrow-opacity": 1,
        "line-color": "#111111",
        "target-arrow-color": "#111111"
      }
    }
  ];
}
