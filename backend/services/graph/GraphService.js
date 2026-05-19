import {
  GET_AFFECTED_QUERY,
  GET_DOWNSTREAM_QUERY,
  GET_EDGES_BY_PROTOCOL_QUERY,
  GET_FULL_EDGES_QUERY,
  GET_FULL_NODES_QUERY,
  GET_PROTOCOLS_QUERY,
  GET_ROOT_CAUSES_QUERY,
  GET_SYSTEM_CANDIDATES_QUERY,
  GET_SYSTEM_TYPES_QUERY,
  GET_SYSTEMS_BY_TYPE_QUERY,
  GET_SYSTEMS_QUERY,
  GET_SYSTEM_BY_ID_QUERY,
  MERGE_EDGE_QUERY,
  MERGE_SYSTEM_QUERY,
  UPSERT_DEPENDENCY_ROW_QUERY
} from "../../queries/graphQueries.js";
import { Neo4jReadService } from "../base/Neo4jReadService.js";
import { DownstreamGraphProjection } from "./DownstreamGraphProjection.js";
import { Neo4jGraphRecordMapper } from "./Neo4jGraphRecordMapper.js";
import { DEFAULT_CANDIDATE_LIMIT, SystemCandidateSearch } from "./SystemCandidateSearch.js";

// Even validated generated reads are capped again when converting records to
// response JSON. This keeps oversized results from flooding the chat response.
const GENERATED_CYPHER_ROW_LIMIT = 50;

export class GraphService extends Neo4jReadService {
  /**
   * Stores graph service options, including the row cap for generated read queries.
   */
  constructor({ generatedCypherRowLimit = GENERATED_CYPHER_ROW_LIMIT, ...baseOptions } = {}) {
    super(baseOptions);
    this.generatedCypherRowLimit = generatedCypherRowLimit;
  }

  /**
   * Creates or updates a system node, then creates each submitted dependency edge.
   */
  async createSystemWithDependencies({ systemId, systemType, edges }) {
    return this.withSession(async session => {
      await session.run(MERGE_SYSTEM_QUERY, { systemId, systemType });

      for (const edge of edges) {
        await session.run(MERGE_EDGE_QUERY, {
          systemId,
          targetSystemId: edge.targetSystemId,
          protocol: edge.protocol,
          propagate: edge.propagate
        });
      }

      const result = await session.run(GET_SYSTEM_BY_ID_QUERY, { systemId });

      return {
        system: Neo4jGraphRecordMapper.system(result.records[0]),
        edgeCount: edges.length
      };
    });
  }

  /**
   * Backwards-compatible alias for creating a system with dependency edges.
   */
  async createSystemWithEdges(input) {
    return this.createSystemWithDependencies(input);
  }

  /**
   * Looks up one system by ID and maps the Neo4j record to plain JSON.
   */
  async getSystemById(systemId) {
    return this.withSession(async session => {
      const result = await session.run(GET_SYSTEM_BY_ID_QUERY, { systemId });
      const record = result.records[0];

      return record ? Neo4jGraphRecordMapper.system(record) : null;
    });
  }

  /**
   * Lists every system ID in the graph.
   */
  async listSystems() {
    return this.runScalarList(GET_SYSTEMS_QUERY, "systemId");
  }

  /**
   * Lists all non-empty system type values present in the graph.
   */
  async listSystemTypes() {
    return this.runScalarList(GET_SYSTEM_TYPES_QUERY, "systemType", {}, { omitEmpty: true });
  }

  /**
   * Lists all non-empty protocol values present on dependency edges.
   */
  async listProtocols() {
    return this.runScalarList(GET_PROTOCOLS_QUERY, "protocol", {}, { omitEmpty: true });
  }

