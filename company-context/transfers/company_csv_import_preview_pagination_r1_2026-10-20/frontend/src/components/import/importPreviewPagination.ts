const PAGE_SIZE = 5;

/** Sort only the display list; applying edited CSV must retain its original order. */
export function getImportPreviewPage<T extends { issues?: unknown[] }>(rows: T[], page: number) {
  const orderedRows = [...rows].sort((a, b) => Number(Boolean(b.issues?.length)) - Number(Boolean(a.issues?.length)));
  const pageCount = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  const currentPage = Math.max(0, Math.min(page, pageCount - 1));
  const offset = currentPage * PAGE_SIZE;
  // Keep numbered navigation bounded for large CSV uploads.
  const firstPage = Math.max(0, Math.min(currentPage - 2, pageCount - 5));
  return {
    rows: orderedRows.slice(offset, offset + PAGE_SIZE),
    currentPage,
    pageCount,
    start: rows.length ? offset + 1 : 0,
    end: Math.min(offset + PAGE_SIZE, rows.length),
    pageNumbers: Array.from({ length: Math.min(5, pageCount) }, (_, index) => firstPage + index)
  };
}
