export class GraphToolExecutor {
  constructor({ registry, handlers }) {
    this.registry = registry;
    this.handlers = handlers;
  }

  getSpec(toolName) {
    return this.registry.get(toolName);
  }

  async execute(toolName, args, question) {
    const handler = this.handlers.get(toolName);

    if (!handler || !this.getSpec(toolName)) {
      const error = new Error(`Unsupported graph agent tool: ${toolName}`);
      error.status = 400;
      throw error;
    }

    return handler(args, question);
  }
}
