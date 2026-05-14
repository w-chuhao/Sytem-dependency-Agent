import express from "express";
import { graphChatController } from "../controllers/GraphChatController.js";

const router = express.Router();

router.post("/explain", (req, res) => graphChatController.explain(req, res));
router.post("/query-graph", (req, res) => graphChatController.queryGraph(req, res));

export default router;
