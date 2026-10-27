import { useState } from "react";
import type { CsvImportResult } from "../../graph/types.js";
import { ImportRowCard } from "./ImportRowCard.js";
import { getImportPreviewPage } from "./importPreviewPagination.js";
import "../../styles/import-preview.css";

/**
 * Renders import summary metrics and editable preview rows.
 */
export function ImportPreview(props) {
  return props.importResult ? <PaginatedImportPreview {...props} /> : null;
}

function PaginatedImportPreview({ importResult, onUpdateImportRow, onSelectSourceSystem, sourceSystems }) {
  const [page, setPage] = useState(0);
  const importRows: CsvImportResult["rows"] = Array.isArray(importResult?.rows) ? importResult.rows : [];
  const { rows: previewRows, currentPage, pageCount, start, end, pageNumbers } = getImportPreviewPage(importRows, page);
  const rowsWithErrors = importRows.filter(row => row.issues?.length).length;

  return (
    <div className="import-preview">
      <div className="import-summary">
        <span><strong>{importResult.mode}</strong> mode</span>
        <span><strong>{importResult.parsedRowCount}</strong> rows parsed</span>
        <span><strong>{importResult.importedCount}</strong> rows imported</span>
        <span><strong>{importResult.skippedCount}</strong> rows skipped</span>
        <span><strong>{rowsWithErrors}</strong> rows with errors</span>
      </div>
      <div className="import-preview-heading">
        <strong>Import preview</strong><span>5 per page</span>
      </div>
      <div className="form-status">Issue rows appear first. Original CSV row numbers are preserved.</div>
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
      <div className="import-preview-pagination">
        <span role="status">Showing {start}–{end} of {importRows.length} rows · Page {currentPage + 1} of {pageCount}</span>
        <nav aria-label="Import preview pages">
          <button type="button" className="secondary-button" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>Previous</button>
          {pageNumbers.map(number => (
            <button
              key={number}
              type="button"
              className={number === currentPage ? "primary-button" : "secondary-button"}
              aria-label={`Page ${number + 1}`}
              aria-current={number === currentPage ? "page" : undefined}
              onClick={() => setPage(number)}
            >
              {number + 1}
            </button>
          ))}
          <button type="button" className="primary-button" disabled={currentPage === pageCount - 1} onClick={() => setPage(currentPage + 1)}>Next</button>
        </nav>
      </div>
    </div>
  );
}
