import neo4j from "neo4j-driver";

export const DEFAULT_CANDIDATE_LIMIT = 40;
const MAX_CANDIDATE_TOKENS = 8;

/**
 * Builds the normalized parameters used by the Neo4j candidate search query.
 *
 * The graph chatbot accepts user-entered system names, which may use different
 * spacing, casing, or punctuation from stored system IDs. This class keeps all
 * of that normalization in one place before GraphService calls Neo4j.
 */
export class SystemCandidateSearch {
  /**
   * @param {string} rawSystemId Free-form system reference from the user.
   * @param {number} limit Maximum number of Neo4j candidates to return.
   */
  constructor(rawSystemId, limit = DEFAULT_CANDIDATE_LIMIT) {
    this.queryLower = String(rawSystemId || "").toLowerCase().trim();
    this.limit = Number.isFinite(limit) && limit > 0 ? Math.floor(limit) : DEFAULT_CANDIDATE_LIMIT;
  }

  /**
   * Empty searches should not hit Neo4j because the candidate query is designed
   * for matching a real user reference, not listing every node.
   */
  get isEmpty() {
    return this.queryLower.length === 0;
  }

  /**
   * Convert the normalized search into the exact parameter names expected by
   * GET_SYSTEM_CANDIDATES_QUERY.
   *
   * @returns {{ queryLower: string, queryCompact: string, queryTokens: string[], limit: neo4j.Integer }}
   */
  toParams() {
    return {
      queryLower: this.queryLower,
      // Compact form catches references that differ only by punctuation, e.g.
      // "AUTH SVC", "AUTH-SVC", and "auth_svc".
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
