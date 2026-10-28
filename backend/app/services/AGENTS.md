# Service domain map

Pick a domain before searching files: `graph/` for dependency behavior,
`graph_chat/` and `ai_agent/` for investigation, `ai_model/` for model clients,
`evidence/` for uploads/conversion/search, `memory/` for durable memory,
`knowledge/` for combined retrieval, `csv_import/` for preview/apply,
`telegram/` for channel adapters, and `operational_data/` for its named data.
`shared/` holds cross-domain helpers.

Services coordinate repositories, models and validation. Start from a route
or worker entry point, then open the matching service package. Read
`../../../docs/app/current-flow.md` or `../../../docs/ai-agent-architecture.md`
only when the relevant flow needs more context.
