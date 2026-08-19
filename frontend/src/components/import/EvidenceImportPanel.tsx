import { useEffect, useState } from "react";

const ACCEPTED = {
  incident_report: ".pdf,.docx,.txt",
  event: ".csv,.json",
  metric: ".csv,.json"
};

/** Uploads evidence, confirms system associations, and optionally promotes it. */
export function EvidenceImportPanel({ onPreview, onConfirm, onGenerateDraft, onPromote, systems, loading, status, error, preview }) {
  const [category, setCategory] = useState("incident_report");
  const [file, setFile] = useState<File | null>(null);
  const [systemIds, setSystemIds] = useState<string[]>([]);
  const [memoryType, setMemoryType] = useState("investigation_summary");
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  useEffect(() => {
    if (preview?.candidateSystemIds) setSystemIds(preview.candidateSystemIds);
  }, [preview?.sourceId]);
  const selectedSystems = systems.filter(system => systemIds.includes(system.systemId));
  const availableSystems = systems.filter(system => !systemIds.includes(system.systemId));
  const addSystem = id => { if (id) setSystemIds(current => [...current, id]); };
  const removeSystem = id => setSystemIds(current => current.filter(item => item !== id));
  const generateDraft = async () => {
    const draft = await onGenerateDraft(preview.sourceId);
    if (!draft) return;
    setMemoryType(draft.memoryType);
    setTitle(draft.title);
    setSummary(draft.summary);
  };

  return <section className="control-deck import-deck evidence-import">
    <div className="controls-heading"><h2>Import evidence</h2><p>Upload reports or telemetry, confirm related systems, then optionally promote useful findings to long-term memory.</p></div>
    <div className="controls import-form">
      <label className="field"><span>Source type</span><select value={category} onChange={event => setCategory(event.target.value)}><option value="incident_report">Incident report</option><option value="event">Event data</option><option value="metric">Metric data</option></select></label>
      <label className="field field-search"><span>Evidence file</span><input type="file" accept={ACCEPTED[category]} onChange={event => setFile(event.target.files?.[0] || null)} /><small className="field-hint">{file?.name || "No file selected."}</small></label>
      <button type="button" className="secondary-button" disabled={!file || loading} onClick={() => file && onPreview(category, file)}>Preview evidence</button>
    </div>
    {preview ? <div className="import-preview">
      <div className="import-summary">Draft source: {preview.sourceId}. {preview.preview?.recordCount ?? preview.preview?.textCharacters ?? 0} extracted item(s).</div>
      <div className="evidence-review-grid"><div className="field"><span>Confirm related systems</span><div className="evidence-system-manager"><div className="evidence-selected-systems"><span className="evidence-system-heading">Selected systems</span>{selectedSystems.length ? <ul>{selectedSystems.map(system => <li key={system.systemId}><span>{system.name}</span><button type="button" className="evidence-remove-system" disabled={loading} onClick={() => removeSystem(system.systemId)}>Remove</button></li>)}</ul> : <p>No systems selected yet.</p>}</div><label className="evidence-add-system"><span className="evidence-system-heading">Add another system</span><select value="" disabled={loading || !availableSystems.length} onChange={event => addSystem(event.target.value)}><option value="">{availableSystems.length ? "Choose a system…" : "All systems are selected"}</option>{availableSystems.map(system => <option key={system.systemId} value={system.systemId}>{system.name}</option>)}</select><small>Select a system to add it to this evidence source.</small></label></div></div><div className="evidence-promotion"><h3>Promote selected evidence to long-term memory</h3><p>Generate a draft, review it, and edit it before promotion.</p><button type="button" className="secondary-button" disabled={loading} onClick={generateDraft}>Generate AI draft</button><label className="field"><span>Memory type</span><select value={memoryType} onChange={event => setMemoryType(event.target.value)}><option value="investigation_summary">Investigation summary</option><option value="resolution_note">Resolution note</option><option value="failure_pattern">Failure pattern</option></select></label><label className="field"><span>Title</span><input value={title} onChange={event => setTitle(event.target.value)} /></label><label className="field"><span>Summary</span><textarea value={summary} onChange={event => setSummary(event.target.value)} /></label><button type="button" className="secondary-button" disabled={loading || !title.trim() || !summary.trim()} onClick={() => onPromote(preview.sourceId, memoryType, title, summary, [{ type: "evidence_source", sourceId: preview.sourceId }])}>Promote to memory</button></div></div>
      <button type="button" className="primary-button evidence-confirm-button" disabled={loading} onClick={() => onConfirm(preview.sourceId, systemIds)}>Confirm and ingest</button>
    </div> : null}
    {status ? <div className="form-status">{status}</div> : null}{error ? <div className="error">{error}</div> : null}
  </section>;
}
