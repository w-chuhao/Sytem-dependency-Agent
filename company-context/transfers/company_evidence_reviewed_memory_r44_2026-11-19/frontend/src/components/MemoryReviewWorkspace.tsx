import { useCallback, useEffect, useState } from "react";
import {
  approvePendingMemory,
  supersedeDocumentedMemory,
  listPendingReviewMemories,
  rejectPendingMemory
} from "../api/aiApi.js";
import type { LongTermMemory } from "../graph/types.js";

const USER_ID_STORAGE_KEY = "systemDependencyUserId";

/**
 * Reads stored user id.
 */
function readStoredUserId() {
  return localStorage.getItem(USER_ID_STORAGE_KEY) || "";
}

/**
 * Renders the review queue for long-term memories that need a user decision.
 */
export function MemoryReviewWorkspace() {
  const [userId] = useState(readStoredUserId);
  const [memories, setMemories] = useState<LongTermMemory[]>([]);
  const [loading, setLoading] = useState(false);
  const [actionMemoryId, setActionMemoryId] = useState("");
  const [error, setError] = useState("");
  const [confirmations, setConfirmations] = useState<Record<string, Record<string, boolean>>>({});
  const [documentedSources, setDocumentedSources] = useState<Record<string, string>>({});

  const loadQueue = useCallback(async () => {
    if (!userId) {
      setMemories([]);
      return;
    }

    setLoading(true);
    setError("");
    try {
      const data = await listPendingReviewMemories(userId);
      setMemories(Array.isArray(data) ? data : []);
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Failed to load memories.");
    } finally {
      setLoading(false);
    }
  }, [userId]);

  useEffect(() => {
    loadQueue();
  }, [loadQueue]);

  const reviewMemory = useCallback(
    async (memoryId: string, action: "approve" | "reject" | "supersede") => {
      if (!userId || !memoryId) return;

      setActionMemoryId(memoryId);
      setError("");
      try {
        if (action === "approve") {
          await approvePendingMemory(userId, memoryId, confirmations[memoryId] || {});
        } else if (action === "supersede") {
          await supersedeDocumentedMemory(userId, memoryId, documentedSources[memoryId] || "");
        } else {
          await rejectPendingMemory(userId, memoryId);
        }
        setMemories(current => current.filter(memory => memory.memoryId !== memoryId));
      } catch (reviewError) {
        setError(reviewError instanceof Error ? reviewError.message : "Review action failed.");
      } finally {
        setActionMemoryId("");
      }
    },
    [userId, confirmations, documentedSources]
  );

  return (
    <main className="memory-review-workspace">
      {error ? <div className="error">{error}</div> : null}
      {loading ? <div className="status">Loading memory review queue...</div> : null}
      {!loading && !memories.length ? <div className="status">No memories need review.</div> : null}

      <div className="memory-review-list">
        {memories.map(memory => {
          const memoryId = memory.memoryId || "";
          const busy = actionMemoryId === memoryId;
          const admission = memory.details?.admission;
          const outcome = admission?.candidateKind === "undocumented_outcome";
          const approved = admission?.review?.approved === true;
          const legacy = admission?.version !== "reviewed-learning-v1";
          const required = ["sourcesConfirmed", "noveltyConfirmed", outcome ? "outcomeConfirmed" : "distinctIncidentsConfirmed"];
          const ready = !legacy && memory.sourceVerification?.status === "available" && required.every(key => confirmations[memoryId]?.[key]);

          return (
            <article className="memory-review-item" key={memoryId}>
              <div className="memory-review-header">
                <div>
                  <p className="memory-review-kicker">{memory.memoryType || "long_term_memory"}</p>
                  <h2>{memory.title || "Untitled memory"}</h2>
                </div>
                <span className="memory-review-status">{memory.status || "pending_review"}</span>
              </div>

              <p className="memory-review-summary">{memory.summary || "No summary provided."}</p>

              <div className="memory-review-meta">
                <span>
                  <strong>{typeof memory.confidence === "number" ? memory.confidence.toFixed(2) : "n/a"}</strong>
                  confidence
                </span>
                <span>
                  <strong>{memory.systemIds?.length || 0}</strong>
                  systems
                </span>
                <span>
                  <strong>{memory.evidenceReferences?.length || 0}</strong>
                  evidence refs
                </span>
              </div>

              {memory.systemIds?.length ? (
                <div className="memory-review-systems">
                  {memory.systemIds.map(systemId => (
                    <span key={systemId}>{systemId}</span>
                  ))}
                </div>
              ) : null}

              {legacy ? <p>Legacy memory is excluded from recall. Ask the investigation agent to re-curate it with distinct incident sources or an attributed user outcome.</p> : <div>
                <p><strong>Added value:</strong> {admission?.noveltyRationale}</p>
                <p><strong>Applies when:</strong> {admission?.conditions}</p>
                <p><strong>Uncertainties:</strong> {admission?.uncertainties || "None recorded; reviewer must check."}</p>
                {admission?.cases?.map(item => <section key={item.incidentKey}>
                  <h3>{item.incidentKey} {item.incidentDate || "Date unavailable"}</h3>
                  {item.references.map((ref, index) => <blockquote key={`${ref.chunkId}-${index}`}>
                    <p>{ref.quote}</p><cite>{ref.citation || ref.sourceId} · {ref.chunkId}</cite>
                  </blockquote>)}
                </section>)}
                {outcome ? <div><blockquote>{admission?.userStatement}</blockquote>
                  <p>User-reported action: {admission?.action}</p><p>Reported outcome: {admission?.reportedOutcome}</p>
                  <p>Attribution: session {admission?.sourceSessionId}, event {admission?.sourceEventId}</p></div> : null}
                <p>Source check: {memory.sourceVerification?.status} {memory.sourceVerification?.reason}</p>
                {!approved ? required.map(key => <label key={key} style={{ display: "block" }}>
                  <input type="checkbox" checked={!!confirmations[memoryId]?.[key]} onChange={event => setConfirmations(current => ({ ...current, [memoryId]: { ...current[memoryId], [key]: event.target.checked } }))} />
                  {{ sourcesConfirmed: "I checked the original quotes or attributed user statement.", noveltyConfirmed: "This adds useful insight beyond document summaries / is not yet documented.", distinctIncidentsConfirmed: "These are distinct incidents, not repeated reports or chats.", outcomeConfirmed: "The user explicitly reported this concrete outcome and action." }[key]}
                </label>) : <p>Approved by {admission?.review?.reviewedBy} at {admission?.review?.reviewedAt}</p>}
                {outcome ? <div><label>Later knowledge-base source ID <input value={documentedSources[memoryId] || ""} onChange={event => setDocumentedSources(current => ({ ...current, [memoryId]: event.target.value }))} /></label>
                  <button disabled={busy || !documentedSources[memoryId]?.trim()} onClick={() => reviewMemory(memoryId, "supersede")}>Link source and supersede</button></div> : null}
              </div>}

              <div className="memory-review-actions">
                <button
                  type="button"
                  className="primary-button"
                  disabled={busy || !ready || approved}
                  onClick={() => reviewMemory(memoryId, "approve")}
                >
                  Approve
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  disabled={busy || approved}
                  onClick={() => reviewMemory(memoryId, "reject")}
                >
                  Reject
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </main>
  );
}
