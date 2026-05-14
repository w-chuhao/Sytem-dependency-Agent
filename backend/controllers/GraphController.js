import { CreateSystemRequest } from "../http/requests/CreateSystemRequest.js";
import { graphService } from "../services/graphService.js";
import { BaseController } from "./BaseController.js";

export class GraphController extends BaseController {
  constructor({ service = graphService } = {}) {
    super();
    this.service = service;
  }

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

  async listSystems(_req, res) {
    await this.sendJson(res, async () => ({ systems: await this.service.listSystems() }));
  }

  async listEdgesByProtocol(req, res) {
    await this.sendJson(res, async () => ({
      edges: await this.service.listEdgesByProtocol(req.params.protocol)
    }));
  }

  async listSystemsByType(req, res) {
    await this.sendJson(res, async () => ({
      systems: await this.service.listSystemsByType(req.params.systemType)
    }));
  }

  async getDownstream(req, res) {
    await this.sendJson(res, () => this.service.getDownstreamGraph(req.params.systemId));
  }

  async listAffected(req, res) {
    await this.sendJson(res, async () => ({
      affected: await this.service.listImpactedSystems(req.params.systemId)
    }));
  }

  async listRootCauses(req, res) {
    await this.sendJson(res, async () => ({
      rootCauses: await this.service.listRootCauseCandidates(req.params.systemId)
    }));
  }

  async getFullGraph(_req, res) {
    await this.sendJson(res, () => this.service.getFullGraph());
  }
}

export const graphController = new GraphController();
