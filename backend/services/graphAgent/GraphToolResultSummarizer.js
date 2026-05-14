export class GraphToolResultSummarizer {
  summarize(result) {
    if (result === null || result === undefined) {
      return null;
    }

    if (Array.isArray(result)) {
      return {
        kind: "array",
        count: result.length,
        sample: result.slice(0, 5)
      };
    }

    if (result?.status && Array.isArray(result?.candidates)) {
      return {
        status: result.status,
        resolvedSystemId: result.resolvedSystemId || null,
        candidates: result.candidates.slice(0, 5)
      };
    }

    if (typeof result === "object") {
      if (Array.isArray(result?.nodes) && Array.isArray(result?.edges)) {
        return {
          kind: "graph",
          nodeCount: result.nodes.length,
          edgeCount: result.edges.length,
          nodeSample: result.nodes.slice(0, 5),
          edgeSample: result.edges.slice(0, 5)
        };
      }

      if (Array.isArray(result?.rows)) {
        return {
          columns: result.columns || [],
          rowCount: result.rowCount || result.rows.length,
          sampleRows: result.rows.slice(0, 5)
        };
      }

      return result;
    }

    return result;
  }
}
