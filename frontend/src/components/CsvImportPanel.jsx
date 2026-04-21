function renderRowPreview(row) {
  const mapped = row?.mapped || {};
  const summary = [
    mapped.sourceSystemId || "-",
    "->",
    mapped.targetSystemId || "-",
    `(${mapped.protocol || "AFFECTS"})`
  ].join(" ");

  return (
    <div className="import-row-card" key={row.rowNumber}>
      <div className="import-row-head">
        <strong>Row {row.rowNumber}</strong>
        <span>{summary}</span>
      </div>
      <div className="import-row-meta">
        <span>Action: {mapped.action || "skip"}</span>
        <span>Confidence: {typeof mapped.confidence === "number" ? mapped.confidence.toFixed(2) : "0.00"}</span>
        <span>Propagate: {mapped.propagate ? "true" : "false"}</span>
      </div>
      {row.issues?.length ? (
        <ul className="import-issues">
          {row.issues.map(issue => (
            <li key={issue}>{issue}</li>
          ))}
        </ul>
      ) : (
        <div className="form-status">No validation issues.</div>
      )}
    </div>
  );
}

export function CsvImportPanel({
  csvText,
  setCsvText,
  importFilename,
  onFileChange,
  useAiForImport,
  setUseAiForImport,
  onPreviewImport,
  onApplyImport,
  importLoading,
  importStatus,
  importError,
  importResult
}) {
  const previewRows = Array.isArray(importResult?.rows) ? importResult.rows.slice(0, 6) : [];

  return (
    <section className="control-deck import-deck">
      <div className="controls-heading">
        <h2>Import CSV</h2>
        <p>Upload dependency rows, preview the mapping, then apply the import when the result looks correct.</p>
      </div>

      <div className="controls import-form">
        <label className="field field-search">
          <span>CSV file</span>
          <input type="file" accept=".csv,text/csv" onChange={onFileChange} />
          <small className="field-hint">{importFilename || "No file loaded yet."}</small>
        </label>

        <label className="checkbox-field">
          <input
            type="checkbox"
            checked={useAiForImport}
            onChange={event => setUseAiForImport(event.target.checked)}
          />
          <span>Use Gemini row mapping</span>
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
          </div>
          <div className="import-row-grid">
            {previewRows.map(renderRowPreview)}
          </div>
          {importResult.rows?.length > previewRows.length ? (
            <div className="form-status">
              Showing {previewRows.length} of {importResult.rows.length} rows.
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
