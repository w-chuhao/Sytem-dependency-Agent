function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

export class GraphToolArgumentValidator {
  validate(toolSpec, args) {
    if (!toolSpec) {
      return {
        valid: false,
        args: {},
        issues: ["Tool spec is missing."]
      };
    }

    const expectedArgs = toolSpec.args || {};
    const expectedNames = Object.keys(expectedArgs);

    if (!isPlainObject(args)) {
      return {
        valid: false,
        args: {},
        issues: [`${toolSpec.name} args must be an object.`]
      };
    }

    const unexpectedNames = Object.keys(args).filter(name => !expectedNames.includes(name));
    const issues = unexpectedNames.map(name => `${toolSpec.name} does not accept arg "${name}".`);
    const normalizedArgs = {};

    for (const [name, type] of Object.entries(expectedArgs)) {
      const value = args[name];

      if (type === "string") {
        if (typeof value !== "string") {
          issues.push(`${toolSpec.name}.${name} must be a string.`);
          continue;
        }

        const trimmed = value.trim();
        if (!trimmed) {
          issues.push(`${toolSpec.name}.${name} must be a non-empty string.`);
          continue;
        }

        normalizedArgs[name] = trimmed;
        continue;
      }

      issues.push(`${toolSpec.name}.${name} has unsupported schema type "${type}".`);
    }

    return {
      valid: issues.length === 0,
      args: normalizedArgs,
      issues
    };
  }
}

