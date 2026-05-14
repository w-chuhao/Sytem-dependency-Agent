export class DownstreamGraphProjection {
  constructor(rootSystemId) {
    this.rootSystemId = rootSystemId;
    this.nodes = new Map();
    this.edges = new Map();
  }

  addPath(path) {
    if (!path) {
      return;
    }

    for (const segment of path.segments) {
      const from = segment.start.properties.systemId;
      const to = segment.end.properties.systemId;
      const protocol =
        segment.relationship?.properties?.protocol ||
        segment.relationship?.properties?.protocal ||
        "AFFECTS";

      this.nodes.set(from, { id: from });
      this.nodes.set(to, { id: to });
      this.edges.set(`${from}->${to}`, { from, to, protocol });
    }
  }

  build() {
    this.nodes.set(this.rootSystemId, { id: this.rootSystemId });

    return {
      nodes: [...this.nodes.values()],
      edges: [...this.edges.values()]
    };
  }
}
