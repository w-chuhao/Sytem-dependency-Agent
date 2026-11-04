# Development handover chapter map

`backend.md` tours API routes, services, repositories and workers;
`frontend.md` tours React screens, API clients, hooks and graph logic. Start
with the changed side, then inspect source in `../../backend/` or
`../../frontend/` and its scoped `AGENTS.md`.

These chapters help a new owner find code. Current source and focused tests
decide behavior; company deployment still requires comparison with the live
checkout.

For company-specific contracts also inspect
../../company-context/company_code/: refresh CLI, bounded reachability and
model-selected session context differ from the local backend. The frontend
chapter distinguishes mounted UI from helpers that merely exist in source.
