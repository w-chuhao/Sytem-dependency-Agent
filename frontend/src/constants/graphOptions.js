// Shared frontend constants for API calls, select options, and query mode copy.
export const API_ROOT = import.meta.env.VITE_API_ROOT || "http://localhost:8000/api";
export const API_BASE = import.meta.env.VITE_GRAPH_API_BASE || `${API_ROOT}/graph`;

// Relationship values shown in the form and used in query filters.
export const NBA_PROTOCOL_OPTIONS = ["Rivals", "Non-Rivals", "Teammates"];
// Player categories used by the node form and node-type filter.
export const NBA_SYSTEM_TYPE_OPTIONS = ["All-Star", "Non All-Star"];

// Query mode selector options for the main control panel.
export const QUERY_MODE_OPTIONS = [
  { value: "impact-analysis", label: "Affected systems" },
  { value: "root-cause-analysis", label: "Possible root causes" },
  { value: "edges-by-protocol", label: "Edges by protocol" },
  { value: "systems-by-type", label: "Systems by type" }
];

// Copy shown in the hero area based on the active graph query mode.
export const QUERY_MODE_META = {
  "impact-analysis": {
    eyebrow: "Impact Scan",
    title: "Trace downstream dependency fallout",
    description:
      "Select a system to reveal the blast radius across dependent services."
  },
  "root-cause-analysis": {
    eyebrow: "Root Cause Search",
    title: "Map upstream failure origins",
    description:
      "Inspect probable origin systems and shortest-hop failure paths."
  },
  "edges-by-protocol": {
    eyebrow: "Link Filter",
    title: "Isolate relationships by protocol",
    description:
      "Reduce the graph to specific interaction types and inspect the connected systems."
  },
  "systems-by-type": {
    eyebrow: "Node Filter",
    title: "Focus on systems by classification",
    description:
      "Surface systems that share the same type profile inside the graph."
  }
};
