import express from "express";
import { badRequest, sendError } from "./helpers/http.js";
import {
  createSystemWithEdges,
  getDownstreamGraph,
  getFullGraph,
  hasInvalidEdges,
  listAffectedSystems,
  listEdgesByProtocol,
  listRootCauses,
  listSystems,
  listSystemsByType,
  sanitizeEdgeInputs
} from "../services/graphService.js";

const router = express.Router();

// Graph route handlers stay thin so validation and Neo4j logic live in services.
router.post("/systems", async (req, res) => {
  const systemId = String(req.body?.systemId || "").trim();
  const systemType = String(req.body?.systemType || "").trim();
  const edges = sanitizeEdgeInputs(req.body?.edges);

  if (!systemId || !systemType) {
    badRequest(res, "systemId and systemType are required.");
    return;
  }

  if (hasInvalidEdges(edges)) {
    badRequest(res, "Each edge requires targetSystemId, protocol, and propagate.");
    return;
  }

  try {
    const result = await createSystemWithEdges({ systemId, systemType, edges });
    res.status(201).json(result);
  } catch (error) {
    sendError(res, error);
  }
});

// Return the search list used by the frontend dropdown.
router.get("/systems", async (_req, res) => {
  try {
    const systems = await listSystems();
    res.json({ systems });
  } catch (error) {
    sendError(res, error);
  }
});

// Return only edges that match one protocol.
router.get("/edges/protocol/:protocol", async (req, res) => {
  try {
    const edges = await listEdgesByProtocol(req.params.protocol);
    res.json({ edges });
  } catch (error) {
    sendError(res, error);
  }
});

// Return only nodes that match one system type.
router.get("/systems/type/:systemType", async (req, res) => {
  try {
    const systems = await listSystemsByType(req.params.systemType);
    res.json({ systems });
  } catch (error) {
    sendError(res, error);
  }
});

// Return a direct downstream subgraph for one selected node.
router.get("/downstream/:systemId", async (req, res) => {
  try {
    const graph = await getDownstreamGraph(req.params.systemId);
    res.json(graph);
  } catch (error) {
    sendError(res, error);
  }
});

// Return all affected nodes under the propagate rules.
router.get("/affected/:systemId", async (req, res) => {
  try {
    const affected = await listAffectedSystems(req.params.systemId);
    res.json({ affected });
  } catch (error) {
    sendError(res, error);
  }
});

// Return possible upstream causes for the selected failure.
router.get("/root-causes/:systemId", async (req, res) => {
  try {
    const rootCauses = await listRootCauses(req.params.systemId);
    res.json({ rootCauses });
  } catch (error) {
    sendError(res, error);
  }
});

// Return the full graph used by the main visualization.
router.get("/full", async (_req, res) => {
  try {
    const graph = await getFullGraph();
    res.json(graph);
  } catch (error) {
    sendError(res, error);
  }
});

export default router;
