import { GRAPH_AGENT_TOOL_SPECS } from "./graphToolSpecs.js";

export class GraphToolRegistry {
  /**
   * Indexes graph tool specifications by name for prompt building and execution.
   */
  constructor(toolSpecs = GRAPH_AGENT_TOOL_SPECS) {
    this.toolSpecs = toolSpecs;
    this.toolSpecsByName = new Map(toolSpecs.map(tool => [tool.name, tool]));
  }

  /**
   * Returns every tool specification that can be exposed to Gemini.
   */
  getAll() {
    return this.toolSpecs;
  }

  /**
   * Finds one tool specification by tool name.
   */
  get(toolName) {
    return this.toolSpecsByName.get(toolName) || null;
  }
}
