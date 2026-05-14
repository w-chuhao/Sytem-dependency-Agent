import { GRAPH_AGENT_TOOL_SPECS } from "./graphToolSpecs.js";

export class GraphToolRegistry {
  constructor(toolSpecs = GRAPH_AGENT_TOOL_SPECS) {
    this.toolSpecs = toolSpecs;
    this.toolSpecsByName = new Map(toolSpecs.map(tool => [tool.name, tool]));
  }

  getAll() {
    return this.toolSpecs;
  }

  get(toolName) {
    return this.toolSpecsByName.get(toolName) || null;
  }
}
