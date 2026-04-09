import { formatPropertyValue } from "../utils/formatters.js";

// Render a simple definition list for node and edge properties.
export function PropertyRows({ data }) {
  const entries = Object.entries(data || {});

  if (entries.length === 0) {
    return <div className="empty-properties">No properties available.</div>;
  }

  return (
    <dl className="property-list">
      {entries.map(([key, value]) => (
        <div className="property-row" key={key}>
          <dt>{key}</dt>
          <dd>{formatPropertyValue(value)}</dd>
        </div>
      ))}
    </dl>
  );
}
