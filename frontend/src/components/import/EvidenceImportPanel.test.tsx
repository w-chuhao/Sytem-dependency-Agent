import { describe, expect, it } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { EvidenceImportPanel } from "./EvidenceImportPanel.js";

describe("evidence ingestion overview", () => {
  it("keeps ingestion controls and offers a temporary overview without a memory write action", () => {
    const html = renderToStaticMarkup(<EvidenceImportPanel
      acceptedExtensions={[".txt"]} preparing={false} onPreview={() => {}} onConfirm={() => {}}
      onGenerateOverview={() => {}} systems={[]} loading={false} loadingAction=""
      ingestionStatus="" ingestionError="" summaryStatus="" summaryError=""
      preview={{ sourceId: "source", status: "queued", category: "incident_report", candidateSystemIds: [] }}
    />);
    expect(html).toContain("Ingestion in progress");
    expect(html).toContain("Generate AI overview");
    expect(html).toContain("It is not saved to the knowledge base or long-term memory");
    expect(html).not.toContain("Promote");
    expect(html).not.toContain("Memory type");
    expect(html).not.toContain("promotion threshold");
  });
});
