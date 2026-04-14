import express from "express";
import { badRequest, sendError } from "./helpers/http.js";
import { explainGraphContext } from "../services/aiService.js";

const router = express.Router();

// This endpoint accepts a snapshot of the current UI state.
// The frontend already knows which node, filters, and result lists are active,
// so it sends structured data here and the backend turns that into a Gemini prompt.
router.post("/explain", async (req, res) => {
  const context = {
    queryMode: String(req.body?.queryMode || "").trim(),
    selected: String(req.body?.selected || "").trim(),
    inspected: req.body?.inspected || null,
    affected: Array.isArray(req.body?.affected) ? req.body.affected : [],
    rootCauses: Array.isArray(req.body?.rootCauses) ? req.body.rootCauses : [],
    protocolQuery: String(req.body?.protocolQuery || "").trim(),
    protocolEdges: Array.isArray(req.body?.protocolEdges) ? req.body.protocolEdges : [],
    systemTypeQuery: String(req.body?.systemTypeQuery || "").trim(),
    typedSystems: Array.isArray(req.body?.typedSystems) ? req.body.typedSystems : []
  };

  // queryMode is the minimum field needed to explain what kind of result set
  // Gemini is looking at, so reject the request early if it is missing.
  if (!context.queryMode) {
    badRequest(res, "queryMode is required.");
    return;
  }

  try {
    const text = await explainGraphContext(context);
    res.json({ text });
  } catch (error) {
    sendError(res, error);
  }
});

export default router;

