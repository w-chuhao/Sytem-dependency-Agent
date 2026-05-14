export class EdgeRequestMapper {
  /**
   * Normalize one relationship row from the request body into the backend schema.
   *
   * @param {any} edge
   * @returns {{ targetSystemId: string, protocol: string, propagate: any }}
   */
  static fromRequest(edge) {
    return {
      targetSystemId: String(edge?.targetSystemId || "").trim(),
      protocol: String(edge?.protocol || "").trim(),
      propagate: edge?.propagate
    };
  }

  static sanitizeMany(rawEdges) {
    return (Array.isArray(rawEdges) ? rawEdges : [])
      .map(edge => EdgeRequestMapper.fromRequest(edge))
      .filter(edge => edge.targetSystemId || edge.protocol || edge.propagate !== undefined);
  }

  static hasInvalidRows(edges) {
    return edges.some(
      edge => !edge.targetSystemId || !edge.protocol || typeof edge.propagate !== "boolean"
    );
  }
}
