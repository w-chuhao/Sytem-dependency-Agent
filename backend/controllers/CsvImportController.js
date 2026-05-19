import { CsvImportRequest } from "../http/requests/CsvImportRequest.js";
import { csvImportService } from "../services/csvImportService.js";
import { BaseController } from "./BaseController.js";

export class CsvImportController extends BaseController {
  /**
   * Stores the CSV import service so tests or callers can inject a replacement.
   */
  constructor({ service = csvImportService } = {}) {
    super();
    this.service = service;
  }

  /**
   * Validates an incoming CSV import request, delegates parsing/import work to
   * the service, and returns preview or apply results as JSON.
   */
  async importCsv(req, res) {
    const request = new CsvImportRequest(req);

    if (!request.isValid) {
      this.sendBadRequest(res, "csvText is required.");
      return;
    }

    await this.sendJson(res, async () => ({
      ...(await this.service.importDependencies(request.toServiceInput())),
      mode: request.apply ? "apply" : "preview"
    }));
  }
}

export const csvImportController = new CsvImportController();
