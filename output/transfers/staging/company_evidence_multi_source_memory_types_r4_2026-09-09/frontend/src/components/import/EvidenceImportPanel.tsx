import { useEffect, useState } from "react";

const ACCEPTED = ".pdf,.docx,.txt,.csv,.json";

function stringIds(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((item): item is string => typeof item === "string")
    : [];
}

/** Upload evidence, review it, ingest it, and optionally promote a reviewed summary. */
export function EvidenceImportPanel({
  onPreview,
  onConfirm,
  onGenerateDraft,
  onPromote,
  systems,
  loading,
  loadingAction,
  ingestionStatus,
  ingestionError,
  summaryStatus,
  summaryError,
  preview,
}) {
  const [file, setFile] = useState<File | null>(null);
  const [systemIds, setSystemIds] = useState<string[]>([]);
  const [sections, setSections] = useState<any[]>([]);
  const [promotionSourceIds, setPromotionSourceIds] = useState<string[]>([]);
  const [promotionSystemIds, setPromotionSystemIds] = useState<string[]>([]);
  const [memoryType, setMemoryType] = useState("investigation_summary");
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [confidence, setConfidence] = useState<number | null>(null);

  useEffect(() => {
    if (!preview) return;
    setSystemIds(stringIds(preview.candidateSystemIds));
    setSections((preview.sections || []).map(section => ({
      ...section,
      systemIds: stringIds(section.candidateSystemIds),
      included: section.included !== false,
    })));
    setPromotionSourceIds(preview.mixed ? [] : [preview.sourceId]);
    setTitle("");
    setSummary("");
    setConfidence(null);
  }, [preview?.sourceId]);

  useEffect(() => {
    if (preview?.childSources?.length) setPromotionSourceIds(preview.childSources.map(source => source.sourceId));
  }, [preview?.childSources]);

  useEffect(() => {
    if (!preview) return;
    const selectedSources = (preview.childSources || []).filter(source => promotionSourceIds.includes(source.sourceId));
    const sourceSystemIds: string[] = selectedSources.flatMap(source => stringIds(source.systemIds));
    const nextPromotionSystemIds: string[] = preview.mixed
      ? Array.from(new Set<string>(sourceSystemIds))
      : systemIds;
    setPromotionSystemIds(nextPromotionSystemIds);
  }, [preview?.sourceId, preview?.childSources, preview?.mixed, promotionSourceIds, systemIds]);

  const actionLabel = (action, idle, busy) => loadingAction === action
    ? <><span className="button-spinner" aria-hidden="true" />{busy}</>
    : idle;
  const updateSection = (id, change) => setSections(current => current.map(section => section.sectionId === id ? { ...section, ...change } : section));
  const mixedReady = sections.some(section => section.included) && sections.filter(section => section.included).every(section => ["incident_report", "system_profile"].includes(section.category));
  const childSources = preview?.childSources || [];
  const canPromote = promotionSourceIds.length > 0;
  const canGenerateDraft = canPromote && ["queued", "processing", "active"].includes(preview?.status);
  const ingestReady = preview?.status === "draft";
  const selectedPromotionSystems = systems.filter(system => promotionSystemIds.includes(system.systemId));
  const availablePromotionSystems = systems.filter(system => !promotionSystemIds.includes(system.systemId));

  const generateDraft = async () => {
    const draft = await onGenerateDraft(promotionSourceIds);
    if (draft) {
      setMemoryType(draft.memoryType);
      setTitle(draft.title);
      setSummary(draft.summary);
      setConfidence(draft.confidence);
    }
  };

  const normalSystemReview = () => {
    const selected = systems.filter(system => systemIds.includes(system.systemId));
    const available = systems.filter(system => !systemIds.includes(system.systemId));
    return <div className="field"><span>Confirm related systems</span><div className="evidence-system-manager"><div className="evidence-selected-systems"><span className="evidence-system-heading">Selected systems</span>{selected.length ? <ul>{selected.map(system => <li key={system.systemId}><span>{system.name}</span><button type="button" className="evidence-remove-system" disabled={loading || !ingestReady} onClick={() => setSystemIds(current => current.filter(item => item !== system.systemId))}>Remove</button></li>)}</ul> : <p>No systems selected yet.</p>}</div><label className="evidence-add-system"><span className="evidence-system-heading">Add another system</span><select value="" disabled={loading || !ingestReady || !available.length} onChange={event => event.target.value && setSystemIds(current => [...current, event.target.value])}><option value="">{available.length ? "Choose a system…" : "All systems are selected"}</option>{available.map(system => <option key={system.systemId} value={system.systemId}>{system.name}</option>)}</select></label></div></div>;
  };

  const promotionSystemReview = <div className="field"><span>Subject systems for this memory</span><div className="evidence-system-manager"><div className="evidence-selected-systems"><span className="evidence-system-heading">Selected systems</span>{selectedPromotionSystems.length ? <ul>{selectedPromotionSystems.map(system => <li key={system.systemId}><span>{system.name}</span><button type="button" className="evidence-remove-system" disabled={loading} onClick={() => setPromotionSystemIds(current => current.filter(item => item !== system.systemId))}>Remove</button></li>)}</ul> : <p>Select at least one system before promoting this memory.</p>}</div><label className="evidence-add-system"><span className="evidence-system-heading">Add a subject system</span><select value="" disabled={loading || !availablePromotionSystems.length} onChange={event => event.target.value && setPromotionSystemIds(current => [...current, event.target.value])}><option value="">{availablePromotionSystems.length ? "Choose a system…" : "All systems are selected"}</option>{availablePromotionSystems.map(system => <option key={system.systemId} value={system.systemId}>{system.name}</option>)}</select></label></div></div>;

  const promotionSourceReview = childSources.length ? <div className="field"><span>Evidence sources included in memory draft</span><div className="evidence-selected-systems"><ul>{childSources.map(source => { const confirmedSystemIds = stringIds(source.systemIds); return <li key={source.sourceId}><label><input type="checkbox" checked={promotionSourceIds.includes(source.sourceId)} disabled={loading} onChange={event => setPromotionSourceIds(current => event.target.checked ? [...current, source.sourceId] : current.filter(id => id !== source.sourceId))} /> {source.category.replace("_", " ")}</label><small>{confirmedSystemIds.length ? `${confirmedSystemIds.length} confirmed system${confirmedSystemIds.length === 1 ? "" : "s"}` : "No confirmed systems"}</small></li>; })}</ul></div></div> : null;

  const sectionReview = preview?.mixed ? <div className="evidence-section-review"><h3>Review document sections</h3><p>Review the compact excerpt, then confirm each section's category and related systems before creating one or more evidence sources.</p>{sections.map(section => {
    const selected = systems.filter(system => section.systemIds.includes(system.systemId));
    const available = systems.filter(system => !section.systemIds.includes(system.systemId));
    const classification = section.classificationStatus === "unavailable"
      ? <small className="evidence-classification-unavailable">{section.reason}</small>
      : <small>{section.reason || "AI category suggestion"}{typeof section.confidence === "number" ? ` — ${Math.round(section.confidence * 100)}% confidence` : ""}</small>;
    return <article className="evidence-section-card" key={section.sectionId}><label><input type="checkbox" checked={section.included} disabled={loading || !ingestReady} onChange={event => updateSection(section.sectionId, { included: event.target.checked })} /> Include</label><strong>{section.title}</strong>{classification}{section.preview ? <details className="evidence-section-preview"><summary>Extracted preview</summary><p>{section.preview}</p></details> : null}<label className="field"><span>Category</span><select value={section.category} disabled={loading || !ingestReady || !section.included} onChange={event => updateSection(section.sectionId, { category: event.target.value })}><option value="incident_report">Incident report</option><option value="system_profile">System profile</option></select></label><label className="field"><span>Related systems</span><select value="" disabled={loading || !ingestReady || !section.included || !available.length} onChange={event => event.target.value && updateSection(section.sectionId, { systemIds: [...section.systemIds, event.target.value] })}><option value="">Add a system…</option>{available.map(system => <option key={system.systemId} value={system.systemId}>{system.name}</option>)}</select></label>{selected.length ? <ul>{selected.map(system => <li key={system.systemId}>{system.name} <button type="button" disabled={loading || !ingestReady} onClick={() => updateSection(section.sectionId, { systemIds: section.systemIds.filter(id => id !== system.systemId) })}>Remove</button></li>)}</ul> : <small>No related systems selected.</small>}</article>;
  })}</div> : normalSystemReview();

  return <section className="control-deck import-deck evidence-import"><div className="controls-heading"><h2>Import evidence</h2><p>Upload reports or telemetry, confirm related systems, then optionally promote useful findings to long-term memory.</p></div><div className="controls import-form"><label className="field field-search"><span>Evidence file</span><input type="file" accept={ACCEPTED} onChange={event => setFile(event.target.files?.[0] || null)} /><small className="field-hint">AI identifies source types and separates mixed DOCX sections for review. {file?.name || "No file selected."}</small></label><button type="button" className="secondary-button" disabled={!file || loading} onClick={() => file && onPreview(file)}>{actionLabel("preview", "Preview evidence", "Preparing preview…")}</button></div>{preview ? <div className="import-preview"><div className="import-summary">{preview.reused ? "Existing source reused" : "Draft source"}: {preview.sourceId}. Identified as {preview.mixed ? "mixed document" : preview.category?.replace("_", " ") || "unknown"}{!preview.mixed && preview.classification?.confidence != null ? ` (${Math.round(preview.classification.confidence * 100)}% confidence)` : ""}.</div><div className="evidence-review-grid"><div className="evidence-ingestion-review">{sectionReview}<button type="button" className="primary-button evidence-confirm-button" disabled={loading || !ingestReady || (preview.mixed && !mixedReady)} onClick={() => onConfirm(preview.sourceId, systemIds, preview.mixed ? sections.map(section => ({ sectionId: section.sectionId, category: section.category, systemIds: section.systemIds, included: section.included })) : [])}>{ingestReady ? actionLabel("confirm", preview.mixed ? "Confirm sections and ingest" : "Confirm and ingest", "Queueing ingestion…") : preview.status === "active" ? "Evidence ingested" : preview.status === "failed" ? "Ingestion failed" : "Ingestion in progress"}</button>{ingestionStatus ? <div className="form-status" role="status">{ingestionStatus}</div> : null}{ingestionError ? <div className="error" role="alert">{ingestionError}</div> : null}</div><div className="evidence-promotion">{promotionSourceReview}{promotionSystemReview}<h3>Promote selected evidence to long-term memory</h3><p>Generate one draft from every selected evidence source, review it, and edit it before promotion.</p><button type="button" className="secondary-button" disabled={loading || !canGenerateDraft} onClick={generateDraft}>{actionLabel("draft", "Generate AI draft", "Generating draft…")}</button><label className="field"><span>Memory type</span><select value={memoryType} onChange={event => setMemoryType(event.target.value)}><option value="investigation_summary">Investigation summary</option><option value="resolution_note">Resolution note</option><option value="failure_pattern">Failure pattern</option></select></label><label className="field"><span>Title</span><input value={title} onChange={event => setTitle(event.target.value)} /></label><label className="field"><span>Summary</span><textarea value={summary} onChange={event => setSummary(event.target.value)} /></label>{summaryStatus ? <div className="form-status" role="status">{summaryStatus}</div> : null}{summaryError ? <div className="error" role="alert">{summaryError}</div> : null}{confidence != null ? <p className="evidence-confidence">AI evidence confidence: {Math.round(confidence * 100)}% {confidence < 0.75 ? "— below the 75% promotion threshold." : "— meets the promotion threshold."}</p> : null}<button type="button" className="secondary-button" disabled={loading || !canPromote || !promotionSystemIds.length || !title.trim() || !summary.trim() || confidence == null || confidence < 0.75} onClick={() => onPromote(promotionSourceIds, memoryType, title, summary, confidence, promotionSystemIds, promotionSourceIds.map(sourceId => ({ type: "evidence_source", sourceId })))}>{actionLabel("promote", "Promote to memory", "Promoting…")}</button></div></div></div> : null}</section>;
}
