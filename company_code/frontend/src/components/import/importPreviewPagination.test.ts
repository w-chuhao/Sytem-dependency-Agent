import { describe, expect, it } from "vitest";
import { getImportPreviewPage } from "./importPreviewPagination.js";
import { buildCsvFromImportRows } from "../../utils/csvImportRows.js";

const makeRows = (count: number) => Array.from({ length: count }, (_, index) => ({
  rowNumber: index + 1,
  issues: [3, 8, 11].includes(index + 1) ? ["Needs review"] : [],
  mapped: { sourceNodeName: `System ${index + 1}`, sourceNodeType: "Internal" }
}));

describe("CSV import preview pagination", () => {
  it("prioritizes all issue rows while preserving order within each group", () => {
    const rows = makeRows(12);
    const originalCsv = buildCsvFromImportRows(rows);
    const pages = [0, 1, 2].map(page => getImportPreviewPage(rows, page));
    expect(pages.map(page => page.rows.map(row => row.rowNumber))).toEqual([
      [3, 8, 11, 1, 2], [4, 5, 6, 7, 9], [10, 12]
    ]);
    expect(pages.map(({ start, end }) => [start, end])).toEqual([[1, 5], [6, 10], [11, 12]]);
    expect(buildCsvFromImportRows(rows)).toBe(originalCsv);
    expect(rows.map(row => row.rowNumber)).toEqual(Array.from({ length: 12 }, (_, index) => index + 1));
  });

  it("keeps edited rows and stable IDs when moving between pages", () => {
    const rows = makeRows(12);
    const edited = { ...rows[2], mapped: { ...rows[2].mapped, sourceNodeName: "Corrected name", sourceSystemId: "stable-id" } };
    rows[2] = edited;
    getImportPreviewPage(rows, 1);
    expect(getImportPreviewPage(rows, 0).rows[0]).toBe(edited);
    expect(buildCsvFromImportRows(rows)).toContain("stable-id,Corrected name");
  });

  it("handles empty, short, and exact page sizes and clamps after rows shrink", () => {
    expect(getImportPreviewPage([], 9)).toMatchObject({ rows: [], start: 0, end: 0, currentPage: 0, pageCount: 1 });
    expect(getImportPreviewPage(makeRows(4), 0)).toMatchObject({ start: 1, end: 4, pageCount: 1 });
    expect(getImportPreviewPage(makeRows(5), 0)).toMatchObject({ start: 1, end: 5, pageCount: 1 });
    expect(getImportPreviewPage(makeRows(10), 9)).toMatchObject({ start: 6, end: 10, currentPage: 1, pageCount: 2 });
  });

  it("shows all issue rows even when they span multiple pages", () => {
    const rows = makeRows(12).map((row, index) => ({ ...row, issues: index > 3 ? ["Issue"] : [] }));
    expect(getImportPreviewPage(rows, 0).rows.every(row => row.issues.length)).toBe(true);
    expect(getImportPreviewPage(rows, 1).rows.map(row => row.rowNumber)).toEqual([10, 11, 12, 1, 2]);
  });

  it("bounds page buttons for large uploads and includes the active page", () => {
    const rows = makeRows(1000);
    for (const currentPage of [0, 99, 199]) {
      const page = getImportPreviewPage(rows, currentPage);
      expect(page.pageNumbers).toHaveLength(5);
      expect(page.pageNumbers).toContain(currentPage);
      expect(page.pageNumbers.every(number => number >= 0 && number < 200)).toBe(true);
    }
  });
});
