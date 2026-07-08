/**
 * Defines React UI components for property rows.
 */
import { formatPropertyValue } from "../utils/formatters.js";

/**
 * Renders node or edge properties as a definition list.
 */
export function PropertyRows({ data }) {
  const entries = Object.entries(data || {});

  if (entries.length === 0) {
    return <div className="empty-properties">No properties available.</div>;
  }

  /**
   * Provides return.
   */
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
