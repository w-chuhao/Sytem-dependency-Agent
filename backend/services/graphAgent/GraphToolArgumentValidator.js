function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

export class GraphToolArgumentValidator {
  invalid(issue) {
    return {
      valid: false,
      args: {},
      issues: [issue]
    };
  }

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
