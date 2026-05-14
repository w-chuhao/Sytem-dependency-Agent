import { GraphToolArgumentValidator } from "./GraphToolArgumentValidator.js";

export class GraphToolExecutor {
  constructor({ registry, handlers, validator = new GraphToolArgumentValidator() }) {
    this.registry = registry;
    this.handlers = handlers;
    this.validator = validator;
  }

  getSpec(toolName) {
    return this.registry.get(toolName);
  }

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
