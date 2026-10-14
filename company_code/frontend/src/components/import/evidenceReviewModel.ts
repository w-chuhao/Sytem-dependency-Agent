export interface EvidenceSystem {
  systemId: string;
  name: string;
}

export interface EvidenceSection {
  sectionId: string;
  title: string;
  category: string;
  systemIds: string[];
  included: boolean;
  preview?: string;
  reason?: string;
  confidence?: number;
  classificationStatus?: string;
  categoryReviewed?: boolean;
}

export const SECTION_CATEGORIES = {
  incident_report: "Incident report",
  system_profile: "System profile",
  general_document: "General document",
};

export function canConfirmSections(sections: EvidenceSection[]) {
  const included = sections.filter(section => section.included);
  return included.length > 0 && included.every(section => Object.hasOwn(SECTION_CATEGORIES, section.category));
}

/** System-match warnings are advisory; a supported category is required to ingest. */
export function sectionReviewIssues(section: EvidenceSection, systems: EvidenceSystem[]) {
  const issues: string[] = [];
  if (!Object.hasOwn(SECTION_CATEGORIES, section.category)) issues.push("Choose a category");
  else if (section.classificationStatus === "unavailable" && !section.categoryReviewed) issues.push("Confirm category");
  if (!section.systemIds.length) issues.push("No system match");
  else if (section.systemIds.some(id => !systems.some(system => system.systemId === id))) issues.push("Unknown system match");
  return issues;
}

/** Add links without replacing existing assignments or modifying excluded sections. */
export function assignSectionSystems(sections: EvidenceSection[], sectionIds: string[], systemIds: string[]) {
  return sections.map(section => section.included && sectionIds.includes(section.sectionId)
    ? { ...section, systemIds: [...new Set([...section.systemIds, ...systemIds])] }
    : section);
}

export function evidenceSystemsOverview(sections: EvidenceSection[], systems: EvidenceSystem[]) {
  const included = sections.filter(section => section.included);
  const ids = [...new Set(included.flatMap(section => section.systemIds))];
  return ids.map(systemId => ({
    systemId,
    name: systems.find(system => system.systemId === systemId)?.name || systemId,
    sections: included.filter(section => section.systemIds.includes(systemId)),
  }));
}
