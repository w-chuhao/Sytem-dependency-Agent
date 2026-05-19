import { GraphToolArgumentValidator } from "./GraphToolArgumentValidator.js";

export class GraphToolExecutor {
  /**
   * Stores the registry, handler map, and validator used to run graph tools.
   */
  constructor({ registry, handlers, validator = new GraphToolArgumentValidator() }) {
    this.registry = registry;
    this.handlers = handlers;
    this.validator = validator;
  }

  /**
   * Looks up a graph tool specification by name.
   */
  getSpec(toolName) {
    return this.registry.get(toolName);
  }

  /**
   * Validates tool arguments and dispatches the requested tool handler.
   */
  async execute(toolName, args, question) {
    const handler = this.handlers.get(toolName);
    const toolSpec = this.getSpec(toolName);

    if (!handler || !toolSpec) {
      const error = new Error(`Unsupported graph agent tool: ${toolName}`);
      error.status = 400;
      throw error;
    }

    const validation = this.validator.validate(toolSpec, args);

    if (!validation.valid) {
      return {
        status: "invalid_tool_args",
        tool: toolName,
        message: `Invalid arguments for ${toolName}.`,
        issues: validation.issues
      };
    }

    return handler(validation.args, question);
  }
}
