/**
 * Defines React UI components for results panel.
 */
import { Fragment } from "react";
import { PropertyRows } from "./PropertyRows.js";

/**
 * Renders simple bold markdown fragments inside AI summary text.
 */
function renderInlineFormatting(text) {
  const rawParts = text.split(/(\*\*[^*]+\*\*)/g);
  const parts = rawParts.filter(Boolean);

  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }

    return <Fragment key={index}>{part}</Fragment>;
  });
}

/**
 * Converts AI summary text into paragraph or list render blocks.
 */
function buildAiBlocks(summary) {
  const normalized = summary.replace(/\r/g, "").trim();

  if (!normalized) {
    return [];
  }

  const paragraphs = [];

  for (const rawBlock of normalized.split(/\n\s*\n/)) {
    const block = rawBlock.trim();

    if (block) {
      paragraphs.push(block);
    }
  }

  return paragraphs.map(block => {
    const lines = [];
    const bulletLines = [];

    for (const rawLine of block.split("\n")) {
      const line = rawLine.trim();

      if (!line) {
        continue;
      }

      lines.push(line);

      if (/^[-*]\s+/.test(line)) {
        bulletLines.push(line);
      }
    }

    if (bulletLines.length === lines.length) {
      const items = bulletLines.map(line => line.replace(/^[-*]\s+/, "").trim());

      return {
        type: "list",
        items
      };
    }

    return {
      type: "paragraph",
      text: lines.join(" ")
    };
  });
}

/**
 * Renders the parsed AI explanation blocks for the telemetry panel.
 */
function renderAiSummary(summary) {
  const blocks = buildAiBlocks(summary);

  if (blocks.length === 0) {
    return null;
  }

  /**
   * Provides return.
   */
  return (
    <div className="ai-summary" aria-live="polite">
      {blocks.map((block, index) => {
        if (block.type === "list") {
          return (
            <ul key={index} className="ai-summary-list">
              {block.items.map((item, itemIndex) => (
                <li key={itemIndex}>{renderInlineFormatting(item)}</li>
              ))}
            </ul>
          );
        }

        return (
          <p key={index} className="ai-summary-paragraph">
            {renderInlineFormatting(block.text)}
          </p>
        );
      })}
    </div>
  );
}

/**
 * Renders selected element telemetry, query results, and AI explanation controls.
 */
export function ResultsPanel({
  inspected,
  queryMode,
  selected,
  loading,
  affected,
  rootCauses,
  protocolQuery,
  protocolEdges,
  systemTypeQuery,
  typedSystems,
  selectedResultsLabel,
  onExplain,
  aiSummary,
  aiLoading,
  aiError
}) {
  /**
   * Provides return.
   */
  return (
    <div className="results">
      <div className="results-head">
        <h2>Telemetry</h2>
        <p className="panel-caption">Node and edge properties update from graph interactions.</p>
      </div>
      {inspected ? (
        <div className="relationship">
          <h3>{inspected.type === "node" ? "Selected node" : "Selected edge"}</h3>
          <div><strong>Name:</strong> {inspected.title}</div>
          <PropertyRows data={inspected.properties} />
        </div>
      ) : (
        <div className="status">Click a node or edge to inspect its properties.</div>
      )}
      {queryMode === "impact-analysis" ? (
        <section className="results-section">
          <h2 className="results-subtitle">{selectedResultsLabel}</h2>
          {selected && affected.length === 0 && !loading ? (
            <div className="status">No affected systems found.</div>
          ) : null}
          <ul>
            {affected.map(id => (
              <li key={id}>{id}</li>
            ))}
          </ul>
        </section>
      ) : null}
      {queryMode === "root-cause-analysis" ? (
        <section className="results-section">
          <h2 className="results-subtitle">{selectedResultsLabel}</h2>
          {selected && rootCauses.length === 0 && !loading ? (
            <div className="status">No possible root causes found.</div>
          ) : null}
          <ul>
            {rootCauses.map(item => (
              <li key={item.systemId}>
                {item.systemId} (min hops: {item.minHops})
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {queryMode === "edges-by-protocol" ? (
        <section className="results-section">
          <h2 className="results-subtitle">Protocol-matched edges</h2>
          {protocolQuery.trim() && protocolEdges.length === 0 && !loading ? (
            <div className="status">No edges found for that protocol.</div>
          ) : null}
          <ul>
            {protocolEdges.map(edge => (
              <li key={`${edge.fromSystem}->${edge.toSystem}`}>
                {edge.fromSystem} {"->"} {edge.toSystem} ({[edge.protocol, edge.impact].filter(Boolean).join(", ")})
              </li>
            ))}
          </ul>
        </section>
      ) : null}
      {queryMode === "systems-by-type" ? (
        <section className="results-section">
          <h2 className="results-subtitle">System type matches</h2>
          {systemTypeQuery.trim() && typedSystems.length === 0 && !loading ? (
            <div className="status">No systems found for that type.</div>
          ) : null}
          <ul>
            {typedSystems.map(id => (
              <li key={id}>{id}</li>
            ))}
          </ul>
        </section>
      ) : null}
      <section className="results-section">
        <h2 className="results-subtitle">AI explanation</h2>
        <button type="button" onClick={onExplain} disabled={aiLoading} className="secondary-button">
          {aiLoading ? "Generating..." : "Explain current results"}
        </button>
        {aiError ? <div className="error">{aiError}</div> : null}
        {aiSummary ? renderAiSummary(aiSummary) : null}
        {!aiSummary && !aiError && !aiLoading ? (
          <div className="status">Generate a short explanation for the current graph view.</div>
        ) : null}
      </section>
    </div>
  );
}
