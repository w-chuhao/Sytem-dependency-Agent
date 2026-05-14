import neo4j from "neo4j-driver";

export const DEFAULT_CANDIDATE_LIMIT = 40;
const MAX_CANDIDATE_TOKENS = 8;

export class SystemCandidateSearch {
  constructor(rawSystemId, limit = DEFAULT_CANDIDATE_LIMIT) {
    this.queryLower = String(rawSystemId || "").toLowerCase().trim();
    this.limit = Number.isFinite(limit) && limit > 0 ? Math.floor(limit) : DEFAULT_CANDIDATE_LIMIT;
  }

  get isEmpty() {
    return this.queryLower.length === 0;
  }

  toParams() {
    return {
      queryLower: this.queryLower,
      queryCompact: this.queryLower.replace(/[^a-z0-9]+/g, ""),
      queryTokens: this.queryLower
        .split(/[^a-z0-9]+/)
        .map(token => token.trim())
        .filter(Boolean)
        .slice(0, MAX_CANDIDATE_TOKENS),
      // Neo4j expects LIMIT parameters to be integers, not JS floating-point
      // numbers, so pass an explicit driver integer to avoid "40.0" errors.
      limit: neo4j.int(this.limit)
    };
  }
}
