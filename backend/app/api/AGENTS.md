# API route map

Choose the route file by request: `graph_routes.py` for graph reads/writes,
`graph_ai_routes.py` for graph chat, `import_routes.py` for CSV import,
`evidence_routes.py` for uploads/search, `knowledge_routes.py` for shared
knowledge search, and `telegram_routes.py` for the channel adapter.

Routes validate request shape and map domain errors to HTTP responses. Follow
the delegated service before changing behavior; keep persistence and Cypher
outside this folder. Route behavior is covered under `../../tests/`.
