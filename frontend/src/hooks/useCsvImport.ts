/**
 * Defines React hooks for use csv import.
 */
import { useCallback, useState } from "react";
import { importDependenciesCsv } from "../api/graphApi.js";
import type { CsvImportResult } from "../graph/types.js";
import { buildCsvFromImportRows } from "../utils/csvImportRows.js";

/**
 * Provides count rows with issues.
 */
function countRowsWithIssues(rows: CsvImportResult["rows"]) {
  return rows.filter(row => row.issues?.length).length;
}

/**
 * Builds csv import status.
 */
function buildCsvImportStatus(data: CsvImportResult, apply: boolean) {
  if (data.hasValidationErrors) {
    const issueCount = countRowsWithIssues(data.rows);
    return `Validation found issues in ${issueCount} row(s). Fix them before applying.`;
  }

  if (apply) {
    return `Imported ${data.importedCount} row(s); ${data.skippedCount} skipped.`;
  }

  return `Previewed ${data.parsedRowCount} row(s).`;
}

/**
 * Builds edited csv import status.
 */
function buildEditedCsvImportStatus(data: CsvImportResult) {
  if (data.hasValidationErrors) {
    const issueCount = countRowsWithIssues(data.rows);
    return `Validation found issues in ${issueCount} row(s). Fix them before applying.`;
  }

  return `Imported ${data.importedCount} edited row(s); ${data.skippedCount} skipped.`;
}

/**
 * Owns CSV file loading, preview/apply requests, row edits, and import feedback.
 */
export function useCsvImport({ refreshAll }: { refreshAll?: () => Promise<void> } = {}) {
  const [csvText, setCsvText] = useState("");
  const [importFilename, setImportFilename] = useState("");
  const [importLoading, setImportLoading] = useState(false);
  const [importStatus, setImportStatus] = useState("");
  const [importError, setImportError] = useState("");
  const [importResult, setImportResult] = useState<CsvImportResult | null>(null);

  /**
   * Handles csv file change.
   */
  const handleCsvFileChange = useCallback(async event => {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }

    setImportFilename(file.name);
    setImportError("");

    try {
      const text = await file.text();
      setCsvText(text);
      setImportResult(null);
      setImportStatus(`Loaded ${file.name}.`);
    } catch {
      setImportError("Failed to read the selected CSV file.");
    }
  }, []);

  /**
   * Handles csv text change.
   */
  const handleCsvTextChange = useCallback(value => {
    setCsvText(value);
    setImportResult(null);
    setImportError("");
    setImportStatus("");
  }, []);

  /**
   * Provides submit csv import.
   */
  const submitCsvImport = useCallback(
    async (csvTextToImport, apply, buildStatusMessage) => {
      setImportLoading(true);
      setImportError("");
      setImportStatus("");

      try {
        const data = await importDependenciesCsv({
          csvText: csvTextToImport,
          filename: importFilename,
          apply
        });

        setImportResult(data);
        setImportStatus(buildStatusMessage(data));

        if (apply && data.importedCount > 0) {
          await refreshAll?.();
        }
      } catch (error) {
        setImportError(error.message);
      } finally {
        setImportLoading(false);
      }
    },
    [importFilename, refreshAll]
  );

  /**
   * Provides run csv import.
   */
  const runCsvImport = useCallback(
    async apply => {
      const trimmedCsv = csvText.trim();
      if (!trimmedCsv) {
        setImportError("Paste CSV content or load a CSV file first.");
        return;
      }

      await submitCsvImport(trimmedCsv, apply, data => buildCsvImportStatus(data, apply));
    },
    [csvText, submitCsvImport]
  );

  /**
   * Handles preview import.
   */
  const handlePreviewImport = useCallback(async () => {
    await runCsvImport(false);
  }, [runCsvImport]);

  /**
   * Handles apply import.
   */
  const handleApplyImport = useCallback(async () => {
    await runCsvImport(true);
  }, [runCsvImport]);

  /**
   * Handles update import row.
   */
  const handleUpdateImportRow = useCallback((rowNumber, field, value) => {
    setImportResult(current => {
      if (!current?.rows) {
        return current;
      }

      const rows = current.rows.map(row =>
        row.rowNumber === rowNumber
          ? {
              ...row,
              mapped: {
                ...row.mapped,
                [field]: value
              }
            }
          : row
      );

      return {
        ...current,
        rows,
        editableCsv: buildCsvFromImportRows(rows)
      };
    });
  }, []);

  /**
   * Handles apply edited import.
   */
  const handleApplyEditedImport = useCallback(async () => {
    if (!importResult?.rows?.length) {
      setImportError("Preview a CSV file before applying edited rows.");
      return;
    }

    const editedCsv = buildCsvFromImportRows(importResult.rows);
    setCsvText(editedCsv);
    await submitCsvImport(editedCsv, true, buildEditedCsvImportStatus);
  }, [importResult, submitCsvImport]);

  /**
   * Handles clear csv import.
   */
  const handleClearCsvImport = useCallback(() => {
    setCsvText("");
    setImportFilename("");
    setImportResult(null);
    setImportError("");
    setImportStatus("Removed CSV import file and cleared preview.");
  }, []);

  return {
    importProps: {
      csvText,
      setCsvText: handleCsvTextChange,
      importFilename,
      onFileChange: handleCsvFileChange,
      onPreviewImport: handlePreviewImport,
      onApplyImport: handleApplyImport,
      onApplyEditedImport: handleApplyEditedImport,
      onUpdateImportRow: handleUpdateImportRow,
      onClearImport: handleClearCsvImport,
      importLoading,
      importStatus,
      importError,
      importResult
    }
  };
}
