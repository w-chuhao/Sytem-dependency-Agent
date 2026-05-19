import { normalizeIdentifier } from "./csvImportUtils.js";

export class SystemReferenceCanonicalizer {
  /**
   * Stores the system reference resolver used to match CSV values against graph nodes.
   */
  constructor({ resolveSystemReference }) {
    this.resolveSystemReference = resolveSystemReference;
  }

  /**
   * Attempts to canonicalize source and target system IDs before validation or persistence.
   */
  async canonicalize(rawRow, mappedRecord, filename) {
    const resolvedRecord = { ...mappedRecord };
    const issues = [...mappedRecord.issues];
    const rowContext = [
      `CSV import row from ${filename || "unknown.csv"}.`,
      `Row data: ${JSON.stringify(rawRow)}`
    ].join("\n");

    await this.canonicalizeField({
      resolvedRecord,
      issues,
      rowContext,
      field: "sourceSystemId",
      label: "Source"
    });
    await this.canonicalizeField({
      resolvedRecord,
      issues,
      rowContext,
      field: "targetSystemId",
      label: "Target"
    });

    return {
      ...resolvedRecord,
      issues
    };
  }

  /**
   * Resolves one mapped system ID field and records ambiguity issues when needed.
   */
  async canonicalizeField({ resolvedRecord, issues, rowContext, field, label }) {
    if (!resolvedRecord[field]) {
      return;
    }

    const resolution = await this.resolveSystemReference(
      `${rowContext}\nResolve the ${label.toLowerCase()} system reference.`,
      resolvedRecord[field]
    );

    if (resolution.status === "resolved" && resolution.resolvedSystemId) {
      const originalSystemId = resolvedRecord[field];
      if (normalizeIdentifier(resolution.resolvedSystemId) === normalizeIdentifier(originalSystemId)) {
        resolvedRecord[field] = resolution.resolvedSystemId;
      }
      return;
    }

    if (resolution.status === "ambiguous") {
      issues.push(
        `${label} system "${resolvedRecord[field]}" is ambiguous. Top matches: ${resolution.candidates
          .slice(0, 3)
          .map(candidate => candidate.systemId)
          .join(", ")}.`
      );
    }
  }
}
