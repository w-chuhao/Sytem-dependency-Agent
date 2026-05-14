import { badRequest, sendError } from "../routes/helpers/http.js";

export class BaseController {
  sendBadRequest(res, message) {
    badRequest(res, message);
  }

  async sendJson(res, work) {
    try {
      res.json(await work());
    } catch (error) {
      sendError(res, error);
    }
  }

  async sendCreated(res, work) {
    try {
      res.status(201).json(await work());
    } catch (error) {
      sendError(res, error);
    }
  }
}
