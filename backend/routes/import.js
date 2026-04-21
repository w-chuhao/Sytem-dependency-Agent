import express from "express";
import { badRequest, sendError } from "./helpers/http.js";
import { importDependenciesFromCsv } from "../services/csvImportService.js";

const router = express.Router();

// Accept either JSON { csvText } payloads or raw text/csv bodies so the
// frontend can upload a file by reading its contents and posting the text.
router.post(
  "/csv",
  express.text({ type: ["text/csv", "text/plain"] }),
  async (req, res) => {
    const csvText =
      typeof req.body === "string" ? req.body : String(req.body?.csvText || "").trim();
    const filename =
      typeof req.body === "string" ? String(req.query?.filename || "") : String(req.body?.filename || "");
    const apply =
      typeof req.body === "string"
        ? String(req.query?.apply || "").toLowerCase() === "true"
        : Boolean(req.body?.apply);
    const useAi =
      typeof req.body === "string"
        ? String(req.query?.useAi || "true").toLowerCase() !== "false"
        : req.body?.useAi !== false;

    if (!csvText) {
      badRequest(res, "csvText is required.");
      return;
    }

    try {
      const result = await importDependenciesFromCsv({
        csvText,
        filename,
        apply,
        useAi
      });

      res.json({
        ...result,
        mode: apply ? "apply" : "preview"
      });
    } catch (error) {
      sendError(res, error);
    }
  }
);

export default router;
