/**
 * Defines graph visualization helpers for inspection.
 */
import type { GraphEdge, GraphInspection, GraphNode } from "./types.js";

/**
 * Builds node and edge inspection payloads from graph lookup maps.
 */
export class GraphInspectionFactory {
  nodeLookup: Map<string, GraphNode>;
  edgeLookup: Map<string, GraphEdge>;

  /**
   * Stores graph lookup maps used to build node and edge inspection payloads.
   */
  constructor({ nodeLookup, edgeLookup }: {
    nodeLookup: Map<string, GraphNode>;
    edgeLookup: Map<string, GraphEdge>;
  }) {
    this.nodeLookup = nodeLookup;
    this.edgeLookup = edgeLookup;
  }

  /**
   * Builds inspection data for one graph node.
   */
  node(id: string): GraphInspection {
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
  edge(source: string, target: string): GraphInspection {
    const edge = this.edgeLookup.get(`${source}->${target}`);

    return {
      type: "edge",
      title: `${source} -> ${target}`,
      properties: {
        source,
        target,
        protocol: edge?.protocol || "AFFECTS",
        protocal: edge?.protocal || "",
        interactionType: edge?.interactionType || "",
        impact: edge?.impact || "",
        propagate: typeof edge?.propagate === "boolean" ? edge.propagate : true,
        reason: edge?.reason || "",
        ...(edge?.properties || {})
      }
    };
  }
}
