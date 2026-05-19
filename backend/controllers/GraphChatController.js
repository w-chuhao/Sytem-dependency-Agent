import { GraphChatRequest } from "../http/requests/GraphChatRequest.js";
import { GraphExplanationRequest } from "../http/requests/GraphExplanationRequest.js";
import { explainGraphContext } from "../services/aiService.js";
import { answerGraphQuery } from "../services/textToCypherService.js";
import { BaseController } from "./BaseController.js";

export class GraphChatController extends BaseController {
  /**
   * Stores graph explanation and graph question-answering handlers for the chat routes.
   */
  constructor({
    explainGraph = explainGraphContext,
    answerGraph = answerGraphQuery
  } = {}) {
    super();
    this.explainGraph = explainGraph;
    this.answerGraph = answerGraph;
  }

  /**
   * Builds an AI explanation for the current graph context sent by the frontend.
   */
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

  /**
   * Answers a natural-language graph question using the graph chat service.
   */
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