  /**
   * Upserts one dependency row from CSV import or equivalent callers.
   */
  async upsertDependencyRow(input) {
    return this.withSession(async session => {
      const result = await session.run(UPSERT_DEPENDENCY_ROW_QUERY, {
        sourceSystemId: String(input?.sourceSystemId || "").trim(),
        sourceSystemType: String(input?.sourceSystemType || "").trim(),
        targetSystemId: String(input?.targetSystemId || "").trim(),
        targetSystemType: String(input?.targetSystemType || "").trim(),
        protocol: String(input?.protocol || "AFFECTS").trim() || "AFFECTS",
        propagate: typeof input?.propagate === "boolean" ? input.propagate : true
      });

      return Neo4jGraphRecordMapper.dependencyRow(result.records[0]);
    });
  }

  /**
   * Finds candidate system IDs for a fuzzy user-entered system reference.
   */
  async listSystemCandidates(rawSystemId, limit = DEFAULT_CANDIDATE_LIMIT) {
    const search = new SystemCandidateSearch(rawSystemId, limit);

    if (search.isEmpty) {
      return [];
    }

    return this.runScalarList(GET_SYSTEM_CANDIDATES_QUERY, "systemId", search.toParams());
  }

  /**
   * Lists graph edges matching one protocol value.
   */
  async listEdgesByProtocol(protocol) {
    const records = await this.runRecords(GET_EDGES_BY_PROTOCOL_QUERY, { protocol });
    return records.map(record => Neo4jGraphRecordMapper.edgeByProtocol(record));
  }

  /**
   * Lists system IDs with the requested system type.
   */
  async listSystemsByType(systemType) {
    return this.runScalarList(GET_SYSTEMS_BY_TYPE_QUERY, "systemId", { systemType });
  }

  /**
   * Builds a downstream graph projection rooted at the requested system.
   */
  async getDownstreamGraph(systemId) {
    const records = await this.runRecords(GET_DOWNSTREAM_QUERY, { id: systemId });
    const projection = new DownstreamGraphProjection(systemId);

    for (const record of records) {
      projection.addPath(record.get("p"));
    }

    return projection.build();
  }

  /**
   * Lists downstream systems that may be affected by the requested system.
   */
  async listImpactedSystems(systemId) {
    return this.runScalarList(GET_AFFECTED_QUERY, "systemId", { id: systemId });
  }

  /**
   * Backwards-compatible alias for listing affected systems.
   */
  async listAffectedSystems(systemId) {
    return this.listImpactedSystems(systemId);
  }

  /**
   * Lists upstream systems that can reach the requested system and may be root causes.
   */
  async listRootCauseCandidates(systemId) {
    const records = await this.runRecords(GET_ROOT_CAUSES_QUERY, { id: systemId });
    return records.map(record => Neo4jGraphRecordMapper.rootCause(record));
  }

  /**
   * Backwards-compatible alias for listing root-cause candidates.
   */
  async listRootCauses(systemId) {
    return this.listRootCauseCandidates(systemId);
  }

  /**
   * Reads every node and edge required by the full frontend graph view.
   */
  async getFullGraph() {
    return this.withSession(async session => {
      // Neo4j sessions do not support parallel implicit transactions, so these
      // reads must run sequentially when they share one session.
      const nodeResult = await session.run(GET_FULL_NODES_QUERY);
      const edgeResult = await session.run(GET_FULL_EDGES_QUERY);

      return {
        nodes: nodeResult.records.map(record => Neo4jGraphRecordMapper.fullNode(record)),
        edges: edgeResult.records.map(record => Neo4jGraphRecordMapper.fullEdge(record))
      };
    });
  }

  /**
   * Executes validated read-only Cypher and maps the result into table-like JSON.
   */
  async runReadOnlyCypher(cypher, params = {}) {
    return this.withSession(async session => {
      const result = await session.executeRead(tx => tx.run(cypher, params));
      return Neo4jGraphRecordMapper.generatedCypherResult(result, this.generatedCypherRowLimit);
    });
  }
}

export const graphService = new GraphService();
