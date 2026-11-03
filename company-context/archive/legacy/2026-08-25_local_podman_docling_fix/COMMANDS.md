# Commands

## Move existing Podman storage while preserving named volumes

Run these while Podman still points to its old graph root:

```bash
cd ~/projects/cs-innovation
docker compose down --remove-orphans

mkdir -p /tmp/coder-podman-volume-backups
podman volume export cs-innovation_htx-postgres-data | gzip > /tmp/coder-podman-volume-backups/postgres-data.tar.gz
podman volume export cs-innovation_htx-neo4j-data | gzip > /tmp/coder-podman-volume-backups/neo4j-data.tar.gz
podman volume export cs-innovation_htx-neo4j-logs | gzip > /tmp/coder-podman-volume-backups/neo4j-logs.tar.gz
ls -lh /tmp/coder-podman-volume-backups
podman system reset -f
```

Copy `podman/storage.conf` to `~/.config/containers/storage.conf`, preserving
the existing `runroot` value if it differs. Open a new terminal and verify:

```bash
podman info --format '{{.Store.GraphRoot}}'
df -h /tmp/coder-podman-storage
```

Restore the volumes:

```bash
podman volume create cs-innovation_htx-postgres-data
gunzip -c /tmp/coder-podman-volume-backups/postgres-data.tar.gz | podman volume import cs-innovation_htx-postgres-data -

podman volume create cs-innovation_htx-neo4j-data
gunzip -c /tmp/coder-podman-volume-backups/neo4j-data.tar.gz | podman volume import cs-innovation_htx-neo4j-data -

podman volume create cs-innovation_htx-neo4j-logs
gunzip -c /tmp/coder-podman-volume-backups/neo4j-logs.tar.gz | podman volume import cs-innovation_htx-neo4j-logs -
```

## Initial full build

```bash
cd ~/projects/cs-innovation
docker compose build --no-cache
docker compose up -d --force-recreate
docker compose ps
```

## Verify Docling

```bash
docker exec backend python -c "
import torch
from docling.chunking import HybridChunker
from docling.document_converter import DocumentConverter
print('Torch:', torch.__version__)
print('Docling imports: OK')
"
curl http://127.0.0.1:8000/health
docker compose logs --tail=100 backend memory-worker
```

## Fast backend-only rebuild

Use after changing backend Python files, `backend/requirements.txt`, or the
backend Dockerfile. It preserves named volumes and does not rebuild frontend:

```bash
cd ~/projects/cs-innovation
docker compose down
docker compose build backend
docker compose up -d
```

For a frontend change too, replace `docker compose build backend` with
`docker compose build`.
