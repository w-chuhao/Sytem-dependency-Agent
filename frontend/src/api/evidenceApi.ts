import { API_BASE } from "../constants/graphOptions.js";
import { fetchJson } from "./fetchJson.js";

const EVIDENCE_BASE = `${API_BASE.replace(/\/graph$/, "")}/evidence`;

export function previewEvidenceUpload({ userId, category, file }: { userId: string; category: string; file: File }) {
  const form = new FormData();
  form.set("userId", userId);
  form.set("category", category);
  form.set("file", file);
  return fetchJson<any>(`${EVIDENCE_BASE}/uploads/preview`, { method: "POST", body: form });
}

export function confirmEvidenceSource(sourceId: string, systemIds: string[]) {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/confirm`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ systemIds }) });
}

export function generateEvidenceMemoryDraft(sourceId: string) {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/memory-draft`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({}) });
}

export function promoteEvidenceSource(sourceId: string, payload: { userId: string; memoryType: string; title: string; summary: string; selectedReferences: object[] }) {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/promote`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
}
