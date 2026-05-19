import { EdgeRequestMapper } from "../../services/graph/EdgeRequestMapper.js";

export class CreateSystemRequest {
  /**
   * Normalizes the raw create-system body into fields used by the controller.
   */
  constructor(body) {
    this.systemId = String(body?.systemId || "").trim();
    this.systemType = String(body?.systemType || "").trim();
    this.edges = EdgeRequestMapper.sanitizeMany(body?.edges);
  }

  /**
   * Reports whether the request is missing the required system identity fields.
   */
  get missingRequiredFields() {
    return !this.systemId || !this.systemType;
  }

  /**
   * Reports whether any submitted relationship row lacks required edge fields.
   */
  get hasInvalidEdges() {
    return EdgeRequestMapper.hasInvalidRows(this.edges);
  }

  /**
   * Produces the normalized payload expected by GraphService.
   */
  toServiceInput() {
    return {
      systemId: this.systemId,
      systemType: this.systemType,
      edges: this.edges
    };
  }
}
