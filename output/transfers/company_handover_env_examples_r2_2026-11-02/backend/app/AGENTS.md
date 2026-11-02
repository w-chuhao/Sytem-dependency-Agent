# Backend app map

Start at `main.py` for API assembly. `api/` contains HTTP routes;
`services/` contains domain work; `repositories/` contains database access;
`core/` contains configuration and connections. `evaluation_test/` holds the
document retrieval evaluator, while `evidence_worker.py`, `memory_worker.py`
and `telegram_polling.py` start background adapters.

Follow one request from its route to its service and repository. Search for
that route or symbol first; read `../../docs/app/current-flow.md` for the
larger current flow. Parent `../AGENTS.md` holds backend-wide rules.
