# 07. Restart, recover, update, and maintain

[Setup index](README.md) | [Company operations reference](../company/operations.md)

## Ordinary workspace restart

From the same verified company checkout and persistent Podman store:

```sh
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
docker compose up -d --no-deps postgres neo4j opensearch
docker compose up -d --no-deps backend
curl --fail http://127.0.0.1:8000/health
docker compose up -d --no-deps memory-worker evidence-worker frontend
```

Before starting consumers, ensure the retained OpenSearch CA and benchmark fixture are still regular files. If the server/certificate was replaced, re-establish CA trust and mounts using chapter 05. Verify database/service readiness between commands, then run a direct graph/search check. If PDF weights were lost with `/tmp`, restore them separately; basic `start` does not recreate their approved source distribution.

For a planned stop, stop application consumers first, then stateful services if needed, and stop the converter:

```sh
docker compose stop frontend backend memory-worker evidence-worker
docker compose stop opensearch neo4j postgres
bash scripts/company/docling-runtime.sh stop
```

Keep volumes and runtime records. A stop/start is different from a source update or env change.

## Change-specific restart rules

| Changed | Required action |
| --- | --- |
| Backend/worker Python baked into shared image | Build backend once; recreate API and both workers |
| Frontend source or compiled `VITE_*` values | Build frontend; recreate frontend; verify browser API paths |
| Private app environment only | Recreate affected consumers; no image build needed |
| Docling runtime Python source | Manager `stop`, then `start` |
| Docling dependency specification/interpreter | Review saved lock compatibility; managed rebuild if appropriate |
| Docling token/runtime env recreated | Recreate app consumers that loaded the old file |
| SQL schema | Backup and reviewed migration; recreation alone does not apply SQL |
| Missed OpenSearch projection | Backfill after fixing root cause; no database reset |
| Compatible chunk/extraction/embedding changes after code deployment | Installed R30 preview/apply on stored sources; no routine restart, clearing or re-upload |
| Pending R30 search projection | Rerun the same refresh command; successful Postgres work remains saved |

For source updates, compare/merge the reviewed files and preserve company Dockerfiles, private configuration and all named volumes. Build with the approved CA/Nexus environment, then recreate consumers one at a time:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
curl --fail http://127.0.0.1:8000/health
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
podman inspect backend memory-worker evidence-worker --format '{{.Name}} {{.Image}}'
```

`--no-cache` costs disk/time; use the matching transfer's instructions or evidence of stale cache to decide whether routine builds can retain cache. A new image with an old running worker is an incomplete deployment.

For env-only changes use the recreation commands without a build. If Podman Compose 1.0.6 merely restarts an old stateless container, verify that specific container's identity, then stop/remove **only it** and run `up -d --no-deps SERVICE`. Do not remove database containers/volumes to work around stale app env. Recheck effective non-secret settings rather than printing full environments.

## Recovery decision table

| Observation | What to do |
| --- | --- |
| `/tmp` runtime vanished | Re-export approved host CA/Nexus settings; run Docling `start`, `smoke`, and restore models |
| Converter busy/not ready | Inspect owned process/log and resource limits; managed stop/start; check job attempts |
| Port 5001 occupied | Identify owner; do not kill arbitrary Python processes |
| Saved dependency lock mismatch | Compare interpreter/source/requirements; preserve records and obtain reviewed compatible state |
| Pip TLS/auth/wheel failure | Restore company trust/auth or request missing pinned wheel; do not disable TLS/change registry |
| OpenSearch CA `IsADirectoryError` | Stop affected consumer, repair exact host regular-file bind source, recreate consumer |
| OpenSearch missing index/HTTP 404 | Verify configured name; count active Postgres data; run projection backfill |
| Memory backfill import cycle | Verify R24 lazy export; rebuild shared consumers before retrying |
| Search silently uses Postgres | Inspect mode and OpenSearch error/CA/dimension settings; require intended diagnostics |
| Job stays queued | Inspect evidence-worker, shared upload path, converter readiness and claim/retry state |
| Wrong/absent PostgreSQL cluster | Inspect actual retained volume/graphroot/version; restore known data instead of initializing empty replacement |
| Neo4j password rejected | Confirm attached store and stored credential; env edit does not rotate password |
| Nested UUID/date JSONB error | Verify session JSON R1 patch/version; no data clearing |
| Chat 200 but empty UI | Correlate payload, browser errors, trace and source/image identity |

## Storage pressure

R30 refresh uses persistent `.rag-refresh/` caches and private old-chunk snapshots
under the upload volume. Include them in capacity/retention planning; they are
separate from disposable Docling `/tmp` software and from OpenSearch server data.
Do not delete them as part of recovering the temporary converter. See
[refresh commands and failure handling](../company/operations.md#stored-document-refresh-r30).

Check `df -h`, `podman system df`, the known converter temporary root, and approved pip/npm cache locations. Persistent image storage and temporary conversion storage are separate budgets. A converter `rebuild` renames the old runtime and can increase usage; it is not a cleanup command.

Review narrow removable caches/stopped project artifacts only with the resource owner. Do not use volume prune, `down -v`, `podman system reset`, broad `image prune -a`, or manual deletion inside graphroot. Do not remove approved offline model sources just because the current runtime has copied them.

## Backup and rollback

Maintain a tested company backup/restore procedure covering Postgres, Neo4j and original uploads, plus private configuration access and version compatibility. Take a backup before schema/data changes; a named volume is not a backup. Runtime lock files are not model weights. OpenSearch is rebuildable from intact authoritative records but cannot restore missing application metadata/review history.

For code rollback restore reviewed backup files, rebuild/recreate the affected consumers and repeat smoke tests. For retrieval rollback set `EVIDENCE_SEARCH_BACKEND=postgres` privately and recreate the affected consumers, retaining search indexes and data. Database changes require their own compatible restore/rollback plan.

Historical `fresh-setup.sh --clear-databases` explicitly destroys application records/graph while preserving volume identities/uploads; it is not a routine setup or recovery step. The older volume-deleting `--reset-project` is superseded and rejected. Interrupted clearing can resume because its persisted intent survives retries, so inspect private setup progress before rerunning a previously interrupted setup.
