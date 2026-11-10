# 07. Restart services, recover from failures, and plan rollback

[Setup index](README.md) | [Company operations reference](../company/operations.md)

## Stop and restart the workspace without deleting data

From the same verified company checkout and persistent Podman store:

```sh
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
docker compose up -d --no-deps postgres neo4j opensearch
docker compose up -d --no-deps backend
curl --fail http://127.0.0.1:8000/health
docker compose up -d --no-deps memory-worker
docker compose up -d --no-deps evidence-worker
docker compose up -d --no-deps frontend
```

Before starting consumers, ensure the retained OpenSearch CA and benchmark fixture are still regular files. If the server/certificate was replaced, re-establish CA trust and mounts using chapter 05. Verify database/service readiness between commands, then run a direct graph/search check. If PDF weights were lost with `/tmp`, restore them separately; basic `start` does not recreate their approved source distribution.

For a planned stop, stop application consumers first, then stateful services if needed, and stop the converter:

```sh
docker compose stop frontend backend memory-worker evidence-worker
docker compose stop opensearch neo4j postgres
bash scripts/company/docling-runtime.sh stop
```

Keep volumes and runtime records. A stop/start is different from a source update or env change.

## Decide what to restart or rebuild after a change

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
| Compatible chunk/extraction/embedding changes after code deployment | Installed stored-document refresh preview/apply on stored sources; no routine restart, clearing or re-upload |
| Pending stored-document refresh search projection | Rerun the same refresh command; successful Postgres work remains saved |
| Saved document review on an active source | Preview/apply stored-document refresh on the indexed child source; metadata save alone does not reindex |
| Optional ranking switch or reranker endpoint only | Recreate configured consumers; no extraction, SQL or mapping migration |

For source updates, follow [code rebuild and recreation commands](../code-changes.md#1-rebuild-after-code-changes-including-when-disk-space-is-limited).
For env-only changes and stale stateless containers, use the
[environment-change procedure](../company/operations.md#3-apply-configuration-changes-and-replace-stale-containers).

## Find troubleshooting steps for the current problem

Use the [operations symptom guide](../company/operations.md#7-find-the-next-check-for-a-specific-problem) to
choose the next check. Detailed procedures live in [Docling recovery](04-docling-installation-and-recovery.md#6-recover-a-stopped-or-unavailable-converter),
[OpenSearch setup and repair](05-opensearch.md), and [retained-store inspection](03-company-containers-and-databases.md#4a-inspect-and-start-an-existing-postgresql-18-database).

## Handle storage pressure without deleting application data

Stored-document refresh uses persistent `.rag-refresh/` caches and private old-chunk snapshots
under the upload volume. Include them in capacity/retention planning; they are
separate from disposable Docling `/tmp` software and from OpenSearch server data.
Do not delete them as part of recovering the temporary converter. See
[refresh commands and failure handling](../company/operations.md#understand-stored-document-refresh-and-handle-failures).

Check `df -h`, `podman system df`, the known converter temporary root, and approved pip/npm cache locations. Persistent image storage and temporary conversion storage are separate budgets. A converter `rebuild` renames the old runtime and can increase usage; it is not a cleanup command.

Review narrow removable caches/stopped project artifacts only with the resource owner. Do not use volume prune, `down -v`, `podman system reset`, broad `image prune -a`, or manual deletion inside graphroot. Do not remove approved offline model sources just because the current runtime has copied them.

## Back up data and roll back code or search settings

Maintain a tested company backup/restore procedure covering Postgres, Neo4j and original uploads, plus private configuration access and version compatibility. Take a backup before schema/data changes; a named volume is not a backup. Runtime lock files are not model weights. OpenSearch is rebuildable from intact authoritative records but cannot restore missing application metadata/review history.

For code rollback restore reviewed backup files, rebuild/recreate the affected consumers and repeat smoke tests. For retrieval rollback set `EVIDENCE_SEARCH_BACKEND=postgres` privately and recreate the affected consumers, retaining search indexes and data. Database changes require their own compatible restore/rollback plan.

Historical `fresh-setup.sh --clear-databases` explicitly destroys application records/graph while preserving volume identities/uploads; it is not a routine setup or recovery step. The older volume-deleting `--reset-project` is superseded and rejected. Interrupted clearing can resume because its persisted intent survives retries, so inspect private setup progress before rerunning a previously interrupted setup.
