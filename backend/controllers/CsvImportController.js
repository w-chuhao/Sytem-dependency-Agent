import { CsvImportRequest } from "../http/requests/CsvImportRequest.js";
import { csvImportService } from "../services/csvImportService.js";
import { BaseController } from "./BaseController.js";

export class CsvImportController extends BaseController {
  constructor({ service = csvImportService } = {}) {
    super();
    this.service = service;
  }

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
