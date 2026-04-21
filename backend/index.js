import express from "express";
import cors from "cors";
import dotenv from "dotenv";
import aiRoutes from "./routes/ai.js";
import graphRoutes from "./routes/graph.js";
import importRoutes from "./routes/import.js";

dotenv.config();

const app = express();

// Accept requests from the Vite frontend and parse JSON payloads for graph writes.
app.use(cors());
app.use(express.json());

// Mount all graph-related endpoints under one API prefix.
app.use("/api/graph", graphRoutes);
app.use("/api/ai", aiRoutes);
app.use("/api/import", importRoutes);

// Health endpoint used for a quick backend availability check.
app.get("/health", (_req, res) => {
  res.json({ ok: true });
});

const PORT = process.env.PORT || 3001;
app.listen(PORT, () => {
  console.log(`Backend listening on port ${PORT}`);
});

