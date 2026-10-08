import { Fragment, useRef, useState } from "react";
import { assignSectionSystems, evidenceSystemsOverview, SECTION_CATEGORIES, sectionReviewIssues } from "./evidenceReviewModel.js";
import type { EvidenceSection, EvidenceSystem } from "./evidenceReviewModel.js";

const PAGE_SIZE = 8;

/** Compact mixed-document review with one editor and additive bulk system assignment. */
export function EvidenceSectionReview({ sections, systems, disabled, onChange }: {
  sections: EvidenceSection[];
  systems: EvidenceSystem[];
  disabled: boolean;
  onChange: (sections: EvidenceSection[]) => void;
}) {
  const [activeId, setActiveId] = useState<string | null>(null);
  const [needsReviewOnly, setNeedsReviewOnly] = useState(false);
  const [page, setPage] = useState(0);
  const [bulkSectionIds, setBulkSectionIds] = useState<string[]>([]);
  const [bulkSystemIds, setBulkSystemIds] = useState<string[]>([]);
  const dialog = useRef<HTMLDialogElement>(null);
  const included = sections.filter(section => section.included);
  const needsReview = sections.filter(section => sectionReviewIssues(section, systems).length);
  const overview = evidenceSystemsOverview(sections, systems);
  const visible = needsReviewOnly ? needsReview : sections;
  const pageCount = Math.max(1, Math.ceil(visible.length / PAGE_SIZE));
  const currentPage = Math.min(page, pageCount - 1);
  const pageSections = visible.slice(currentPage * PAGE_SIZE, (currentPage + 1) * PAGE_SIZE);
  const update = (sectionId: string, changes: Partial<EvidenceSection>) => onChange(sections.map(section => section.sectionId === sectionId ? { ...section, ...changes } : section));
  const toggleId = (ids: string[], id: string, checked: boolean) => checked ? [...new Set([...ids, id])] : ids.filter(item => item !== id);
  const filter = (value: boolean) => { setNeedsReviewOnly(value); setPage(0); setActiveId(null); };

  const openBulk = () => {
    setBulkSectionIds(included.map(section => section.sectionId));
    setBulkSystemIds([]);
    dialog.current?.showModal();
  };

  return <div className="evidence-section-review">
    <div className="evidence-review-metrics" aria-label="Document overview">
      <span><strong>{sections.length}</strong> sections</span>
      <span><strong>{new Set(included.map(section => section.category).filter(Boolean)).size}</strong> categories</span>
      <span><strong>{overview.length}</strong> systems involved</span>
      <span className="evidence-review-warning"><strong>{included.filter(section => sectionReviewIssues(section, systems).length).length}</strong> needs review</span>
    </div>
    <div className="evidence-review-grid">
      <div className="evidence-section-summary">
        <div className="evidence-review-heading"><h3>Section summary</h3><span className="evidence-category-badge">{included.length} included</span></div>
        <p>Suggested matches are preselected. Open a section only when you need to make changes.</p>
        <div className="evidence-review-toolbar">
          <div className="evidence-review-filters" role="group" aria-label="Filter sections">
            <button type="button" aria-pressed={!needsReviewOnly} onClick={() => filter(false)}>All sections</button>
            <button type="button" aria-pressed={needsReviewOnly} onClick={() => filter(true)}>Needs review ({needsReview.length})</button>
          </div>
          <button type="button" className="evidence-review-link" disabled={disabled || !included.length || !systems.length} onClick={openBulk}>Assign systems in bulk</button>
        </div>
        <div className="evidence-summary-scroll">
          <table className="evidence-summary-table">
            <caption className="evidence-visually-hidden">Document sections, suggested categories, and related systems</caption>
            <thead><tr>
              <th><input type="checkbox" aria-label="Include all document sections" checked={!!sections.length && included.length === sections.length} ref={element => { if (element) element.indeterminate = included.length > 0 && included.length < sections.length; }} disabled={disabled || !sections.length} onChange={event => onChange(sections.map(section => ({ ...section, included: event.target.checked })))} /></th>
              <th scope="col">Section</th><th scope="col">Category</th><th scope="col">Systems</th><th scope="col"><span className="evidence-visually-hidden">Actions</span></th>
            </tr></thead>
            <tbody>{pageSections.map(section => {
              const issues = sectionReviewIssues(section, systems);
              const editorId = `evidence-section-${section.sectionId}`;
              const systemNames = section.systemIds.map(id => systems.find(system => system.systemId === id)?.name || id);
              return <Fragment key={section.sectionId}>
                <tr className={section.included ? undefined : "evidence-section-excluded"}>
                  <td><input type="checkbox" aria-label={`Include ${section.title}`} checked={section.included} disabled={disabled} onChange={event => update(section.sectionId, { included: event.target.checked })} /></td>
                  <td><strong>{section.title}</strong>{section.preview ? <span className="evidence-section-excerpt">{section.preview.replace(/\s+/g, " ").slice(0, 100)}{section.preview.length > 100 ? "…" : ""}</span> : null}</td>
                  <td><span className={`evidence-category-badge ${section.category === "incident_report" ? "incident" : ""}`}>{SECTION_CATEGORIES[section.category] || "Unclassified"}</span></td>
                  <td><span title={systemNames.join(", ")}>{section.systemIds.length ? `${section.systemIds.length} linked` : "No match"}</span><small className={issues.length ? "evidence-review-warning" : "evidence-review-suggested"}>{issues.join(" · ") || "Suggested"}</small></td>
                  <td><button type="button" className="evidence-review-link" aria-label={`${activeId === section.sectionId ? "Close" : "Edit"} ${section.title}`} aria-expanded={activeId === section.sectionId} aria-controls={activeId === section.sectionId ? editorId : undefined} onClick={() => setActiveId(activeId === section.sectionId ? null : section.sectionId)}>{activeId === section.sectionId ? "Close" : "Edit"}</button></td>
                </tr>
                {activeId === section.sectionId ? <tr><td colSpan={5}>
                  <div className="evidence-section-editor" id={editorId}>
                    <h4>{section.title}</h4>
                    <small className={section.classificationStatus === "unavailable" ? "evidence-review-warning" : undefined}>{section.reason || "AI category suggestion"}{typeof section.confidence === "number" ? ` — ${Math.round(section.confidence * 100)}% confidence` : ""}</small>
                    <label className="field"><span>Category</span><select value={section.category} disabled={disabled || !section.included} onChange={event => update(section.sectionId, { category: event.target.value, categoryReviewed: true })}><option value="" disabled>Choose a category…</option>{Object.entries(SECTION_CATEGORIES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
                    <fieldset disabled={disabled || !section.included}><legend>Related systems</legend><div className="evidence-system-choices">{systems.map(system => <label key={system.systemId}><input type="checkbox" checked={section.systemIds.includes(system.systemId)} onChange={event => update(section.sectionId, { systemIds: toggleId(section.systemIds, system.systemId, event.target.checked) })} />{system.name}</label>)}</div>{!systems.length ? <p>No systems available.</p> : null}</fieldset>
                    {section.systemIds.filter(id => !systems.some(system => system.systemId === id)).map(id => <div key={id} className="evidence-review-warning">Unknown system: {id} <button type="button" disabled={disabled || !section.included} onClick={() => update(section.sectionId, { systemIds: section.systemIds.filter(item => item !== id) })}>Remove</button></div>)}
                    {section.preview ? <details className="evidence-section-preview"><summary>View extracted excerpt</summary><p>{section.preview}</p></details> : null}
                  </div>
                </td></tr> : null}
              </Fragment>;
            })}</tbody>
          </table>
          {!visible.length ? <p className="evidence-review-empty">{needsReviewOnly ? "No sections need review." : "No document sections available."}</p> : null}
        </div>
        {pageCount > 1 ? <div className="evidence-review-pagination"><span>Page {currentPage + 1} of {pageCount} · {visible.length} sections</span><button type="button" disabled={currentPage === 0} onClick={() => { setPage(currentPage - 1); setActiveId(null); }}>Previous</button><button type="button" disabled={currentPage === pageCount - 1} onClick={() => { setPage(currentPage + 1); setActiveId(null); }}>Next</button></div> : null}
      </div>
      <aside className="evidence-systems-overview"><h3>Systems overview</h3><p>Across all included sections</p>
        <ul>{overview.map(system => <li key={system.systemId}><div><strong>{system.name}</strong><span className="evidence-category-badge">{system.sections.length} {system.sections.length === 1 ? "section" : "sections"}</span></div><small>{[...new Set(system.sections.map(section => SECTION_CATEGORIES[section.category] || "Unclassified"))].join(" · ")}</small></li>)}</ul>
        {!overview.length ? <p>No systems linked yet.</p> : null}
        <p>A system appears here once, even when linked to several sections.</p>
      </aside>
    </div>
    <dialog className="evidence-bulk-dialog" ref={dialog} aria-labelledby="evidence-bulk-title">
      <h3 id="evidence-bulk-title">Assign systems in bulk</h3><p>Choose sections and systems to link. Existing system links are kept.</p>
      <fieldset disabled={disabled}><legend>Included sections</legend><div className="evidence-bulk-sections">{included.map(section => <label key={section.sectionId}><input type="checkbox" checked={bulkSectionIds.includes(section.sectionId)} onChange={event => setBulkSectionIds(toggleId(bulkSectionIds, section.sectionId, event.target.checked))} />{section.title}</label>)}</div></fieldset>
      <fieldset disabled={disabled}><legend>Add related systems</legend><div className="evidence-system-choices">{systems.map(system => <label key={system.systemId}><input type="checkbox" checked={bulkSystemIds.includes(system.systemId)} onChange={event => setBulkSystemIds(toggleId(bulkSystemIds, system.systemId, event.target.checked))} />{system.name}</label>)}</div></fieldset>
      <div className="evidence-bulk-actions"><button type="button" className="secondary-button" onClick={() => dialog.current?.close()}>Cancel</button><button type="button" className="primary-button" disabled={disabled || !bulkSectionIds.length || !bulkSystemIds.length} onClick={() => { onChange(assignSectionSystems(sections, bulkSectionIds, bulkSystemIds)); dialog.current?.close(); }}>Apply to selected sections</button></div>
    </dialog>
  </div>;
}
