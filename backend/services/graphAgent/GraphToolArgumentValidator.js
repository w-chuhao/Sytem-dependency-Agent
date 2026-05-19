/**
 * Checks that tool arguments are a plain object rather than an array or primitive.
 */
function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

export class GraphToolArgumentValidator {
  /**
   * Builds a standard invalid-argument result for one validation issue.
   */
  invalid(issue) {
    return {
      valid: false,
      args: {},
      issues: [issue]
    };
  }

  /**
   * Finds arguments supplied by Gemini that are not part of the tool schema.
   */
  findUnexpectedArgs(toolSpec, args) {
    const expectedArgs = toolSpec.args || {};
    const expectedNames = Object.keys(expectedArgs);
    const issues = [];

    for (const argName of Object.keys(args)) {
      const isExpectedArg = expectedNames.includes(argName);

      if (!isExpectedArg) {
        issues.push(`${toolSpec.name} does not accept arg "${argName}".`);
      }
    }

    return issues;
  }

  /**
   * Validates every declared tool argument and returns the normalized argument object.
   */
  validateExpectedArgs(toolSpec, args, issues) {
    const expectedArgs = toolSpec.args || {};
    const normalizedArgs = {};

    for (const [name, type] of Object.entries(expectedArgs)) {
      const value = args[name];

      if (type === "string") {
        this.validateStringArg(toolSpec, name, value, normalizedArgs, issues);
        continue;
      }

      issues.push(`${toolSpec.name}.${name} has unsupported schema type "${type}".`);
    }

    return normalizedArgs;
  }

  /**
   * Validates and trims one required string argument.
   */
  validateStringArg(toolSpec, name, value, normalizedArgs, issues) {
    if (typeof value !== "string") {
      issues.push(`${toolSpec.name}.${name} must be a string.`);
      return;
    }

    const trimmed = value.trim();
    if (!trimmed) {
      issues.push(`${toolSpec.name}.${name} must be a non-empty string.`);
      return;
    }

    normalizedArgs[name] = trimmed;
  }

  /**
   * Validates a full graph tool call against its schema.
   */
  validate(toolSpec, args) {
    if (!toolSpec) {
      return this.invalid("Tool spec is missing.");
    }

    if (!isPlainObject(args)) {
      return this.invalid(`${toolSpec.name} args must be an object.`);
    }

    const issues = this.findUnexpectedArgs(toolSpec, args);
    const normalizedArgs = this.validateExpectedArgs(toolSpec, args, issues);

    return {
      valid: issues.length === 0,
      args: normalizedArgs,
      issues
    };
  }
}
