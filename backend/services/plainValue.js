/**
 * Convert Neo4j values into plain JSON-safe values.
 *
 * Neo4j integers arrive as special objects, and nested property maps may contain
 * more Neo4j values inside them. This function recursively normalizes the whole
 * value tree before responses are sent back to the frontend.
 *
 * @param {unknown} value
 * @returns {unknown}
 */
export function toPlainValue(value) {
  if (Array.isArray(value)) {
    return value.map(toPlainValue);
  }

  if (value && typeof value === "object") {
    if (typeof value.toNumber === "function") {
      return value.toNumber();
    }

    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [key, toPlainValue(item)])
    );
  }

  return value;
}
