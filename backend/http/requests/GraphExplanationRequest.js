export class GraphExplanationRequest {
  /**
   * Normalizes the graph explanation context sent by the frontend.
   */
  constructor(body) {
    this.queryMode = String(body?.queryMode || "").trim();
    this.selected = String(body?.selected || "").trim();
    this.inspected = body?.inspected || null;
    this.affected = Array.isArray(body?.affected) ? body.affected : [];
    this.rootCauses = Array.isArray(body?.rootCauses) ? body.rootCauses : [];
    this.protocolQuery = String(body?.protocolQuery || "").trim();
    this.protocolEdges = Array.isArray(body?.protocolEdges) ? body.protocolEdges : [];
    this.systemTypeQuery = String(body?.systemTypeQuery || "").trim();
    this.typedSystems = Array.isArray(body?.typedSystems) ? body.typedSystems : [];
  }

  /**
   * Checks that the explanation request identifies the active query mode.
   */
  get isValid() {
    return Boolean(this.queryMode);
  }

  /**
   * Produces the AI explanation context object consumed by aiService.
   */
  toContext() {
    return {
      queryMode: this.queryMode,
      selected: this.selected,
      inspected: this.inspected,
      affected: this.affected,
      rootCauses: this.rootCauses,
      protocolQuery: this.protocolQuery,
      protocolEdges: this.protocolEdges,
      systemTypeQuery: this.systemTypeQuery,
      typedSystems: this.typedSystems
    };
  }
}
