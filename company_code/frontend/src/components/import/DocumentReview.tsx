import { useEffect, useState } from "react";
import { getDocumentReview, proposeDocumentReview, saveDocumentReview } from "../../api/evidenceApi.js";

const subtypes = ["incident_report", "faq", "runbook", "manual", "architecture_document", "general_document"];

/** Review source quotations before derived representations become searchable. */
export function DocumentReview({ sourceId, sectionId = "", active = false }) {
  const [review, setReview] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  useEffect(() => {
    let current = true;
    setReview(null);
    setMessage("");
    getDocumentReview(sourceId, sectionId).then(value => { if (current) setReview(value); })
      .catch(error => { if (current) setMessage(error.message); });
    return () => { current = false; };
  }, [sourceId, sectionId]);

  const run = async (action, success) => {
    setBusy(true);
    setMessage("");
    try { setReview(await action()); setMessage(success); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Document review failed."); }
    finally { setBusy(false); }
  };
  return <fieldset disabled={busy}>
    <legend>Document type and searchable fields</legend>
    {review ? <>
      <label className="field"><span>Document type</span><select value={review.documentSubtype}
        onChange={event => setReview({ ...review, documentSubtype: event.target.value, status: "unreviewed", items: [] })}>
        {subtypes.map(type => <option key={type} value={type}>{type.replaceAll("_", " ")}</option>)}
      </select></label>
      <button type="button" className="secondary-button" onClick={() => run(
        () => proposeDocumentReview(sourceId, review.documentSubtype, sectionId), "Review each proposed field and its source quotation.")}>Suggest fields and summaries</button>
      {review.proposalCoverage ? <p>Proposals cover {review.proposalCoverage.sampledPassages} of {review.proposalCoverage.totalPassages} passages. All original passages remain searchable.</p> : null}
      {review.warning ? <p>{review.warning}</p> : null}
      {review.items.map((item, index) => <div key={index}>
        <label className="field"><span>{item.field.replaceAll("_", " ")}</span><textarea value={item.text}
          onChange={event => setReview({ ...review, items: review.items.map((value, i) => i === index ? { ...value, text: event.target.value, decision: "pending" } : value) })} /></label>
        <blockquote>{item.quote}</blockquote>
        <select aria-label={`Review ${item.field}`} value={item.decision} onChange={event => setReview({ ...review,
          items: review.items.map((value, i) => i === index ? { ...value, decision: event.target.value } : value) })}>
          <option value="pending">Choose a decision</option><option value="accepted">Accept</option><option value="rejected">Reject</option>
        </select>
      </div>)}
      <button type="button" className="secondary-button" disabled={review.items.some(item => item.decision === "pending")}
        onClick={() => run(() => saveDocumentReview(sourceId, review), active
          ? "Review saved. Refresh this source before the changes appear in search."
          : "Review saved. Confirm ingestion when ready.")}>Save document review</button>
      <span> {review.status === "reviewed" ? "Review saved" : "Review not saved"}</span>
    </> : null}
    {message ? <p role="status">{message}</p> : null}
  </fieldset>;
}
