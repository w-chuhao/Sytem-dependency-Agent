import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { ImportPreview } from "./ImportPreview.js";

describe("ImportPreview", () => {
  it("renders five editable cards with issue rows first and accessible pagination", () => {
    const rows = Array.from({ length: 12 }, (_, index) => ({
      rowNumber: index + 1,
      issues: index === 7 ? ["Source name is required"] : [],
      mapped: { sourceNodeName: `System ${index + 1}`, sourceNodeType: "Internal" }
    }));
    const html = renderToStaticMarkup(<ImportPreview importResult={{ rows }} sourceSystems={[]} />);
    expect(html.match(/class="import-row-card /g)).toHaveLength(5);
    expect(html.indexOf("Row 8")).toBeLessThan(html.indexOf("Row 1"));
    expect(html).not.toContain("Row 5<");
    expect(html).toContain("Source name is required");
    expect(html).toContain('value="System 8"');
    expect(html).toContain("Showing 1–5 of 12 rows · Page 1 of 3");
    expect(html).toContain('aria-label="Import preview pages"');
    expect(html).toContain('disabled="">Previous');
    expect(html).toContain('aria-current="page"');
    expect(html).not.toContain('disabled="">Next');
  });

  it("hides the preview before a result and disables navigation for no rows", () => {
    expect(renderToStaticMarkup(<ImportPreview importResult={null} />)).toBe("");
    const html = renderToStaticMarkup(<ImportPreview importResult={{ rows: [] }} />);
    expect(html).toContain("Showing 0–0 of 0 rows");
    expect(html).toContain('disabled="">Previous');
    expect(html).toContain('disabled="">Next');
  });
});
