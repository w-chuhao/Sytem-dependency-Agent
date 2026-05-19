import { API_BASE } from "../constants/graphOptions.js";
import { fetchJson } from "./fetchJson.js";

const API_ROOT = API_BASE.replace(/\/graph$/, "");

export class GraphApiClient {
  /**
   * Stores API endpoints and the request helper used by graph and import calls.
   */
  constructor({ graphBaseUrl = API_BASE, apiRoot = API_ROOT, requestJson = fetchJson } = {}) {
    this.graphBaseUrl = graphBaseUrl;
    this.apiRoot = apiRoot;
    this.requestJson = requestJson;
  }

  /**
   * Fetches every system node available in the graph.
   */
  getSystems() {
    return this.requestJson(`${this.graphBaseUrl}/systems`);
  }

  /**
   * Fetches the complete graph for visualization.
   */
  getFullGraph() {
    return this.requestJson(`${this.graphBaseUrl}/full`);
  }

  /**
   * Fetches downstream systems affected by the given system ID.
   */
  getAffectedSystems(systemId) {
    return this.requestJson(`${this.graphBaseUrl}/affected/${encodeURIComponent(systemId)}`);
  }

  /**
   * Fetches upstream systems that may be root causes for the given system ID.
   */
  getRootCauses(systemId) {
    return this.requestJson(`${this.graphBaseUrl}/root-causes/${encodeURIComponent(systemId)}`);
  }

  /**
   * Fetches dependency edges that use the given protocol.
   */
  getEdgesByProtocol(protocol) {
    return this.requestJson(`${this.graphBaseUrl}/edges/protocol/${encodeURIComponent(protocol)}`);
  }

  /**
   * Fetches system nodes filtered by Internal or External type.
   */
  getSystemsByType(systemType) {
    return this.requestJson(`${this.graphBaseUrl}/systems/type/${encodeURIComponent(systemType)}`);
  }

  /**
   * Creates or updates a system node through the graph API.
   */
  createSystem(payload) {
    return this.postJson(`${this.graphBaseUrl}/systems`, payload);
  }

  /**
   * Sends CSV import data to the backend preview/apply endpoint.
   */
  importDependenciesCsv(payload) {
    return this.postJson(`${this.apiRoot}/import/csv`, payload);
  }

  /**
   * Sends a JSON POST request through the shared request helper.
   */
  postJson(url, payload) {
    return this.requestJson(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });
  }
}

export const graphApiClient = new GraphApiClient();

/**
 * Public helper for fetching all systems with the singleton API client.
 */
export function getSystems() {
  return graphApiClient.getSystems();
}

/**
 * Public helper for fetching the full graph with the singleton API client.
 */
export function getFullGraph() {
  return graphApiClient.getFullGraph();
}

/**
 * Public helper for fetching affected systems with the singleton API client.
 */
export function getAffectedSystems(systemId) {
  return graphApiClient.getAffectedSystems(systemId);
}

/**
 * Public helper for fetching root causes with the singleton API client.
 */
export function getRootCauses(systemId) {
  return graphApiClient.getRootCauses(systemId);
}

/**
 * Public helper for fetching protocol-specific edges with the singleton API client.
 */
export function getEdgesByProtocol(protocol) {
  return graphApiClient.getEdgesByProtocol(protocol);
}

/**
 * Public helper for fetching systems by type with the singleton API client.
 */
export function getSystemsByType(systemType) {
  return graphApiClient.getSystemsByType(systemType);
}

/**
 * Public helper for creating a system with the singleton API client.
 */
export function createSystem(payload) {
  return graphApiClient.createSystem(payload);
}

/**
 * Public helper for importing dependency CSV data with the singleton API client.
 */
export function importDependenciesCsv(payload) {
  return graphApiClient.importDependenciesCsv(payload);
}
