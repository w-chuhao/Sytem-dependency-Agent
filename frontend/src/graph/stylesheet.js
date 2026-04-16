/**
 * Build the Cytoscape stylesheet from the current theme tokens.
 *
 * Keeping this in one function makes it easier to swap node colors, label rules,
 * or edge styling without mixing presentation rules into the main app component.
 *
 * @param {{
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
        "border-color": "#c4cce0"
      }
    },
    {
      selector: "node[nodeTier = 'all-star']",
      style: {
        "background-color": cyTheme.nodeBg,
        color: cyTheme.nodeBrightText,
        "border-color": "#c4cce0"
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
        "border-color": "#dbe6ff"
      }
    },
    {
      selector: "node[status = 'affected']",
      style: {
        "background-color": cyTheme.nodeAffectedBg,
        color: cyTheme.nodeHighlightText,
        "font-weight": "700",
        "border-width": 2.5,
        "border-color": "#ffd4d4"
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
        color: "#42556f",
        "text-rotation": "autorotate",
        "text-margin-y": -8,
        width: 1.2,
        opacity: 0.6,
        "target-arrow-opacity": 0.6
      }
    },
    {
      selector: "edge:selected",
      style: {
        width: 2,
        opacity: 1,
        "target-arrow-opacity": 1,
        "line-color": "#42556f",
        "target-arrow-color": "#42556f"
      }
    }
  ];
}
