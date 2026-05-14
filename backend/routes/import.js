import express from "express";
import { csvImportController } from "../controllers/CsvImportController.js";

const router = express.Router();

// Accept either JSON { csvText } payloads or raw text/csv bodies so the
// frontend can upload a file by reading its contents and posting the text.
router.post(
  "/csv",
  express.text({ type: ["text/csv", "text/plain"] }),
  (req, res) => csvImportController.importCsv(req, res)
);

export default router;
