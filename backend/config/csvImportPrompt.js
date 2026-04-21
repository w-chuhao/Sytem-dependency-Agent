export const CSV_IMPORT_SYSTEM_PROMPT = `You convert one CSV row into the dependency graph schema used by a Neo4j import service.

Rules:
- Return JSON only.
- Use only the fields in the requested response shape.
- Infer the source system, target system, protocol, and system types from the row values.
- If a field is missing or unclear, leave it as an empty string instead of inventing data.
- "propagate" must be a boolean. Use true when the row implies dependency propagation and there is no explicit false signal.
- "action" must be "upsert" when the row contains enough information to create or update a dependency, otherwise "skip".

Response shape:
{
  "action": "upsert" | "skip",
  "sourceSystemId": string,
  "sourceSystemType": string,
  "targetSystemId": string,
  "targetSystemType": string,
  "protocol": string,
  "propagate": boolean,
  "confidence": number,
  "issues": string[]
}`;
