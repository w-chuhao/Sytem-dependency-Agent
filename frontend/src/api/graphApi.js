import { API_BASE } from "../constants/graphOptions.js";
import { fetchJson } from "./fetchJson.js";

const API_ROOT = API_BASE.replace(/\/graph$/, "");

// Read the list of known systems for the search dropdown.
export function getSystems() {
  return fetchJson(`${API_BASE}/systems`);
}

// Read the full graph used by Cytoscape.
export function getFullGraph() {
  return fetchJson(`${API_BASE}/full`);
}

// Read direct and propagating downstream effects for a selected system.
export function getAffectedSystems(systemId) {
  return fetchJson(`${API_BASE}/affected/${encodeURIComponent(systemId)}`);
}

// Read possible upstream causes for a selected failed system.
export function getRootCauses(systemId) {
  return fetchJson(`${API_BASE}/root-causes/${encodeURIComponent(systemId)}`);
}

// Read edges filtered to a single relationship protocol.
export function getEdgesByProtocol(protocol) {
  return fetchJson(`${API_BASE}/edges/protocol/${encodeURIComponent(protocol)}`);
}

// Read systems filtered by their stored systemType.
export function getSystemsByType(systemType) {
  return fetchJson(`${API_BASE}/systems/type/${encodeURIComponent(systemType)}`);
}

// Create or merge one source node plus optional outgoing edges.
export function createSystem(payload) {
  return fetchJson(`${API_BASE}/systems`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
}

// Preview or apply one CSV import through the backend import pipeline.
export function importDependenciesCsv(payload) {
  return fetchJson(`${API_ROOT}/import/csv`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });
}
