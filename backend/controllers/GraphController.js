import { CreateSystemRequest } from "../http/requests/CreateSystemRequest.js";
import { graphService } from "../services/graphService.js";
import { BaseController } from "./BaseController.js";

export class GraphController extends BaseController {
  /**
   * Stores the graph service dependency used by every graph route handler.
   */
  constructor({ service = graphService } = {}) {
    super();
    this.service = service;
  }

  /**
   * Validates a system creation request and creates the system with optional edges.
   */
  async createSystem(req, res) {
    const request = new CreateSystemRequest(req.body);

    if (request.missingRequiredFields) {
      this.sendBadRequest(res, "systemId and systemType are required.");
      return;
    }

    if (request.hasInvalidEdges) {
      this.sendBadRequest(res, "Each edge requires targetSystemId, protocol, and propagate.");
      return;
    }

    await this.sendCreated(res, () =>
      this.service.createSystemWithDependencies(request.toServiceInput())
    );
  }

  /**
   * Returns all known system IDs.
   */
  async listSystems(_req, res) {
    await this.sendJson(res, async () => ({ systems: await this.service.listSystems() }));
  }

  /**
   * Returns edges that match the protocol route parameter.
   */
  async listEdgesByProtocol(req, res) {
    await this.sendJson(res, async () => ({
      edges: await this.service.listEdgesByProtocol(req.params.protocol)
    }));
  }

  /**
   * Returns system IDs filtered by their stored system type.
   */
  async listSystemsByType(req, res) {
    await this.sendJson(res, async () => ({
      systems: await this.service.listSystemsByType(req.params.systemType)
    }));
  }

  /**
   * Returns the downstream graph projection for one selected system.
   */
  async getDownstream(req, res) {
    await this.sendJson(res, () => this.service.getDownstreamGraph(req.params.systemId));
  }

  /**
   * Returns systems affected downstream by the selected system.
   */
  async listAffected(req, res) {
    await this.sendJson(res, async () => ({
      affected: await this.service.listImpactedSystems(req.params.systemId)
    }));
  }

  /**
   * Returns likely upstream root-cause systems for the selected system.
   */
  async listRootCauses(req, res) {
    await this.sendJson(res, async () => ({
      rootCauses: await this.service.listRootCauseCandidates(req.params.systemId)
    }));
  }

  /**
   * Returns the full graph used by the frontend visualization.
   */
  async getFullGraph(_req, res) {
    await this.sendJson(res, () => this.service.getFullGraph());
  }
}

export const graphController = new GraphController();
