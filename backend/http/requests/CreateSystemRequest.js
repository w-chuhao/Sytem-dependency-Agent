import { EdgeRequestMapper } from "../../services/graph/EdgeRequestMapper.js";

export class CreateSystemRequest {
  constructor(body) {
    this.systemId = String(body?.systemId || "").trim();
    this.systemType = String(body?.systemType || "").trim();
    this.edges = EdgeRequestMapper.sanitizeMany(body?.edges);
  }

  get missingRequiredFields() {
    return !this.systemId || !this.systemType;
  }

  get hasInvalidEdges() {
    return EdgeRequestMapper.hasInvalidRows(this.edges);
  }

  toServiceInput() {
    return {
      systemId: this.systemId,
      systemType: this.systemType,
      edges: this.edges
    };
  }
}
