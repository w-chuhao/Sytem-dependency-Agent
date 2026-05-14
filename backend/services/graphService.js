import { EdgeRequestMapper } from "./graph/EdgeRequestMapper.js";
import { DEFAULT_CANDIDATE_LIMIT } from "./graph/SystemCandidateSearch.js";
export { GraphService, graphService } from "./graph/GraphService.js";
import { graphService } from "./graph/GraphService.js";

export function sanitizeEdgeInputs(rawEdges) {
  return EdgeRequestMapper.sanitizeMany(rawEdges);
}

export function hasInvalidEdges(edges) {
  return EdgeRequestMapper.hasInvalidRows(edges);
}

export function createSystemWithEdges(input) {
  return graphService.createSystemWithEdges(input);
}

export function createSystemWithDependencies(input) {
  return graphService.createSystemWithDependencies(input);
}

export function getSystemById(systemId) {
  return graphService.getSystemById(systemId);
}

export function listSystems() {
  return graphService.listSystems();
}

export function listSystemTypes() {
  return graphService.listSystemTypes();
}

export function listProtocols() {
  return graphService.listProtocols();
}

export function upsertDependencyRow(input) {
  return graphService.upsertDependencyRow(input);
}

export function listSystemCandidates(rawSystemId, limit = DEFAULT_CANDIDATE_LIMIT) {
  return graphService.listSystemCandidates(rawSystemId, limit);
}

export function listEdgesByProtocol(protocol) {
  return graphService.listEdgesByProtocol(protocol);
}

export function listSystemsByType(systemType) {
  return graphService.listSystemsByType(systemType);
}

export function getDownstreamGraph(systemId) {
  return graphService.getDownstreamGraph(systemId);
}

export function listAffectedSystems(systemId) {
  return graphService.listAffectedSystems(systemId);
}

export function listImpactedSystems(systemId) {
  return graphService.listImpactedSystems(systemId);
}

export function listRootCauses(systemId) {
  return graphService.listRootCauses(systemId);
}

export function listRootCauseCandidates(systemId) {
  return graphService.listRootCauseCandidates(systemId);
}

export function getFullGraph() {
  return graphService.getFullGraph();
}

export function runReadOnlyCypher(cypher, params = {}) {
  return graphService.runReadOnlyCypher(cypher, params);
}
