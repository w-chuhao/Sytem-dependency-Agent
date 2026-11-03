# AI investigation service map

This package owns the bounded, read-only tool workflow. Start at the caller in
`../graph_chat/`, then inspect the matching orchestration, tool and verifier
module here. Model clients live in `../ai_model/`; graph and evidence queries
remain in their service/repository owners.

For tool contracts, routing and safety, read only the needed chapter through
`../../../../docs/ai-agent-architecture.md`. Check tool traces, grounded
IDs, scope, citations and unsupported/write blocking in focused tests.
