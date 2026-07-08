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

Each CSV row creates or updates the source `System` node. If `target_system_id`
is present, the same row also creates or updates one directed `AFFECTS` edge to
an existing Neo4j node or a node planned as a `source_system_id` elsewhere in
the same CSV batch. The current recommended headers are:

```text
source_system_id,source_display_name,source_system_type,source_tier,source_component_kind,source_owner_domain,target_system_id,protocol,interaction_type,impact,propagate,reason
```

Rows without a target are node-only. Rows with a target are node-plus-edge rows
and require `protocol`, `interaction_type`, `impact`, and `propagate`. The
source is the failure source and the target is the affected component; for a
three-tier stack this usually means `database -> app -> web`.

After a successful apply, the frontend calls `refreshAll()` so the graph reloads
from Neo4j.
