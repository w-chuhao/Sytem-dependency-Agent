import { useCallback, useEffect, useRef, useState } from "react";
import { getMemoryJob } from "../api/aiApi.js";
import { confirmEvidenceSource, generateEvidenceMemoryDraft, getEvidenceJob, previewEvidenceUpload, promoteEvidenceSource } from "../api/evidenceApi.js";

const USER_ID_KEY = "systemDependencyUserId";

function userId() {
  let id = localStorage.getItem(USER_ID_KEY);
  if (!id) {
    id = `local-user-${crypto.randomUUID()}`;
    localStorage.setItem(USER_ID_KEY, id);
  }
  return id;
}

export function useEvidenceImport() {
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingAction, setLoadingAction] = useState("");
  const [ingestionStatus, setIngestionStatus] = useState("");
  const [ingestionError, setIngestionError] = useState("");
  const [summaryStatus, setSummaryStatus] = useState("");
  const [summaryError, setSummaryError] = useState("");
  const pollingTimers = useRef(new Set<number>());

  useEffect(() => () => pollingTimers.current.forEach(timer => window.clearTimeout(timer)), []);

  const run = useCallback(async (actionName, action, setStatus, setError, message) => {
    setLoading(true);
    setLoadingAction(actionName);
    setError("");
    try {
      const result = await action();
      setStatus(message(result));
      return result;
    } catch (cause) {
      setError(cause.message);
      return undefined;
    } finally {
      setLoading(false);
      setLoadingAction("");
    }
  }, []);

  const pollJob = useCallback((loadJob, setStatus, setError, formatStatus, onTerminal = undefined) => {
    const check = async () => {
      try {
        const job = await loadJob();
        setStatus(formatStatus(job));
        if (["completed", "completed_with_warnings", "failed"].includes(job.status)) {
          onTerminal?.(job);
          return;
        }
        const timer = window.setTimeout(check, 2000);
        pollingTimers.current.add(timer);
      } catch (cause) {
        setError(`Could not refresh job status: ${cause.message}`);
      }
    };
    const timer = window.setTimeout(check, 1000);
    pollingTimers.current.add(timer);
  }, []);

  const previewEvidence = file => {
    setSummaryStatus("");
    setSummaryError("");
    return run(
      "preview",
      () => previewEvidenceUpload({ userId: userId(), file }),
      setIngestionStatus,
      setIngestionError,
      result => {
        setPreview(result);
        return result.reused
          ? `This file already exists and is ${result.status}. Reusing the existing source.`
          : "Evidence preview is ready. Confirm systems before ingestion.";
      },
    );
  };

  const confirmEvidence = async (sourceId, systemIds, sections = []) => {
    const result = await run(
      "confirm",
      () => confirmEvidenceSource(sourceId, systemIds, sections),
      setIngestionStatus,
      setIngestionError,
      value => value.children?.length
        ? `${value.children.length} evidence sources are queued. Tracking progress…`
        : "Evidence ingestion is queued. Tracking progress…",
    );
    if (!result) return result;

    setPreview(current => current ? { ...current, status: "queued", childSources: result.children || current.childSources } : current);
    const jobs = result.children?.length ? result.children : [result];
    const terminalJobs = new Map();
    jobs.forEach(item => pollJob(
      () => getEvidenceJob(item.jobId),
      setIngestionStatus,
      setIngestionError,
      job => ["completed", "completed_with_warnings"].includes(job.status)
        ? `${item.category || "Evidence"} ingestion complete: ${job.chunkCount} chunks indexed.`
        : job.status === "failed"
          ? `${item.category || "Evidence"} ingestion failed: ${job.error || "unknown error"}`
          : job.status === "queued"
            ? `${item.category || "Evidence"} ingestion is waiting for the worker (${job.stage}).`
            : `${item.category || "Evidence"} ingestion is ${job.stage}.`,
      job => {
        terminalJobs.set(item.jobId, job);
        if (terminalJobs.size !== jobs.length) return;
        const allSuccessful = [...terminalJobs.values()].every(done => ["completed", "completed_with_warnings"].includes(done.status));
        setPreview(current => current ? { ...current, status: allSuccessful ? "active" : "failed" } : current);
      },
    ));
    return result;
  };

  const generateDraft = sourceIds => run(
    "draft",
    () => generateEvidenceMemoryDraft(sourceIds),
    setSummaryStatus,
    setSummaryError,
    () => "AI memory draft is ready to review and edit.",
  );

  const promoteSummary = async (sourceIds, memoryType, title, summary, confidence, systemIds, selectedReferences) => {
    const currentUserId = userId();
    const result = await run(
      "promote",
      () => promoteEvidenceSource(sourceIds[0], { userId: currentUserId, memoryType, title, summary, confidence, systemIds, sourceIds, selectedReferences }),
      setSummaryStatus,
      setSummaryError,
      value => `Memory promotion ${value.promotionId} is queued. Tracking progress…`,
    );
    if (result) {
      pollJob(
        () => getMemoryJob(currentUserId, result.memoryJobId),
        setSummaryStatus,
        setSummaryError,
        job => job.status === "completed" || job.status === "completed_with_warnings"
          ? `Memory promotion ${job.status.replaceAll("_", " ")}.`
          : job.status === "failed"
            ? `Memory promotion failed: ${job.error || "unknown error"}`
            : `Memory promotion is ${job.stage}.`,
      );
    }
    return result;
  };

  return {
    evidenceProps: {
      preview,
      loading,
      loadingAction,
      ingestionStatus,
      ingestionError,
      summaryStatus,
      summaryError,
      onPreview: previewEvidence,
      onConfirm: confirmEvidence,
      onGenerateDraft: generateDraft,
      onPromote: promoteSummary,
    },
  };
}
