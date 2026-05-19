import { EdgeRequestMapper } from "./graph/EdgeRequestMapper.js";
import { DEFAULT_CANDIDATE_LIMIT } from "./graph/SystemCandidateSearch.js";
export { GraphService, graphService } from "./graph/GraphService.js";
import { graphService } from "./graph/GraphService.js";

/**
 * Sanitizes raw edge rows from request bodies using the shared edge mapper.
 */
export function sanitizeEdgeInputs(rawEdges) {
  return EdgeRequestMapper.sanitizeMany(rawEdges);
}

/**
 * Checks whether any sanitized edge row is missing required fields.
 */
export function hasInvalidEdges(edges) {
  return EdgeRequestMapper.hasInvalidRows(edges);
}

/**
 * Creates or updates a system with its submitted dependency edges.
 */
export function createSystemWithEdges(input) {
  return graphService.createSystemWithEdges(input);
}

/**
 * Creates or updates a system and its dependencies through the singleton service.
 */
export function createSystemWithDependencies(input) {
  return graphService.createSystemWithDependencies(input);
}

/**
 * Fetches one system node by system ID through the singleton service.
 */
export function getSystemById(systemId) {
  return graphService.getSystemById(systemId);
}

/**
 * Lists every system ID through the singleton graph service.
 */
export function listSystems() {
  return graphService.listSystems();
}

/**
 * Lists all stored system types through the singleton graph service.
 */
export function listSystemTypes() {
  return graphService.listSystemTypes();
}

/**
 * Lists all stored dependency protocols through the singleton graph service.
 */
export function listProtocols() {
  return graphService.listProtocols();
}

/**
 * Upserts one dependency row through the singleton graph service.
 */
export function upsertDependencyRow(input) {
  return graphService.upsertDependencyRow(input);
}

/**
 * Searches for candidate system IDs matching a free-form reference.
 */
export function listSystemCandidates(rawSystemId, limit = DEFAULT_CANDIDATE_LIMIT) {
  return graphService.listSystemCandidates(rawSystemId, limit);
}

/**
 * Lists dependency edges matching one protocol.
 */
export function listEdgesByProtocol(protocol) {
  return graphService.listEdgesByProtocol(protocol);
}

/**
 * Lists system IDs that match one system type.
 */
export function listSystemsByType(systemType) {
  return graphService.listSystemsByType(systemType);
}

/**
 * Builds the downstream graph projection for one system.
 */
export function getDownstreamGraph(systemId) {
  return graphService.getDownstreamGraph(systemId);
}

/**
 * Lists downstream affected systems for one system.
 */
export function listAffectedSystems(systemId) {
  return graphService.listAffectedSystems(systemId);
}

/**
 * Lists downstream impacted systems for one system.
 */
export function listImpactedSystems(systemId) {
  return graphService.listImpactedSystems(systemId);
}

/**
 * Lists upstream root-cause candidates for one system.
 */
export function listRootCauses(systemId) {
  return graphService.listRootCauses(systemId);
}

/**
 * Lists upstream root-cause candidates through the service implementation name.
 */
export function listRootCauseCandidates(systemId) {
  return graphService.listRootCauseCandidates(systemId);
}

/**
 * Fetches the full graph through the singleton graph service.
 */
export function getFullGraph() {
  return graphService.getFullGraph();
}

/**
 * Runs validated read-only Cypher through the singleton graph service.
 */
export function runReadOnlyCypher(cypher, params = {}) {
  return graphService.runReadOnlyCypher(cypher, params);
}
