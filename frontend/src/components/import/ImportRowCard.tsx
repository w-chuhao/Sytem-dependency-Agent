import { getImportRowStatus, getImportRowSummary } from "./importRowViewModel.js";

const TYPE_OPTIONS = ["Internal", "External"];

function TextField({ label, field, mapped, rowNumber, onUpdateImportRow }) {
  return (
    <label className="field">
      <span>{label}</span>
      <input value={mapped[field] || ""} onChange={event => onUpdateImportRow(rowNumber, field, event.target.value)} />
    </label>
  );
}

function TypeField({ label, field, mapped, rowNumber, onUpdateImportRow, optional = false }) {
  return (
    <label className="field field-compact">
      <span>{label}</span>
      <select value={mapped[field] || ""} onChange={event => onUpdateImportRow(rowNumber, field, event.target.value)}>
        {optional ? <option value="">Use existing type</option> : null}
        {TYPE_OPTIONS.map(option => <option key={option} value={option}>{option}</option>)}
      </select>
    </label>
  );
}

function ResolutionDetails({ resolution }) {
  if (!resolution || resolution.status === "not_applicable") return null;
  const candidates = Array.isArray(resolution.candidates) ? resolution.candidates : [];
  return (
    <div className="form-status">
      Target resolution: <strong>{resolution.status}</strong>
      {resolution.resolvedNodeName ? ` — ${resolution.resolvedNodeName} (${resolution.resolvedSystemId})` : ""}
      {resolution.matchReason ? ` — ${resolution.matchReason}` : ""}
      {candidates.length ? ` — candidates: ${candidates.map(candidate => candidate.name).join(", ")}` : ""}
    </div>
  );
}

export function ImportRowCard({ row, onUpdateImportRow, onSelectSourceSystem, sourceSystems }) {
  const mapped = row?.mapped || {};
  const status = getImportRowStatus(row);
  const hasTarget = Boolean(mapped.targetNodeName);
  return (
    <div className={`import-row-card ${status.className}`}>
      <div className="import-row-head">
        <div><strong>Row {row.rowNumber}</strong><span className={`import-row-badge ${status.className}`}>{status.label}</span></div>
        <span>{getImportRowSummary(mapped)}</span>
      </div>
      {row.persisted ? <div className="import-success">Imported using stable ID {mapped.sourceSystemId}.</div> : null}
      {row.issues?.length ? <div className="import-issue-block"><strong>What is wrong</strong><ul className="import-issues">{row.issues.map(issue => <li key={issue}>{issue}</li>)}</ul></div> : null}
      {row.warnings?.length ? <div className="form-status">{row.warnings.join(" ")}</div> : null}
      <ResolutionDetails resolution={mapped.targetResolution} />
      <div className="import-row-editor">
        <label className="field">
          <span>Existing source system</span>
          <select value={mapped.sourceSystemId || ""} onChange={event => onSelectSourceSystem(row.rowNumber, event.target.value)}>
            <option value="">Create or edit a source below</option>
            {(sourceSystems || []).map(system => (
              <option key={system.systemId} value={system.systemId}>{system.name} — {system.systemId}</option>
            ))}
          </select>
        </label>
        <TextField label="Source node name" field="sourceNodeName" mapped={mapped} rowNumber={row.rowNumber} onUpdateImportRow={onUpdateImportRow} />
        <TypeField label="Source node type" field="sourceNodeType" mapped={mapped} rowNumber={row.rowNumber} onUpdateImportRow={onUpdateImportRow} />
        <TextField label="Target node name" field="targetNodeName" mapped={mapped} rowNumber={row.rowNumber} onUpdateImportRow={onUpdateImportRow} />
        {hasTarget ? <>
          <TypeField label="Target node type" field="targetNodeType" mapped={mapped} rowNumber={row.rowNumber} onUpdateImportRow={onUpdateImportRow} optional />
          <TextField label="Communication protocol" field="protocol" mapped={mapped} rowNumber={row.rowNumber} onUpdateImportRow={onUpdateImportRow} />
          <label className="field field-compact"><span>Propagate</span><select value={String(mapped.propagate)} onChange={event => onUpdateImportRow(row.rowNumber, "propagate", event.target.value === "true")}><option value="true">true</option><option value="false">false</option></select></label>
        </> : null}
      </div>
    </div>
  );
}
