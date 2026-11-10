# CSV Import Flow


Frontend files:

```text
frontend/src/components/ImportWorkspace.tsx
frontend/src/hooks/useCsvImport.ts
frontend/src/api/graphApi.ts
```

Backend files:

```text
backend/app/api/import_routes.py
backend/app/services/csv_import/csv_import_service.py
backend/app/services/csv_import/csv_import_fields.py
```

The import route is:

```http
POST /api/import/csv
```

It accepts JSON:

```json
{ "csvText": "...", "filename": "systems.csv", "apply": false }
```

It also accepts `text/csv` or `text/plain` bodies with `filename` and `apply`
query parameters.

Import behavior:

```text
apply: false -> preview rows and return validation issues
apply: true  -> persist valid node and dependency rows to Neo4j
```

Each CSV row creates or updates the source `System` node. If `target_node_name`
is present, the row also creates or updates one directed `AFFECTS` edge. Targets
can resolve to Neo4j nodes, nodes planned elsewhere in the batch, or new nodes
when a target type is supplied. The canonical headers are:

```text
source_node_name,source_node_type,target_node_name,target_node_type,propagate
```

Rows without a target are node-only. Rows with a target are node-plus-edge rows
and require a strict boolean `propagate`. Existing targets may omit type; new
targets require `Internal` or `External`. Exact/normalized names and one unique
typo within two edits resolve automatically. Ambiguous or partial matches block
apply and show candidates. The source is the failure source and the target is
the affected component.

After a successful apply, the frontend calls `refreshAll()` so the graph reloads
from Neo4j.
