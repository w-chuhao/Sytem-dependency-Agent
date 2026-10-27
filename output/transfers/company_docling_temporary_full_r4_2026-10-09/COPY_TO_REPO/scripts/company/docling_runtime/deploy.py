"""Apply the copied R3 files to the existing company stack; no database bootstrap."""

from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from common import REPO

COMPOSE = ["docker", "compose", "-f", "compose.yaml", "-f", "compose.docling.yaml"]
STORES = {"postgres": {"/var/lib/postgresql": "cs-innovation_htx-postgres-data"},
          "neo4j": {"/data": "cs-innovation_htx-neo4j-data", "/logs": "cs-innovation_htx-neo4j-logs"},
          "backend": {"/app/data/evidence_uploads": "cs-innovation_evidence_uploads"},
          "memory-worker": {"/app/data/evidence_uploads": "cs-innovation_evidence_uploads"}}


def run(command, **kwargs):
    return subprocess.run(command, cwd=REPO, check=True, **kwargs)


def output(command):
    return run(command, capture_output=True, text=True).stdout.strip()


def inspect_mounts(stores):
    for name, expected in stores.items():
        actual = json.loads(output(["podman", "inspect", name]))[0]
        mounts = {item["Destination"]: item.get("Name") for item in actual["Mounts"]}
        if any(mounts.get(destination) != volume for destination, volume in expected.items()):
            raise ValueError(f"Unexpected persistent volume on {name}; deployment stopped without replacing it.")


def main():
    if sys.platform != "linux":
        raise ValueError("Run on the company Coder host after copying the package files.")
    # Scan active source only; migrations may contain isolated historical data literals.
    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    source = list((REPO / "backend/app").rglob("*.py")) + list((REPO / "backend").glob("requirements*.txt"))
    if any(forbidden.search(path.read_text(encoding="utf-8")) for path in source):
        raise ValueError("Active provider-specific source remains; reconcile the company baseline before deploying.")
    inspect_mounts(STORES)
    graphroot = Path(output(["podman", "info", "--format", "{{.Store.GraphRoot}}"])).resolve()
    if graphroot.is_relative_to(Path("/tmp")):
        raise ValueError("Podman graphroot is temporary; preserve and restore the established persistent store first.")
    print(f"Persistent image-store free: {shutil.disk_usage(graphroot).free / 1024**3:.2f} GiB. Normal app builds still need space.", flush=True)
    run(["bash", "scripts/company/docling-runtime.sh", "start"])
    run(COMPOSE + ["config"], stdout=subprocess.DEVNULL)
    # No Torch, Docling or model image is built. Both workers use the normal backend image.
    run(COMPOSE + ["build", "--no-cache", "backend", "frontend"])
    psql = ["podman", "exec", "postgres", "psql", "-p", "5434", "-U", "postgres", "-d", "postgres", "-v", "ON_ERROR_STOP=1"]
    active = output(psql + ["-Atc", "SELECT count(*) FROM evidence_ingestion_jobs WHERE status IN ('queued','processing');"])
    if active != "0":
        raise ValueError("Evidence jobs are queued/running. Let them finish, then rerun this command.")
    backup = Path.home() / "company-backups" / ("docling-r3-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True, mode=0o700)
    database_bytes = int(output(psql + ["-Atc", "SELECT pg_database_size(current_database());"]))
    if shutil.disk_usage(backup).free < database_bytes + 128 * 1024**2:
        raise ValueError("Persistent backup space is insufficient. Free approved home storage before deployment; no data was removed.")
    run(COMPOSE + ["stop", "backend", "memory-worker"])
    exists = subprocess.run(["podman", "container", "exists", "evidence-worker"], cwd=REPO).returncode == 0
    if exists:
        run(["podman", "stop", "evidence-worker"])
    print("Application stopped for backup/migration. If a later step fails, resolve it and rerun this command.", flush=True)
    dump = backup / "before-docling.dump"
    with dump.open("wb") as stream:
        run(["podman", "exec", "postgres", "pg_dump", "-p", "5434", "-U", "postgres", "-d", "postgres", "-Fc"], stdout=stream)
    if dump.stat().st_size == 0:
        raise ValueError("Database backup is empty; migration was not applied.")
    with (REPO / "backend/migrations/20261008_docling_preparation.sql").open("rb") as stream:
        run(["podman", "exec", "-i", "postgres", "psql", "-p", "5434", "-U", "postgres", "-d", "postgres", "-v", "ON_ERROR_STOP=1"], stdin=stream)
    run(COMPOSE + ["up", "-d", "--force-recreate", "--no-deps", "backend", "memory-worker", "evidence-worker", "frontend"])
    inspect_mounts({**STORES, "evidence-worker": STORES["backend"]})
    ids = [output(["podman", "inspect", name, "--format", "{{.Image}}"])
           for name in ["backend", "memory-worker", "evidence-worker"]]
    if len(set(ids)) != 1:
        raise ValueError("Backend and both workers must use the same rebuilt application image.")
    # Verify loopback reachability from the actual host-network evidence worker, without logging the key.
    run(["podman", "exec", "evidence-worker", "python", "-c",
         "from app.core.config import get_settings; import httpx; s=get_settings(); "
         "r=httpx.get(s.docling_url+'/health',headers={'X-Api-Key':s.docling_api_key},trust_env=False,timeout=10); "
         "r.raise_for_status(); assert r.json()['basicReady']; print('PASS: evidence worker reaches ready converter')"])
    print("Deployment commands finished. Backup:", backup)
    print("Upload a NEW document, review it, confirm indexing, then check a cited answer and mixed-source memory draft.")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except Exception as error:
        print("STOP:", str(error) if isinstance(error, ValueError) else type(error).__name__, file=sys.stderr)
        print("No volume cleanup or fresh database initialization was performed. Check the failing step before continuing.", file=sys.stderr)
        sys.exit(1)
