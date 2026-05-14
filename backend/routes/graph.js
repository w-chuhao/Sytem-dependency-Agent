import express from "express";
import { graphController } from "../controllers/GraphController.js";

const router = express.Router();

router.post("/systems", (req, res) => graphController.createSystem(req, res));
router.get("/systems", (req, res) => graphController.listSystems(req, res));
router.get("/edges/protocol/:protocol", (req, res) => graphController.listEdgesByProtocol(req, res));
router.get("/systems/type/:systemType", (req, res) => graphController.listSystemsByType(req, res));
router.get("/downstream/:systemId", (req, res) => graphController.getDownstream(req, res));
router.get("/affected/:systemId", (req, res) => graphController.listAffected(req, res));
router.get("/root-causes/:systemId", (req, res) => graphController.listRootCauses(req, res));
router.get("/full", (req, res) => graphController.getFullGraph(req, res));

export default router;
