import { Link } from "react-router-dom";
import { CsvImportPanel } from "./import/CsvImportPanel.js";
import { EvidenceImportPanel } from "./import/EvidenceImportPanel.js";

/**
 * Renders the dedicated import workflow without mixing it into graph exploration.
 */
export function ImportWorkspace({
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
  importResult,
  evidenceProps
}) {
  return (
    <main className="import-workspace">
      <section className="workflow-strip">
        <div>
          <span>1</span>
          <strong>Load</strong>
          <p>Upload or paste dependency rows.</p>
        </div>
        <div>
          <span>2</span>
          <strong>Preview</strong>
          <p>Review mappings before writing.</p>
        </div>
        <div>
          <span>3</span>
          <strong>Apply</strong>
          <p>Persist validated relationships.</p>
        </div>
        <Link className="secondary-button" to="/graph">Back to graph</Link>
      </section>

      <CsvImportPanel
        csvText={csvText}
        setCsvText={setCsvText}
        importFilename={importFilename}
        onFileChange={onFileChange}
        onPreviewImport={onPreviewImport}
        onApplyImport={onApplyImport}
        onApplyEditedImport={onApplyEditedImport}
        onUpdateImportRow={onUpdateImportRow}
        onSelectSourceSystem={onSelectSourceSystem}
        sourceSystems={sourceSystems}
        onClearImport={onClearImport}
        importLoading={importLoading}
        importStatus={importStatus}
        importError={importError}
        importResult={importResult}
      />
      <EvidenceImportPanel {...evidenceProps} systems={sourceSystems} />
    </main>
  );
}
