import { useRef } from "react";
import { ImportPreview } from "./ImportPreview.js";

/**
 * Renders the CSV upload, text input, import actions, and feedback shell.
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
  onSelectSourceSystem,
  sourceSystems,
  onClearImport,
  importLoading,
  importStatus,
  importError,
  importResult
}) {
  const fileInputRef = useRef(null);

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
          placeholder={"source_system_id,source_node_name,source_node_type,target_node_name,target_node_type,protocol,propagate\n,payment Application,Internal,Payment Web Portal,Internal,HTTPS,true\n,payment Database,Internal,Payment Application,,PostgreSQL,true"}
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

      <ImportPreview importResult={importResult} onUpdateImportRow={onUpdateImportRow} onSelectSourceSystem={onSelectSourceSystem} sourceSystems={sourceSystems} />
    </section>
  );
}
