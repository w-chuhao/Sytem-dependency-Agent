# Tool Safety

## Tool Safety And Audit Shape

Tool-use safety is deterministic and Python-side before execution.

- Reject unknown tools, missing metadata, non-read-only graph tools, malformed
  arguments, blank `systemId` values, and unsupported domains.
- Normalize tool failures into stable statuses such as `invalid_tool_name`,
  `invalid_tool_args`, `missing_required_resolution`, `tool_runtime_error`, and
  `unsupported_domain`.
- Keep `toolTrace` structured with tool name, args summary, status, error type,
  duration, result summary, and selection reason.
- Keep evidence and references structured for frontend display and future
  persistence.
- Keep model-generated database queries out of the execution path.

Prefer generic typed tools that cover families of safe queries instead of a
large number of single-purpose tools or free-form generated queries. Examples:

- `queryDependencyImpact(startSystemId, direction, maxDepth, filters, returnOptions)`
- `searchOperationalEvidence(query, sources, filters, limit)`
- `aggregateOperationalEvents(metric, groupBy, filters, timeRange)`

The model fills the structured arguments. Backend services validate the shape,
enforce limits, and translate the request into Cypher, SQL, OpenSearch DSL,
PromQL, or log-store queries.

When SQL audit persistence expands, store agent runs, tool calls, tool errors,
evidence references, verifier outcomes, and memory references in tables linked
to chat sessions and stable system IDs where available.
