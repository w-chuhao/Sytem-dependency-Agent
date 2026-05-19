export class DestructiveGraphRequestPolicy {
  /**
   * Detects delete-like graph requests so the chatbot can refuse unsupported writes.
   */
  detect(question) {
    const normalized = String(question || "").toLowerCase();
    const asksForDelete = /\b(delete|remove|drop|detach|erase)\b/.test(normalized);
    const graphTarget = normalized.match(
      /\b(node|nodes|system|systems|edge|edges|relationship|relationships|dependency|dependencies)\b/
    )?.[1];

    if (!asksForDelete || !graphTarget) {
      return null;
    }

    return {
      operation: "delete",
      target: graphTarget,
      policy:
        "Delete operations are disabled in the chatbot. The chatbot may inspect the graph and explain supported workflows, but it cannot delete nodes, edges, relationships, dependencies, or systems.",
      alternatives: [
        "Use the graph query tools to inspect the node first.",
        "Use CSV import only for controlled dependency upserts.",
        "Ask which systems, edges, or dependencies reference the item before making manual database changes."
      ]
    };
  }
}
