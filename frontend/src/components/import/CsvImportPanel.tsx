/**
 * Defines React UI components for csv import panel.
 */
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
  onClearImport,
  importLoading,
  importStatus,
  importError,
  importResult
}) {
  const fileInputRef = useRef(null);

  /**
   * Handles clear import.
   */
  function handleClearImport() {
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }

    onClearImport();
  }

  /**
   * Provides return.
   */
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
          placeholder={"source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,protocol,interaction_type,impact,propagate,reason\nAUTH_WEB,Auth Web Portal,Internal,web,frontend,auth,,,,,,\nAUTH_APP,Auth Application,Internal,app,service,auth,ORDER_APP,https,sync_api_call,critical,true,Order app depends on auth app for login and session validation\nAUTH_DB,Auth Database,Internal,database,postgres,auth,AUTH_APP,jdbc,database_dependency,critical,true,Auth app requires auth database for user sessions and credentials"}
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

      <ImportPreview importResult={importResult} onUpdateImportRow={onUpdateImportRow} />
    </section>
  );
}
