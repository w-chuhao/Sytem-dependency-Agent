import { PropertyRows } from "./PropertyRows.jsx";

// Telemetry sidebar for selected properties and query result lists.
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
  selectedResultsLabel
}) {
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
                {edge.fromSystem} {"->"} {edge.toSystem} ({edge.protocol})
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
    </div>
  );
}
