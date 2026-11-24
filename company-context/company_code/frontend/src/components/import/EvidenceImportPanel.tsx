import { useEffect, useRef, useState } from "react";
import { DocumentReview } from "./DocumentReview.js";
import { EvidenceSectionReview } from "./EvidenceSectionReview.js";
import type { EvidenceSection } from "./evidenceReviewModel.js";
import { canConfirmSections } from "./evidenceReviewModel.js";

function stringIds(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((item): item is string => typeof item === "string")
    : [];
}

/** Upload evidence, review it, ingest it, and optionally preview an AI overview. */
export function EvidenceImportPanel({
  acceptedExtensions,
  preparing,
  onPreview,
  onConfirm,
  onGenerateOverview,
  systems,
  loading,
  loadingAction,
  ingestionStatus,
  ingestionError,
  summaryStatus,
  summaryError,
  preview,
}) {
  const [existingReviewId, setExistingReviewId] = useState("");
  const [openReviewId, setOpenReviewId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [systemIds, setSystemIds] = useState<string[]>([]);
  const [sections, setSections] = useState<EvidenceSection[]>([]);
  const [overviewSourceIds, setOverviewSourceIds] = useState<string[]>([]);
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const overviewGeneration = useRef(0);

  useEffect(() => {
    if (!preview) return;
    setSystemIds(stringIds(preview.candidateSystemIds));
    setSections((preview.sections || []).map(section => ({
      ...section,
      systemIds: stringIds(section.candidateSystemIds),
      included: section.included !== false,
    })));
    setOverviewSourceIds(preview.mixed ? [] : [preview.sourceId]);
    setTitle("");
    setSummary("");
  }, [preview?.sourceId]);

  useEffect(() => {
    if (preview?.childSources?.length) setOverviewSourceIds(preview.childSources.map(source => source.sourceId));
  }, [preview?.childSources]);

  const actionLabel = (action, idle, busy) => loadingAction === action
    ? <><span className="button-spinner" aria-hidden="true" />{busy}</>
    : idle;
  const mixedReady = canConfirmSections(sections);
  const childSources = preview?.childSources || [];
  const overviewReady = overviewSourceIds.length > 0;
  const canGenerateOverview = overviewReady && ["queued", "processing", "active"].includes(preview?.status);
  const ingestReady = preview?.status === "draft";
  const selectionKey = JSON.stringify(overviewSourceIds);
  useEffect(() => {
    overviewGeneration.current += 1;
    setTitle("");
    setSummary("");
    return () => { overviewGeneration.current += 1; };
  }, [preview?.sourceId, selectionKey, file]);

  const generateOverview = async () => {
    const generation = ++overviewGeneration.current;
    const draft = await onGenerateOverview(overviewSourceIds);
    if (draft && generation === overviewGeneration.current) {
      setTitle(draft.title);
      setSummary(draft.summary);
    }
  };

  const normalSystemReview = () => {
    const selected = systems.filter(system => systemIds.includes(system.systemId));
    const available = systems.filter(system => !systemIds.includes(system.systemId));
    return <div className="field"><span>Confirm related systems</span><div className="evidence-system-manager"><div className="evidence-selected-systems"><span className="evidence-system-heading">Selected systems</span>{selected.length ? <ul>{selected.map(system => <li key={system.systemId}><span>{system.name}</span><button type="button" className="evidence-remove-system" disabled={loading || !ingestReady} onClick={() => setSystemIds(current => current.filter(item => item !== system.systemId))}>Remove</button></li>)}</ul> : <p>No systems selected yet.</p>}</div><label className="evidence-add-system"><span className="evidence-system-heading">Add another system</span><select value="" disabled={loading || !ingestReady || !available.length} onChange={event => event.target.value && setSystemIds(current => [...current, event.target.value])}><option value="">{available.length ? "Choose a system…" : "All systems are selected"}</option>{available.map(system => <option key={system.systemId} value={system.systemId}>{system.name}</option>)}</select></label></div></div>;
  };

  const overviewSourceReview = childSources.length ? <div className="field"><span>Evidence sources included in overview</span><div className="evidence-selected-systems"><ul>{childSources.map(source => { const confirmedSystemIds = stringIds(source.systemIds); return <li key={source.sourceId}><label><input type="checkbox" checked={overviewSourceIds.includes(source.sourceId)} disabled={loading} onChange={event => setOverviewSourceIds(current => event.target.checked ? [...current, source.sourceId] : current.filter(id => id !== source.sourceId))} /> {source.category.replace("_", " ")}</label><small>{confirmedSystemIds.length ? `${confirmedSystemIds.length} confirmed system${confirmedSystemIds.length === 1 ? "" : "s"}` : "No confirmed systems"}</small></li>; })}</ul></div></div> : null;

  const sectionReview = preview?.mixed
    ? <EvidenceSectionReview key={preview.sourceId} sections={sections} systems={systems} disabled={loading || !ingestReady} onChange={setSections} />
    : normalSystemReview();

  return <section className="control-deck import-deck evidence-import">
    <div className="controls-heading">
      <h2>Import evidence</h2>
      <p>Upload reports or telemetry, confirm related systems, and optionally preview an AI overview.</p>
    </div>
    <div className="controls import-form">
      <label className="field field-search">
        <span>Evidence file</span>
        <input type="file" accept={acceptedExtensions.join(",")} onChange={event => setFile(event.target.files?.[0] || null)} />
        <small className="field-hint">AI identifies source types and separates mixed DOCX sections for review. {file?.name || "No file selected."}</small>
      </label>
      <button type="button" className="secondary-button" disabled={!file || loading || preparing || !acceptedExtensions.length} onClick={() => file && onPreview(file)}>{preparing ? "Preparing preview…" : actionLabel("preview", "Preview evidence", "Preparing preview…")}</button>
    </div>
    <details><summary>Review an existing document</summary>
      <label className="field"><span>Source ID</span><input value={existingReviewId} onChange={event => setExistingReviewId(event.target.value)} /></label>
      <button type="button" className="secondary-button" onClick={() => setOpenReviewId(existingReviewId.trim())}>Open document review</button>
      {openReviewId ? <DocumentReview key={openReviewId} sourceId={openReviewId} active /> : null}
    </details>
    {!preview && ingestionStatus ? <div className="form-status" role="status">{ingestionStatus}</div> : null}
    {!preview && ingestionError ? <div className="error" role="alert">{ingestionError}</div> : null}
    {preview ? <div className="import-preview">
      <div className="import-summary">
        {preview.reused ? "Existing source reused" : "Draft source"}: {preview.sourceId}. Identified as {preview.mixed ? "mixed document" : preview.category?.replace("_", " ") || "unknown"}
        {!preview.mixed && preview.classification?.confidence != null ? ` (${Math.round(preview.classification.confidence * 100)}% confidence)` : ""}.
      </div>
      <div className="evidence-ingestion-review">
        {sectionReview}
        {["draft", "active"].includes(preview.status) && !["event", "metric"].includes(preview.category) ? (
          preview.mixed ? sections.filter(section => section.included).map(section => <details key={section.sectionId}>
            <summary>Document review: {section.title || section.sectionId}</summary>
            <DocumentReview sourceId={preview.sourceId} sectionId={section.sectionId} active={preview.status === "active"} />
          </details>) : <DocumentReview sourceId={preview.sourceId} active={preview.status === "active"} />
        ) : null}
        <div className="evidence-ingestion-actions">
          {preview.mixed ? <p>{sections.filter(section => section.included).length} sections selected. Review suggested matches before confirming.</p> : null}
          <button type="button" className="primary-button evidence-confirm-button"
            disabled={loading || !ingestReady || (preview.mixed && !mixedReady)}
            onClick={() => onConfirm(preview.sourceId, systemIds, preview.mixed ? sections.map(section => ({ sectionId: section.sectionId, category: section.category, systemIds: section.systemIds, included: section.included })) : [])}>
            {ingestReady ? actionLabel("confirm", preview.mixed ? "Confirm sections and ingest" : "Confirm and ingest", "Queueing ingestion…") : preview.status === "active" ? "Evidence ingested" : preview.status === "failed" ? "Ingestion failed" : "Ingestion in progress"}
          </button>
        </div>
        {ingestionStatus ? <div className="form-status" role="status">{ingestionStatus}</div> : null}
        {ingestionError ? <div className="error" role="alert">{ingestionError}</div> : null}
      </div>
      <details className="evidence-memory-panel">
        <summary>AI overview <span>· optional preview</span></summary>
        <div className="evidence-promotion">
          <h3>Overview of selected evidence</h3>
          <p>This overview is temporary. It is not saved to the knowledge base or long-term memory.</p>
          {overviewSourceReview}
          <button type="button" className="secondary-button" disabled={loading || !canGenerateOverview} onClick={generateOverview}>{actionLabel("draft", "Generate AI overview", "Generating overview…")}</button>
          {title ? <h4>{title}</h4> : null}
          {summary ? <p style={{ whiteSpace: "pre-wrap" }}>{summary}</p> : null}
          {summaryStatus ? <div className="form-status" role="status">{summaryStatus}</div> : null}
          {summaryError ? <div className="error" role="alert">{summaryError}</div> : null}
        </div>
      </details>
    </div> : null}
  </section>;
}
