/**
 * Defines React UI components for import row card.
 */
import { getImportRowStatus, getImportRowSummary } from "./importRowViewModel.js";

const TEXT_FIELDS = [
  ["Source", "sourceSystemId", "field"],
  ["Source name", "sourceDisplayName", "field"],
  ["Source kind", "sourceComponentKind", "field field-compact"],
  ["Source domain", "sourceOwnerDomain", "field field-compact"],
  ["Target", "targetSystemId", "field"],
  ["Protocol", "protocol", "field field-compact"],
  ["Interaction", "interactionType", "field field-compact"],
  ["Reason", "reason", "field"]
];

const TIER_OPTIONS = ["web", "app", "database", "queue", "external", "customer"];
const IMPACT_OPTIONS = ["critical", "degraded", "informational", "non_blocking"];

/**
 * Provides text field.
 */
function TextField({ label, field, className, mapped, rowNumber, onUpdateImportRow }) {
  /**
   * Provides return.
   */
  return (
    <label className={className}>
      <span>{label}</span>
      <input
        type="text"
        value={mapped[field] || ""}
        onChange={event => onUpdateImportRow(rowNumber, field, event.target.value)}
      />
    </label>
  );
}

/**
 * Provides select field.
 */
function SelectField({ label, field, options, mapped, rowNumber, onUpdateImportRow }) {
  /**
   * Provides return.
   */
  return (
    <label className="field field-compact">
      <span>{label}</span>
      <select
        value={mapped[field] || ""}
        onChange={event => onUpdateImportRow(rowNumber, field, event.target.value)}
      >
        <option value="">Unset</option>
        {options.map(option => (
          <option key={option} value={option}>{option}</option>
        ))}
      </select>
    </label>
  );
}

/**
 * Provides import row outcome.
 */
function ImportRowOutcome({ row, imported, hasIssues }) {
  if (imported && row.persisted.targetSystemId) {
    return (
      <div className="import-success">
        Added {row.persisted.sourceSystemId} {"->"} {row.persisted.targetSystemId} using {row.persisted.protocol}.
      </div>
    );
  }

  if (imported) {
    return <div className="import-success">Added or updated {row.persisted.sourceSystemId}.</div>;
  }

  if (hasIssues) {
    return (
      <div className="import-issue-block">
        <strong>What is wrong</strong>
        <ul className="import-issues">
          {row.issues.map(issue => (
            <li key={issue}>{issue}</li>
          ))}
        </ul>
      </div>
    );
  }

  return <div className="import-success">No validation issues. This row is ready to add.</div>;
}

/**
 * Renders one editable import preview row.
 */
export function ImportRowCard({ row, onUpdateImportRow }) {
  const mapped = row?.mapped || {};
  const imported = Boolean(row?.persisted);
  const hasIssues = Boolean(row?.issues?.length);
  const status = getImportRowStatus(row);
  const hasTarget = Boolean(mapped.targetSystemId);

  /**
   * Provides return.
   */
  return (
    <div className={`import-row-card ${status.className}`}>
      <div className="import-row-head">
        <div>
          <strong>Row {row.rowNumber}</strong>
          <span className={`import-row-badge ${status.className}`}>{status.label}</span>
        </div>
        <span>{getImportRowSummary(mapped)}</span>
      </div>
      <div className="import-row-meta">
        <span>Action: {mapped.action || "skip"}</span>
        <span>Confidence: {typeof mapped.confidence === "number" ? mapped.confidence.toFixed(2) : "0.00"}</span>
        {hasTarget ? <span>Propagate: {mapped.propagate ? "true" : "false"}</span> : null}
        {hasTarget && mapped.impact ? <span>Impact: {mapped.impact}</span> : null}
      </div>
      <ImportRowOutcome row={row} imported={imported} hasIssues={hasIssues} />
      <div className="import-row-editor">
        {TEXT_FIELDS.slice(0, 2).map(([label, field, className]) => (
          <TextField
            key={field}
            label={label}
            field={field}
            className={className}
            mapped={mapped}
            rowNumber={row.rowNumber}
            onUpdateImportRow={onUpdateImportRow}
          />
        ))}
        <SelectField
          label="Source type"
          field="sourceSystemType"
          options={["Internal", "External"]}
          mapped={mapped}
          rowNumber={row.rowNumber}
          onUpdateImportRow={onUpdateImportRow}
        />
        <SelectField
          label="Source tier"
          field="sourceTier"
          options={TIER_OPTIONS}
          mapped={mapped}
          rowNumber={row.rowNumber}
          onUpdateImportRow={onUpdateImportRow}
        />
        {TEXT_FIELDS.slice(2, 5).map(([label, field, className]) => (
          <TextField
            key={field}
            label={label}
            field={field}
            className={className}
            mapped={mapped}
            rowNumber={row.rowNumber}
            onUpdateImportRow={onUpdateImportRow}
          />
        ))}
        {hasTarget ? (
          <>
            {TEXT_FIELDS.slice(5).map(([label, field, className]) => (
              <TextField
                key={field}
                label={label}
                field={field}
                className={className}
                mapped={mapped}
                rowNumber={row.rowNumber}
                onUpdateImportRow={onUpdateImportRow}
              />
            ))}
            <SelectField
              label="Impact"
              field="impact"
              options={IMPACT_OPTIONS}
              mapped={mapped}
              rowNumber={row.rowNumber}
              onUpdateImportRow={onUpdateImportRow}
            />
            <label className="field field-compact">
              <span>Propagate</span>
              <select
                value={String(mapped.propagate)}
                onChange={event => onUpdateImportRow(row.rowNumber, "propagate", event.target.value === "true")}
              >
                <option value="true">true</option>
                <option value="false">false</option>
              </select>
            </label>
          </>
        ) : null}
      </div>
    </div>
  );
}
