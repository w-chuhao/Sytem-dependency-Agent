# Company app reference map

`main.py` starts FastAPI; `api/` owns routes, `services/` domain behavior,
`repositories/` database access and `core/` settings/connections.
`evidence_worker.py` and `memory_worker.py` are worker entry points;
`rag_refresh.py` is a stored-document command where merged into the company
baseline. `evaluation_test/` holds retrieval evaluation code.

This is a reference snapshot. Follow one route or worker into its service and
repository, then compare the live checkout and the relevant transfer before
assuming the file is deployed. Parent `../AGENTS.md` has company rules.
