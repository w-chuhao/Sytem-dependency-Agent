import { ImportRowCard } from "./ImportRowCard.js";

/**
 * Renders import summary metrics and editable preview rows.
 */
export function ImportPreview({ importResult, onUpdateImportRow, onSelectSourceSystem, sourceSystems }) {
  if (!importResult) {
    return null;
  }

  const importRows = Array.isArray(importResult?.rows) ? importResult.rows : [];
  const previewRows = importRows.slice(0, 6);
  const rowsWithErrors = importRows.filter(row => row.issues?.length).length;
  const hiddenRowCount = importRows.length - previewRows.length;

  return (
    <div className="import-preview">
      <div className="import-summary">
        <span><strong>{importResult.mode}</strong> mode</span>
        <span><strong>{importResult.parsedRowCount}</strong> rows parsed</span>
        <span><strong>{importResult.importedCount}</strong> rows imported</span>
        <span><strong>{importResult.skippedCount}</strong> rows skipped</span>
        <span><strong>{rowsWithErrors}</strong> rows with errors</span>
      </div>
      <div className="import-row-grid">
        {previewRows.map(row => (
          <ImportRowCard
            key={row.rowNumber}
            row={row}
            onUpdateImportRow={onUpdateImportRow}
            onSelectSourceSystem={onSelectSourceSystem}
            sourceSystems={sourceSystems}
          />
        ))}
      </div>
      {hiddenRowCount > 0 ? (
        <div className="form-status">
          Showing {previewRows.length} of {importRows.length} rows.
        </div>
      ) : null}
    </div>
  );
}
