/**
 * Builds the small one-hop graph shape used by downstream graph previews.
 *
 * Neo4j returns paths with segments; the frontend expects de-duplicated node
 * and edge arrays. This class performs that projection and hides the path API.
 */
export class DownstreamGraphProjection {
  /**
   * @param {string} rootSystemId The system the user selected.
   */
  constructor(rootSystemId) {
    this.rootSystemId = rootSystemId;
    // Maps naturally de-duplicate repeated nodes and edges across paths.
    this.nodes = new Map();
    this.edges = new Map();
  }

  /**
   * Add every segment from one Neo4j path into the projected graph.
   *
   * @param {import("neo4j-driver").Path | null | undefined} path
   */
  addPath(path) {
    if (!path) {
      return;
    }

    for (const segment of path.segments) {
      const from = segment.start.properties.systemId;
      const to = segment.end.properties.systemId;
      // Some historical data used the misspelled `protocal` property. Keep
      // reading it as a fallback while normalizing the response to `protocol`.
      const protocol =
        segment.relationship?.properties?.protocol ||
        segment.relationship?.properties?.protocal ||
        "AFFECTS";

      this.nodes.set(from, { id: from });
      this.nodes.set(to, { id: to });
      this.edges.set(`${from}->${to}`, { from, to, protocol });
    }
  }

  /**
   * Return the frontend graph payload. The root is included even if Neo4j found
   * no outgoing paths, so the selected system can still be displayed.
   */
  build() {
    this.nodes.set(this.rootSystemId, { id: this.rootSystemId });

    return {
      nodes: [...this.nodes.values()],
      edges: [...this.edges.values()]
    };
  }
}
