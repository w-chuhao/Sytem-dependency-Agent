import { GraphChatRequest } from "../http/requests/GraphChatRequest.js";
import { GraphExplanationRequest } from "../http/requests/GraphExplanationRequest.js";
import { explainGraphContext } from "../services/aiService.js";
import { answerGraphQuery } from "../services/textToCypherService.js";
import { BaseController } from "./BaseController.js";

export class GraphChatController extends BaseController {
  constructor({
    explainGraph = explainGraphContext,
    answerGraph = answerGraphQuery
  } = {}) {
    super();
    this.explainGraph = explainGraph;
    this.answerGraph = answerGraph;
  }

  async explain(req, res) {
    const request = new GraphExplanationRequest(req.body);

    if (!request.isValid) {
      this.sendBadRequest(res, "queryMode is required.");
      return;
    }

    await this.sendJson(res, async () => ({
      text: await this.explainGraph(request.toContext())
    }));
  }

  async queryGraph(req, res) {
    const request = new GraphChatRequest(req.body);

    if (!request.isValid) {
      this.sendBadRequest(res, "question is required.");
      return;
    }

    await this.sendJson(res, () => this.answerGraph(request.question, request.history));
  }
}

export const graphChatController = new GraphChatController();
