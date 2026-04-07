import express from "express";
import { getSession } from "../neo4j.js";

// Router for graph-related endpoints, mounted under /api/graph.
const router = express.Router();

function toPlainValue(value) {
  if (Array.isArray(value)) {
    return value.map(toPlainValue);
  }

  if (value && typeof value === "object") {
    if (typeof value.toNumber === "function") {
      return value.toNumber();
    }

    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [key, toPlainValue(item)])
    );
  }

  return value;
}

// List all available systems for the dropdown.
router.get("/systems", async (_req, res) => {
  const session = getSession();

  try {
    const result = await session.run(
      `
      MATCH (s:System)
      RETURN DISTINCT s.systemId AS systemId
      ORDER BY systemId
      `
    );

    const systems = result.records.map(r => r.get("systemId"));
    res.json({ systems });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await session.close();
  }
});

// List direct relationships that use a specific protocol value.
router.get("/edges/protocol/:protocol", async (req, res) => {
  const { protocol } = req.params;
  const session = getSession();

  try {
    // Return the source, target, and protocol for each matching relationship.
    const result = await session.run(
      `
      MATCH (a:System)-[r:AFFECTS]->(b:System)
      WHERE r.protocol = $protocol
      RETURN
        a.systemId AS fromSystem,
        b.systemId AS toSystem,
        r.protocol AS protocol
      ORDER BY fromSystem, toSystem
      `,
      { protocol }
    );

    const edges = result.records.map(r => ({
      fromSystem: r.get("fromSystem"),
      toSystem: r.get("toSystem"),
      protocol: r.get("protocol")
    }));

    res.json({ edges });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await session.close();
  }
});

// List systems that share a given systemType value.
router.get("/systems/type/:systemType", async (req, res) => {
  const { systemType } = req.params;
  const session = getSession();

  try {
    // Return unique system IDs for nodes whose systemType matches the request.
    const result = await session.run(
      `
      MATCH (a:System)
      WHERE a.systemType = $systemType
      RETURN DISTINCT a.systemId AS systemId
      ORDER BY systemId
      `,
      { systemType }
    );

    const systems = result.records.map(r => r.get("systemId"));
    res.json({ systems });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await session.close();
  }
});

// Fetch downstream dependency graph for a given systemId.
router.get("/downstream/:systemId", async (req, res) => {
  // Read systemId from the URL and open a Neo4j session.
  const { systemId } = req.params;
  const session = getSession();

  try {
    // Query paths up to depth 5 from the starting System node.
    const result = await session.run(
      `
      MATCH p= (failed:System {systemId:$id})-[:AFFECTS]->(affected:System)
      RETURN p
      `,
      { id: systemId }
    );

    // Deduplicate nodes and edges as we walk returned path segments.
    const nodes = new Map();
    const edges = new Map();

    for (const r of result.records) {
      const p = r.get("p");
      if (!p) continue;

      // Each segment is one hop in a path; collect its endpoints.
      for (const seg of p.segments) {
        const a = seg.start.properties.systemId;
        const b = seg.end.properties.systemId;

        const protocol =
          seg.relationship?.properties?.protocol ||
          seg.relationship?.properties?.protocal ||
          "AFFECTS";

        // Record unique nodes and edges for the response.
        nodes.set(a, { id: a });
        nodes.set(b, { id: b });
        edges.set(`${a}->${b}`, { from: a, to: b, protocol });
      }
    }

    // Ensure the root node is always included.
    nodes.set(systemId, { id: systemId });

    // Respond with arrays of unique nodes and edges.
    res.json({
      nodes: [...nodes.values()],
      edges: [...edges.values()]
    });
  } catch (e) {
    // Surface unexpected errors to the client.
    res.status(500).json({ error: e.message });
  } finally {
    // Always close the session to avoid leaks.
    await session.close();
  }
});

// Fetch systems affected by a failed systemId.
router.get("/affected/:systemId", async (req, res) => {
  const { systemId } = req.params;
  const session = getSession();

  try {
    const result = await session.run(
      `
      MATCH (failed:System {systemId:$id})-[r:AFFECTS*1..]->(affected:System)
      WHERE size(r) = 1
        OR all(rel IN r WHERE coalesce(rel.propagate, true) = true)
      RETURN DISTINCT affected.systemId AS systemId
      ORDER BY systemId;
      `,
      { id: systemId }
    );

    const affected = result.records.map(r => r.get("systemId"));
    res.json({ affected });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await session.close();
  }
});

// Fetch possible upstream root systems for a failed systemId.
router.get("/root-causes/:systemId", async (req, res) => {
  const { systemId } = req.params;
  const session = getSession();

  try {
    const result = await session.run(
      `
      MATCH p = (candidate:System)-[rels:AFFECTS*1..]->(failed:System {systemId: $id})
      WHERE size(rels) = 1
        OR all(rel IN rels WHERE coalesce(rel.propagate, true) = true)
      RETURN
        candidate.systemId AS systemId,
        min(length(p)) AS minHops
      ORDER BY minHops, systemId
      `,
      { id: systemId }
    );

    const rootCauses = result.records.map(r => ({
      systemId: r.get("systemId"),
      minHops: toPlainValue(r.get("minHops"))
    }));

    res.json({ rootCauses });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await session.close();
  }
});

// Fetch the full system graph (all nodes and direct edges).
router.get("/full", async (_req, res) => {
  const session = getSession();

  try {
    const nodeResult = await session.run(
      `
      MATCH (s:System)
      RETURN DISTINCT
        s.systemId AS id,
        properties(s) AS properties
      ORDER BY id
      `
    );

    const edgeResult = await session.run(
      `
      MATCH (a:System)-[r:AFFECTS]->(b:System)
      RETURN DISTINCT
        a.systemId AS from,
        b.systemId AS to,
        coalesce(r.protocol, r.protocal, "AFFECTS") AS protocol,
        r.protocal AS protocal,
        coalesce(r.propagate, true) AS propagate,
        properties(r) AS properties
      ORDER BY from, to
      `
    );

    const nodes = nodeResult.records.map(r => ({
      id: r.get("id"),
      properties: {
        systemId: r.get("id"),
        ...toPlainValue(r.get("properties") || {})
      }
    }));

    const edges = edgeResult.records.map(r => ({
      from: r.get("from"),
      to: r.get("to"),
      protocol: r.get("protocol") || "AFFECTS",
      protocal: r.get("protocal"),
      propagate: r.get("propagate"),
      properties: {
        source: r.get("from"),
        target: r.get("to"),
        protocol: r.get("protocol") || "AFFECTS",
        protocal: r.get("protocal"),
        propagate: toPlainValue(r.get("propagate")),
        ...toPlainValue(r.get("properties") || {})
      }
    }));

    res.json({
      nodes,
      edges
    });
  } catch (e) {
    res.status(500).json({ error: e.message });
  } finally {
    await session.close();
  }
});

export default router;
