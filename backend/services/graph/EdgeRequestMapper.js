/**
 * Normalizes and validates relationship rows submitted by the Add System form.
 *
 * The frontend can keep optional, repeatable rows in its UI; this mapper strips
 * empty rows and gives the controller a consistent backend shape to validate.
 */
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

  /**
   * Drop rows where the user has not entered any edge data yet.
   *
   * @param {any[] | undefined} rawEdges
   * @returns {{ targetSystemId: string, protocol: string, propagate: any }[]}
   */
  static sanitizeMany(rawEdges) {
    return (Array.isArray(rawEdges) ? rawEdges : [])
      .map(edge => EdgeRequestMapper.fromRequest(edge))
      .filter(edge => edge.targetSystemId || edge.protocol || edge.propagate !== undefined);
  }

  /**
   * Report whether any non-empty row is missing fields required by Neo4j.
   *
   * @param {{ targetSystemId: string, protocol: string, propagate: any }[]} edges
   * @returns {boolean}
   */
  static hasInvalidRows(edges) {
    return edges.some(
      edge => !edge.targetSystemId || !edge.protocol || typeof edge.propagate !== "boolean"
    );
  }
}
