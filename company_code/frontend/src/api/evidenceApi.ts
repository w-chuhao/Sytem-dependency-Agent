import { API_BASE } from "../constants/graphOptions.js";
import { fetchJson } from "./fetchJson.js";

const EVIDENCE_BASE = `${API_BASE.replace(/\/graph$/, "")}/evidence`;

export function getEvidenceFormats() {
  return fetchJson<{ extensions: string[] }>(`${EVIDENCE_BASE}/formats`, { method: "GET" });
}

export function getEvidencePreview(sourceId: string) {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/preview`, { method: "GET" });
}

export function previewEvidenceUpload({ userId, file }: { userId: string; file: File }) {
  const form = new FormData();
  form.set("userId", userId);
  form.set("file", file);
  return fetchJson<any>(`${EVIDENCE_BASE}/uploads/preview`, { method: "POST", body: form });
}

export function confirmEvidenceSource(sourceId: string, systemIds: string[], sections: object[] = []) {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/confirm`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ systemIds, sections }) });
}

export function getEvidenceJob(sourceId: string) {
  return fetchJson<any>(`${EVIDENCE_BASE}/jobs/${encodeURIComponent(sourceId)}`, { method: "GET" });
}

export function generateEvidenceMemoryDraft(sourceIds: string[]) {
  const primarySourceId = sourceIds[0];
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(primarySourceId)}/memory-draft`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ sourceIds }) });
}

export function promoteEvidenceSource(sourceId: string, payload: { userId: string; memoryType: string; title: string; summary: string; confidence: number; systemIds: string[]; sourceIds: string[]; selectedReferences: object[] }) {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/promote`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
}


export function getDocumentReview(sourceId: string, sectionId = "") {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/document-review?sectionId=${encodeURIComponent(sectionId)}`, { method: "GET" });
}

export function proposeDocumentReview(sourceId: string, documentSubtype: string, sectionId = "") {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/document-review/proposals`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ documentSubtype, sectionId }),
  });
}

export function saveDocumentReview(sourceId: string, review: object) {
  return fetchJson<any>(`${EVIDENCE_BASE}/sources/${encodeURIComponent(sourceId)}/document-review`, {
    method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ review }),
  });
}
