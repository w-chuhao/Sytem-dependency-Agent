import { NBA_PROTOCOL_OPTIONS } from "../constants/graphOptions.js";

/**
 * Create one empty repeatable edge row for the add-system form.
 *
 * @returns {{ id: string, targetSystemId: string, protocol: string, propagate: boolean }}
 */
export function createEmptyEdgeDraft() {
  return {
    id: crypto.randomUUID(),
    targetSystemId: "",
    protocol: NBA_PROTOCOL_OPTIONS[0],
    propagate: true
  };
}

/**
 * Strip UI-only fields and whitespace before posting relationship rows.
 *
 * Empty rows are removed so the backend only receives meaningful edges.
 *
 * @param {{ id: string, targetSystemId: string, protocol: string, propagate: boolean }[]} edgeDrafts
 * @returns {{ targetSystemId: string, protocol: string, propagate: boolean }[]}
 */
export function buildEdgePayload(edgeDrafts) {
  return edgeDrafts
    .map(edge => ({
      targetSystemId: edge.targetSystemId.trim(),
      protocol: edge.protocol.trim(),
      propagate: edge.propagate
    }))
    .filter(edge => edge.targetSystemId || edge.protocol);
}
