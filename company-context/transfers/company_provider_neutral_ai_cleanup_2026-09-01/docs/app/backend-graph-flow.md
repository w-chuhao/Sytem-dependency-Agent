# Backend Graph Flow

## Graph API Flow

Route file:

```text
backend/app/api/graph_routes.py
```

Service file:

```text
backend/app/services/graph/dependency_graph_service.py
```

Repository files:

```text
backend/app/repositories/neo4j_graph_repository.py
backend/app/repositories/graph_queries.py
```

The graph routes validate request shape and delegate to `GraphService`.
`GraphService` validates graph payload semantics and delegates Neo4j work to the
repository. Cypher stays in `graph_queries.py`.

Current graph endpoints:

```http
POST /api/graph/systems
GET  /api/graph/systems
GET  /api/graph/affected/{system_id}
GET  /api/graph/root-causes/{system_id}
GET  /api/graph/downstream/{system_id}
GET  /api/graph/edges/protocol/{protocol}
GET  /api/graph/systems/type/{system_type}
GET  /api/graph/full
```


## System Reference Resolution

Implementation:

```text
backend/app/services/graph/system_reference_resolver.py
```

The resolver maps approximate user text to real Neo4j `systemId` values using:

- repository-backed candidates
- exact and normalized matching
- token-overlap scoring
- optional AI-model reranking over real shortlisted IDs

Possible statuses include:

```text
resolved
ambiguous
not_found
new_node
```

If a reference cannot be resolved safely, the agent asks for clarification
instead of guessing.
