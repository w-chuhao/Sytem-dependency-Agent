export class GraphToolResultSummarizer {
  /**
   * Summarizes an array result by count plus a small sample.
   */
  summarizeArray(result) {
    return {
      kind: "array",
      count: result.length,
      sample: result.slice(0, 5)
    };
  }

  /**
   * Summarizes system-reference resolution results for tool traces.
   */
  summarizeCandidateResult(result) {
    const resolvedSystemId = result.resolvedSystemId || null;

    return {
      status: result.status,
      resolvedSystemId,
      candidates: result.candidates.slice(0, 5)
    };
  }

  /**
   * Summarizes graph payloads by node/edge counts and samples.
   */
  summarizeGraph(result) {
    return {
      kind: "graph",
      nodeCount: result.nodes.length,
      edgeCount: result.edges.length,
      nodeSample: result.nodes.slice(0, 5),
      edgeSample: result.edges.slice(0, 5)
    };
  }

  /**
   * Summarizes tabular generated-Cypher results.
   */
  summarizeRows(result) {
    const columns = result.columns || [];
    const rowCount = result.rowCount || result.rows.length;

    return {
      columns,
      rowCount,
      sampleRows: result.rows.slice(0, 5)
    };
  }

  /**
   * Chooses the right summary strategy for any graph tool result.
   */
  summarize(result) {
    if (result === null || result === undefined) {
      return null;
    }

    if (Array.isArray(result)) {
      return this.summarizeArray(result);
    }

    if (result?.status && Array.isArray(result?.candidates)) {
      return this.summarizeCandidateResult(result);
    }

    if (typeof result === "object") {
      if (Array.isArray(result?.nodes) && Array.isArray(result?.edges)) {
        return this.summarizeGraph(result);
      }

      if (Array.isArray(result?.rows)) {
        return this.summarizeRows(result);
      }

      return result;
    }

    return result;
  }
}
