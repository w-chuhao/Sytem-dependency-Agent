import { useCallback, useState } from "react";
import { confirmEvidenceSource, generateEvidenceMemoryDraft, previewEvidenceUpload, promoteEvidenceSource } from "../api/evidenceApi.js";

const USER_ID_KEY = "systemDependencyUserId";
function userId() { let id = localStorage.getItem(USER_ID_KEY); if (!id) { id = `local-user-${crypto.randomUUID()}`; localStorage.setItem(USER_ID_KEY, id); } return id; }

export function useEvidenceImport() {
  const [preview, setPreview] = useState(null); const [loading, setLoading] = useState(false); const [status, setStatus] = useState(""); const [error, setError] = useState("");
  const run = useCallback(async (action, message) => { setLoading(true); setError(""); try { const result = await action(); setStatus(message(result)); return result; } catch (cause) { setError(cause.message); } finally { setLoading(false); } }, []);
  return { evidenceProps: { preview, loading, status, error,
    onPreview: (category, file) => run(() => previewEvidenceUpload({ userId: userId(), category, file }), result => { setPreview(result); return "Evidence preview is ready. Confirm systems before ingestion."; }),
    onConfirm: (sourceId, systemIds) => run(() => confirmEvidenceSource(sourceId, systemIds), result => `Evidence job ${result.jobId} is queued.`),
    onGenerateDraft: sourceId => run(() => generateEvidenceMemoryDraft(sourceId), () => "AI memory draft is ready to review and edit."),
    onPromote: (sourceId, memoryType, title, summary, selectedReferences) => run(() => promoteEvidenceSource(sourceId, { userId: userId(), memoryType, title, summary, selectedReferences }), result => `Memory promotion ${result.promotionId} is queued.`)
  }};
}
