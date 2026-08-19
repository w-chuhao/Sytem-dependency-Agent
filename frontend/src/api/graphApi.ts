/**
 * Defines frontend API helpers for graph api.
 */
import { API_BASE } from "../constants/graphOptions.js";
import type {
  CsvImportResult,
  DependencyGraph,
  ProtocolEdgeResult,
  RootCauseResult
} from "../graph/types.js";
import { fetchJson } from "./fetchJson.js";

export type SystemRecord = {
  systemId: string;
  name: string;
  systemType: string;
};

const API_ROOT = API_BASE.replace(/\/graph$/, "");

/**
 * Encapsulates graph api client behavior.
 */
export class GraphApiClient {
  graphBaseUrl: string;
  apiRoot: string;
  requestJson: typeof fetchJson;

  /**
   * Stores API endpoints and the request helper used by graph and import calls.
   */
  constructor({ graphBaseUrl = API_BASE, apiRoot = API_ROOT, requestJson = fetchJson }: {
    graphBaseUrl?: string;
    apiRoot?: string;
    requestJson?: typeof fetchJson;
  } = {}) {
    this.graphBaseUrl = graphBaseUrl;
    this.apiRoot = apiRoot;
    this.requestJson = requestJson;
  }

  /**
   * Fetches the complete graph for visualization.
   */
  getFullGraph(): Promise<DependencyGraph> {
    return this.requestJson<DependencyGraph>(`${this.graphBaseUrl}/full`);
  }

  /**
   * Fetches downstream systems affected by the given system ID.
   */
  getAffectedSystems(systemId: string): Promise<{ affected?: string[] }> {
    return this.requestJson<{ affected?: string[] }>(
      `${this.graphBaseUrl}/affected/${encodeURIComponent(systemId)}`
    );
  }

  /**
   * Fetches upstream systems that may be root causes for the given system ID.
   */
  getRootCauses(systemId: string): Promise<{ rootCauses?: RootCauseResult[] }> {
    return this.requestJson<{ rootCauses?: RootCauseResult[] }>(
      `${this.graphBaseUrl}/root-causes/${encodeURIComponent(systemId)}`
    );
  }

  /**
   * Fetches dependency edges that use the given protocol.
   */
  getEdgesByProtocol(protocol: string): Promise<{ edges?: ProtocolEdgeResult[] }> {
    return this.requestJson<{ edges?: ProtocolEdgeResult[] }>(
      `${this.graphBaseUrl}/edges/protocol/${encodeURIComponent(protocol)}`
    );
  }

  /**
   * Fetches system nodes filtered by Internal or External type.
   */
  getSystemsByType(systemType: string): Promise<{ systems?: string[] }> {
    return this.requestJson<{ systems?: string[] }>(
      `${this.graphBaseUrl}/systems/type/${encodeURIComponent(systemType)}`
    );
  }

  /** Fetches stable system records for CSV source-system selection. */
  getSystemRecords(): Promise<{ systems?: SystemRecord[] }> {
    return this.requestJson<{ systems?: SystemRecord[] }>(`${this.graphBaseUrl}/system-records`);
  }

  /**
   * Sends CSV import data to the backend preview/apply endpoint.
   */
  importDependenciesCsv(payload: unknown): Promise<CsvImportResult> {
    return this.postJson(`${this.apiRoot}/import/csv`, payload);
  }

  /**
   * Sends a JSON POST request through the shared request helper.
   */
  postJson<T = unknown>(url: string, payload: unknown): Promise<T> {
    return this.requestJson<T>(url, {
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
 * Public helper for fetching the full graph with the singleton API client.
 */
export function getFullGraph() {
  return graphApiClient.getFullGraph();
}

/**
 * Public helper for fetching affected systems with the singleton API client.
 */
export function getAffectedSystems(systemId: string) {
  return graphApiClient.getAffectedSystems(systemId);
}

/**
 * Public helper for fetching root causes with the singleton API client.
 */
export function getRootCauses(systemId: string) {
  return graphApiClient.getRootCauses(systemId);
}

/**
 * Public helper for fetching protocol-specific edges with the singleton API client.
 */
export function getEdgesByProtocol(protocol: string) {
  return graphApiClient.getEdgesByProtocol(protocol);
}

/**
 * Public helper for fetching systems by type with the singleton API client.
 */
export function getSystemsByType(systemType: string) {
  return graphApiClient.getSystemsByType(systemType);
}

/** Public helper for the source-system selector used by CSV import rows. */
export function getSystemRecords() {
  return graphApiClient.getSystemRecords();
}

/**
 * Public helper for importing dependency CSV data with the singleton API client.
 */
export function importDependenciesCsv(payload: unknown) {
  return graphApiClient.importDependenciesCsv(payload);
}
