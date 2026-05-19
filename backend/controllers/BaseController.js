import { badRequest, sendError } from "../routes/helpers/http.js";

export class BaseController {
  /**
   * Sends a shared 400 response for controller-level request validation errors.
   */
  sendBadRequest(res, message) {
    badRequest(res, message);
  }

  /**
   * Runs a controller action and returns its result as JSON, mapping thrown errors
   * to the standard API error response.
   */
  async sendJson(res, work) {
    try {
      res.json(await work());
    } catch (error) {
      sendError(res, error);
    }
  }

  /**
   * Runs a creation action and returns its result with HTTP 201.
   */
  async sendCreated(res, work) {
    try {
      res.status(201).json(await work());
    } catch (error) {
      sendError(res, error);
    }
  }
}
