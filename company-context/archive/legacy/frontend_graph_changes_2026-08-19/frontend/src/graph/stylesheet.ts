/**
 * Build the Cytoscape stylesheet from the current theme tokens.
 *
 * Keeping this in one function makes it easier to swap node colors, label rules,
 * or edge styling without mixing presentation rules into the main app component.
 *
 * @param {{
 *   nodeInternalBg: string,
 *   nodeExternalBg: string,
 *   nodeText: string,
 *   nodeBrightText: string,
 *   nodeSelectedBg: string,
 *   nodeAffectedBg: string,
 *   nodeHighlightText: string,
 *   edgeColor: string,
 *   graphBorder: string,
 *   edgeText: string,
 *   nodePrimaryBorder: string,
 *   nodeSelectedBorder: string,
 *   nodeAffectedBorder: string,
 *   edgeFontSize: number
 * }} cyTheme
 * @returns {object[]}
 */
export function buildStylesheet(cyTheme) {
  return [
    {
      selector: "node",
      style: {
        "background-color": cyTheme.nodeInternalBg,
        label: "data(label)",
        "text-valign": "center",
        "text-halign": "center",
        "text-wrap": "wrap",
        "text-max-width": "data(labelWidth)",
        color: cyTheme.nodeBrightText,
        "font-size": "data(labelSize)",
        "min-zoomed-font-size": 7,
        width: "data(nodeSize)",
        height: "data(nodeSize)",
        "border-width": 0,
        "overlay-padding": 6,
        "transition-property": "background-color, border-color, width, height, opacity",
        "transition-duration": "150ms"
      }
    },
    {
      selector: "node[nodeRole = 'standard']",
      style: {
        "text-valign": "center",
        "text-margin-y": 0,
        "text-background-opacity": 0,
        "text-background-padding": 0,
        "line-height": 1.08
      }
    },
    {
      selector: "node[nodeRole = 'large']",
      style: {
        "line-height": 1.08
      }
    },
    {
      selector: "node[nodeRole = 'primary']",
      style: {
        "font-weight": "800",
        "line-height": 1.08
      }
    },
    {
      selector: "node[nodeTier = 'internal']",
      style: {
        "background-color": cyTheme.nodeInternalBg,
        color: cyTheme.nodeBrightText
      }
    },
    {
      selector: "node[nodeTier = 'external']",
      style: {
        "background-color": cyTheme.nodeExternalBg,
        color: cyTheme.nodeBrightText
      }
    },
    {
      selector: "node[status = 'selected']",
      style: {
        label: "data(label)",
        "min-zoomed-font-size": 0,
        "background-color": cyTheme.nodeSelectedBg,
        color: "#ffffff",
        "font-weight": "700"
      }
    },
    {
      selector: "node[status = 'affected']",
      style: {
        label: "data(label)",
        "background-color": cyTheme.nodeAffectedBg,
        color: cyTheme.nodeHighlightText,
        "font-weight": "700"
      }
    },
    {
      selector: "edge",
      style: {
        label: "data(label)",
        "min-zoomed-font-size": 10,
        "curve-style": "unbundled-bezier",
        "source-endpoint": "outside-to-node",
        "target-endpoint": "outside-to-node",
        "edge-distances": "intersection",
        "target-arrow-shape": "triangle",
        "target-arrow-color": cyTheme.edgeColor,
        "line-color": cyTheme.edgeColor,
        "font-size": `${cyTheme.edgeFontSize}px`,
        color: cyTheme.edgeText,
        "text-rotation": "autorotate",
        "text-margin-y": -8,
        "text-background-color": "#ffffff",
        "text-background-opacity": 0.82,
        "text-background-padding": 2,
        width: 1.35,
        opacity: 0.62,
        "target-arrow-opacity": 0.98,
        "arrow-scale": 0.9
      }
    },
    {
      selector: "edge:selected",
      style: {
        label: "data(label)",
        width: 2.8,
        opacity: 1,
        "target-arrow-opacity": 1,
        "line-color": "#111111",
        "target-arrow-color": "#111111"
      }
    }
  ];
}
