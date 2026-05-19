export class GraphInspectionFactory {
  /**
   * Stores graph lookup maps used to build node and edge inspection payloads.
   */
  constructor({ nodeLookup, edgeLookup }) {
    this.nodeLookup = nodeLookup;
    this.edgeLookup = edgeLookup;
  }

  /**
   * Builds inspection data for one graph node.
   */
  node(id) {
    const node = this.nodeLookup.get(id);

    return {
      type: "node",
      title: id,
      properties: {
        systemId: id,
        ...(node?.properties || {})
      }
    };
  }

  /**
   * Builds inspection data for one graph edge.
   */
  edge(source, target) {
    const edge = this.edgeLookup.get(`${source}->${target}`);

    return {
      type: "edge",
      title: `${source} -> ${target}`,
      properties: {
        source,
        target,
        protocol: edge?.protocol || "AFFECTS",
        protocal: edge?.protocal || "",
        propagate: typeof edge?.propagate === "boolean" ? edge.propagate : true,
        ...(edge?.properties || {})
      }
    };
  }
}
