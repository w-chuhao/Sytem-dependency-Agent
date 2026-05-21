import { useRef } from "react";

/**
 * Converts a row's persistence and validation state into display metadata.
 */
function getImportRowStatus(row) {
  if (row?.persisted) {
    return {
      label: "Imported",
      className: "imported"
    };
  }

  if (row?.issues?.length) {
    return {
      label: "Needs edits",
      className: "invalid"
    };
  }

  return {
    label: "Ready",
    className: "valid"
  };
}

/**
 * Renders the success, validation issue, or ready-state message for one preview row.
 */
function renderRowOutcome(row, imported, hasIssues) {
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
 * Renders one editable import preview card, including row metadata and field editors.
 */
function renderRowPreview(row, onUpdateImportRow) {
  const mapped = row?.mapped || {};
  const imported = Boolean(row?.persisted);
  const hasIssues = Boolean(row?.issues?.length);
  const status = getImportRowStatus(row);
  const summary = [
    mapped.sourceSystemId || "-",
    "->",
    mapped.targetSystemId || "-",
    `(${mapped.protocol || "AFFECTS"})`
  ].join(" ");

  return (
    <div className={`import-row-card ${status.className}`} key={row.rowNumber}>
      <div className="import-row-head">
        <div>
          <strong>Row {row.rowNumber}</strong>
          <span className={`import-row-badge ${status.className}`}>{status.label}</span>
        </div>
        <span>{summary}</span>
      </div>
      <div className="import-row-meta">
        <span>Action: {mapped.action || "skip"}</span>
        <span>Confidence: {typeof mapped.confidence === "number" ? mapped.confidence.toFixed(2) : "0.00"}</span>
        <span>Propagate: {mapped.propagate ? "true" : "false"}</span>
      </div>
      {renderRowOutcome(row, imported, hasIssues)}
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

/**
 * Renders the CSV upload, preview, edit, apply, and clear controls for dependency imports.
 */
export function CsvImportPanel({
  csvText,
  setCsvText,
  importFilename,
  onFileChange,
  onPreviewImport,
  onApplyImport,
  onApplyEditedImport,
  onUpdateImportRow,
  onClearImport,
  importLoading,
  importStatus,
  importError,
  importResult
}) {
  const fileInputRef = useRef(null);
  const importRows = Array.isArray(importResult?.rows) ? importResult.rows : [];
  const previewRows = importRows.slice(0, 6);
  const rowsWithErrors = importRows.filter(row => row.issues?.length).length;
  const hiddenRowCount = importRows.length - previewRows.length;

  /**
   * Clears the native file input before delegating import-state cleanup.
   */
  function handleClearImport() {
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }

    onClearImport();
  }

  return (
    <section className="control-deck import-deck">
      <div className="controls-heading">
        <h2>Import CSV</h2>
        <p>Upload dependency rows, preview the mapping, then apply the import when the result looks correct.</p>
      </div>

      <div className="controls import-form">
        <label className="field field-search">
          <span>CSV file</span>
          <input ref={fileInputRef} type="file" accept=".csv,text/csv" onChange={onFileChange} />
          <small className="field-hint">{importFilename || "No file loaded yet."}</small>
        </label>
      </div>

      <label className="field import-textarea-field">
        <span>CSV content</span>
        <textarea
          className="import-textarea"
          value={csvText}
          onChange={event => setCsvText(event.target.value)}
          placeholder={"source_system_id,target_system_id,protocol\nSYSTEM_A,SYSTEM_B,HTTP"}
          rows={8}
        />
      </label>

      <div className="import-actions">
        <button
          type="button"
          className="secondary-button"
          onClick={onPreviewImport}
          disabled={importLoading || !csvText.trim()}
        >
          {importLoading ? "Working..." : "Preview import"}
        </button>
        <button
          type="button"
          className="primary-button"
          onClick={onApplyImport}
          disabled={importLoading || !csvText.trim()}
        >
          {importLoading ? "Working..." : "Apply import"}
        </button>
        <button
          type="button"
          className="secondary-button"
          onClick={onApplyEditedImport}
          disabled={importLoading || !importResult?.rows?.length}
        >
          {importLoading ? "Working..." : "Apply edited rows"}
        </button>
        <button
          type="button"
          className="secondary-button danger-button"
          onClick={handleClearImport}
          disabled={importLoading || (!csvText.trim() && !importFilename && !importResult)}
        >
          Remove file
        </button>
      </div>

      {importStatus ? <div className="form-status">{importStatus}</div> : null}
      {importError ? <div className="error">{importError}</div> : null}

      {importResult ? (
        <div className="import-preview">
          <div className="import-summary">
            <span><strong>{importResult.mode}</strong> mode</span>
            <span><strong>{importResult.parsedRowCount}</strong> rows parsed</span>
            <span><strong>{importResult.importedCount}</strong> rows imported</span>
            <span><strong>{importResult.skippedCount}</strong> rows skipped</span>
            <span><strong>{rowsWithErrors}</strong> rows with errors</span>
          </div>
          <div className="import-row-grid">
            {previewRows.map(row => renderRowPreview(row, onUpdateImportRow))}
          </div>
          {hiddenRowCount > 0 ? (
            <div className="form-status">
              Showing {previewRows.length} of {importRows.length} rows.
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
