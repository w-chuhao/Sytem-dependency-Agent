import { describe, expect, it } from "vitest";
import { assignSectionSystems, canConfirmSections, evidenceSystemsOverview, sectionReviewIssues } from "./evidenceReviewModel.js";
import type { EvidenceSection } from "./evidenceReviewModel.js";

const systems = [{ systemId: "checkout", name: "Checkout" }, { systemId: "payment", name: "Payment" }];
const section = (changes: Partial<EvidenceSection> = {}): EvidenceSection => ({
  sectionId: "overview", title: "Overview", category: "incident_report", systemIds: ["checkout"], included: true, ...changes,
});

describe("evidence section review", () => {
  it("allows general operational documents to follow the same section confirmation flow", () => {
    expect(sectionReviewIssues(section({ category: "general_document" }), systems)).toEqual([]);
    expect(canConfirmSections([section({ category: "general_document" })])).toBe(true);
    expect(canConfirmSections([section({ category: "" })])).toBe(false);
    expect(canConfirmSections([section({ included: false })])).toBe(false);
  });
  it("adds bulk links only to selected included sections, preserving existing links and inputs", () => {
    const original = [section(), section({ sectionId: "excluded", included: false }), section({ sectionId: "other" })];
    const result = assignSectionSystems(original, ["overview", "excluded"], ["payment", "checkout", "payment"]);
    expect(result[0].systemIds).toEqual(["checkout", "payment"]);
    expect(result[1]).toBe(original[1]);
    expect(result[2]).toBe(original[2]);
    expect(original[0].systemIds).toEqual(["checkout"]);
  });

  it("deduplicates the systems overview and excludes omitted sections", () => {
    const result = evidenceSystemsOverview([
      section({ systemIds: ["checkout", "checkout"] }),
      section({ sectionId: "profile", category: "system_profile" }),
      section({ sectionId: "omitted", included: false, systemIds: ["payment"] }),
    ], systems);
    expect(result.map(item => item.name)).toEqual(["Checkout"]);
    expect(result[0].sections.map(item => item.sectionId)).toEqual(["overview", "profile"]);
  });

  it("keeps unknown system IDs visible so a reviewer can remove them", () => {
    const unknown = section({ systemIds: ["missing"] });
    expect(evidenceSystemsOverview([unknown], systems)[0].name).toBe("missing");
    expect(sectionReviewIssues(unknown, systems)).toEqual(["Unknown system match"]);
  });

  it("flags missing category and system matches and clears a manually resolved classification", () => {
    expect(sectionReviewIssues(section({ category: "", systemIds: [] }), systems)).toEqual(["Choose a category", "No system match"]);
    expect(sectionReviewIssues(section({ classificationStatus: "unavailable" }), systems)).toEqual(["Confirm category"]);
    expect(sectionReviewIssues(section({ classificationStatus: "unavailable", categoryReviewed: true }), systems)).toEqual([]);
    expect(sectionReviewIssues(section({ category: "unsupported", categoryReviewed: true }), systems)).toEqual(["Choose a category"]);
  });
});
