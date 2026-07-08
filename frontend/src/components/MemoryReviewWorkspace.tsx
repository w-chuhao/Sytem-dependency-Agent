/**
 * Defines React UI components for memory review workspace.
 */
import { useCallback, useEffect, useState } from "react";
import {
  approvePendingMemory,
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

  /**
   * Loads queue.
   */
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

  /**
   * Provides review memory.
   */
  const reviewMemory = useCallback(
    async (memoryId: string, action: "approve" | "reject") => {
      if (!userId || !memoryId) return;

      setActionMemoryId(memoryId);
      setError("");
      try {
        if (action === "approve") {
          await approvePendingMemory(userId, memoryId);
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
    [userId]
  );

  /**
   * Provides return.
   */
  return (
    <main className="memory-review-workspace">
      {error ? <div className="error">{error}</div> : null}
      {loading ? <div className="status">Loading memory review queue...</div> : null}
      {!loading && !memories.length ? <div className="status">No memories need review.</div> : null}

      <div className="memory-review-list">
        {memories.map(memory => {
          const memoryId = memory.memoryId || "";
          const busy = actionMemoryId === memoryId;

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

              <div className="memory-review-actions">
                <button
                  type="button"
                  className="primary-button"
                  disabled={busy}
                  onClick={() => reviewMemory(memoryId, "approve")}
                >
                  Approve
                </button>
                <button
                  type="button"
                  className="secondary-button"
                  disabled={busy}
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
