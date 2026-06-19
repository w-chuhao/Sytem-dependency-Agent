import { getImportRowStatus, getImportRowSummary } from "./importRowViewModel.js";

function ImportRowOutcome({ row, imported, hasIssues }) {
  if (imported) {
    return (
      <div className="import-success">
        Added {row.persisted.sourceSystemId} {"->"} {row.persisted.targetSystemId} using {row.persisted.protocol}.
      </div>
    );
  }

  if (hasIssues) {
    return (
      <div className="import-issue-block">
        <strong>What is wrong</strong>
        <ul className="import-issues">
          {row.issues.map(issue => (
            <li key={issue}>{issue}</li>
          ))}
        </ul>
      </div>
    );
  }

  return <div className="import-success">No validation issues. This row is ready to add.</div>;
}

/**
 * Renders one editable import preview row.
 */
export function ImportRowCard({ row, onUpdateImportRow }) {
  const mapped = row?.mapped || {};
  const imported = Boolean(row?.persisted);
  const hasIssues = Boolean(row?.issues?.length);
  const status = getImportRowStatus(row);

  return (
    <div className={`import-row-card ${status.className}`}>
      <div className="import-row-head">
        <div>
          <strong>Row {row.rowNumber}</strong>
          <span className={`import-row-badge ${status.className}`}>{status.label}</span>
        </div>
        <span>{getImportRowSummary(mapped)}</span>
      </div>
      <div className="import-row-meta">
        <span>Action: {mapped.action || "skip"}</span>
        <span>Confidence: {typeof mapped.confidence === "number" ? mapped.confidence.toFixed(2) : "0.00"}</span>
        <span>Propagate: {mapped.propagate ? "true" : "false"}</span>
      </div>
      <ImportRowOutcome row={row} imported={imported} hasIssues={hasIssues} />
      <div className="import-row-editor">
        <label className="field">
          <span>Source</span>
          <input
            type="text"
            value={mapped.sourceSystemId || ""}
            onChange={event => onUpdateImportRow(row.rowNumber, "sourceSystemId", event.target.value)}
          />
        </label>
        <label className="field">
          <span>Target</span>
          <input
            type="text"
            value={mapped.targetSystemId || ""}
            onChange={event => onUpdateImportRow(row.rowNumber, "targetSystemId", event.target.value)}
          />
        </label>
        <label className="field field-compact">
          <span>Source type</span>
          <select
            value={mapped.sourceSystemType || ""}
            onChange={event => onUpdateImportRow(row.rowNumber, "sourceSystemType", event.target.value)}
          >
            <option value="">Unset</option>
            <option value="Internal">Internal</option>
            <option value="External">External</option>
          </select>
        </label>
        <label className="field field-compact">
          <span>Protocol</span>
          <input
            type="text"
            value={mapped.protocol || ""}
            onChange={event => onUpdateImportRow(row.rowNumber, "protocol", event.target.value)}
          />
        </label>
        <label className="field field-compact">
          <span>Propagate</span>
          <select
            value={String(mapped.propagate)}
            onChange={event => onUpdateImportRow(row.rowNumber, "propagate", event.target.value === "true")}
          >
            <option value="true">true</option>
            <option value="false">false</option>
          </select>
        </label>
      </div>
    </div>
  );
}
