import { API_BASE } from "../constants/graphOptions.js";
import { fetchJson } from "./fetchJson.js";

const API_ROOT = API_BASE.replace(/\/graph$/, "");

export class GraphApiClient {
  constructor({ graphBaseUrl = API_BASE, apiRoot = API_ROOT, requestJson = fetchJson } = {}) {
    this.graphBaseUrl = graphBaseUrl;
    this.apiRoot = apiRoot;
    this.requestJson = requestJson;
  }

  getSystems() {
    return this.requestJson(`${this.graphBaseUrl}/systems`);
  }

  getFullGraph() {
    return this.requestJson(`${this.graphBaseUrl}/full`);
  }

  getAffectedSystems(systemId) {
    return this.requestJson(`${this.graphBaseUrl}/affected/${encodeURIComponent(systemId)}`);
  }

  getRootCauses(systemId) {
    return this.requestJson(`${this.graphBaseUrl}/root-causes/${encodeURIComponent(systemId)}`);
  }

  getEdgesByProtocol(protocol) {
    return this.requestJson(`${this.graphBaseUrl}/edges/protocol/${encodeURIComponent(protocol)}`);
  }

  getSystemsByType(systemType) {
    return this.requestJson(`${this.graphBaseUrl}/systems/type/${encodeURIComponent(systemType)}`);
  }

  createSystem(payload) {
    return this.postJson(`${this.graphBaseUrl}/systems`, payload);
  }

  importDependenciesCsv(payload) {
    return this.postJson(`${this.apiRoot}/import/csv`, payload);
  }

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

export function getSystems() {
  return graphApiClient.getSystems();
}

export function getFullGraph() {
  return graphApiClient.getFullGraph();
}

export function getAffectedSystems(systemId) {
  return graphApiClient.getAffectedSystems(systemId);
}

export function getRootCauses(systemId) {
  return graphApiClient.getRootCauses(systemId);
}

export function getEdgesByProtocol(protocol) {
  return graphApiClient.getEdgesByProtocol(protocol);
}

export function getSystemsByType(systemType) {
  return graphApiClient.getSystemsByType(systemType);
}

export function createSystem(payload) {
  return graphApiClient.createSystem(payload);
}

export function importDependenciesCsv(payload) {
  return graphApiClient.importDependenciesCsv(payload);
}
