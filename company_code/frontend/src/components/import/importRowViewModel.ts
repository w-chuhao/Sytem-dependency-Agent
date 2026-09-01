/**
 * Converts a row's persistence and validation state into display metadata.
 */
export function getImportRowStatus(row) {
  if (row?.persisted) {
    return {
      label: "Imported",
      className: "imported"
    };
  }

  if (row?.issues?.length) {
    return {
      label: "Needs edits",
      className: "invalid"
    };
  }

  return {
    label: "Ready",
    className: "valid"
  };
}

/**
 * Builds the compact relationship summary shown in each import preview row.
 */
export function getImportRowSummary(mapped) {
  if (!mapped.targetNodeName) {
    return `${mapped.sourceNodeName || "-"} (node only)`;
  }

  return [
    mapped.sourceNodeName || "-",
    "->",
    mapped.targetResolution?.resolvedNodeName || mapped.targetNodeName || "-",
    mapped.protocol ? `(${mapped.protocol})` : "",
    `(propagate: ${String(mapped.propagate)})`
  ].filter(Boolean).join(" ");
}
