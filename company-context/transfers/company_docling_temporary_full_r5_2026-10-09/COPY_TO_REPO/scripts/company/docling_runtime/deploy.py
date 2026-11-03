"""Deploy the company app, optionally freeing its old images before rebuilding."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from common import REPO, atomic_text, read_json

COMPOSE = ["docker", "compose", "-f", "compose.yaml", "-f", "compose.docling.yaml"]
STORES = {"postgres": {"/var/lib/postgresql": "cs-innovation_htx-postgres-data"},
          "neo4j": {"/data": "cs-innovation_htx-neo4j-data", "/logs": "cs-innovation_htx-neo4j-logs"},
          "backend": {"/app/data/evidence_uploads": "cs-innovation_evidence_uploads"},
          "memory-worker": {"/app/data/evidence_uploads": "cs-innovation_evidence_uploads"}}
APP_NAMES = ("backend", "memory-worker", "evidence-worker", "frontend")
RECORDS = REPO / "scripts/company/docling_runtime/.runtime-records"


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


def exists(kind, name):
    result = subprocess.run(["podman", kind, "exists", name], cwd=REPO)
    if result.returncode not in (0, 1):
        raise ValueError("Podman could not check the recorded container/image; cleanup stopped.")
    return result.returncode == 0


def image_id(name):
    return output(["podman", "inspect", name, "--format", "{{.Image}}"])


def reclaim_app_images():
    """Record exact app identities before deletion; resume without requiring removed containers."""
    state_path = RECORDS / "reclaim-state.json"
    state = read_json(state_path)
    protected = {image_id(name) for name in ("postgres", "neo4j")}
    if state is None:
        inspect_mounts(STORES)
        containers = {name: image_id(name) for name in APP_NAMES if exists("container", name)}
        if not {"backend", "memory-worker", "frontend"}.issubset(containers):
            raise ValueError("Initial cleanup needs the existing backend, memory-worker and frontend containers to record their image IDs.")
        images = sorted(set(containers.values()))
        state = {"containers": containers, "images": images, "phase": "captured"}
    if not isinstance(state, dict) or state.get("phase") not in {"captured", "reclaimed"}:
        raise ValueError("Invalid cleanup record. Inspect .runtime-records/reclaim-state.json before continuing.")
    if (not set(state.get("containers", {})).issubset(APP_NAMES)
            or not state.get("images") or set(state["images"]) != set(state["containers"].values())
            or any(not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", value) for value in state["images"])):
        raise ValueError("Invalid recorded app container/image identities; cleanup stopped.")
    if protected.intersection(state["images"]):
        raise ValueError("An app uses a database image. Cleanup refuses to remove a protected image.")
    if state["phase"] == "reclaimed":
        print("Resuming after app image removal; database volumes remain attached.", flush=True)
        return
    # Refuse to remove an image used outside this exact four-container application set.
    for image in state["images"]:
        if not exists("image", image):
            continue
        users = set(output(["podman", "ps", "-a", "--filter", "ancestor=" + image, "--format", "{{.Names}}"]).splitlines())
        if users.difference(state["containers"]):
            raise ValueError("A recorded app image is used by another container; cleanup stopped before removal.")
    for name, image in state["containers"].items():
        if exists("container", name):
            if image_id(name) != image:
                raise ValueError(f"Container {name} changed since cleanup was recorded; inspect it before resuming.")
            if name in STORES:
                inspect_mounts({name: STORES[name]})
            elif name == "evidence-worker":
                inspect_mounts({name: STORES["backend"]})
    atomic_text(state_path, json.dumps(state, indent=2))
    print("Taking the app offline and freeing its recorded old images before rebuilding.", flush=True)
    for name in state["containers"]:
        if exists("container", name):
            run(["podman", "stop", name])
            run(["podman", "rm", name])  # No force and no volume removal.
    for image in state["images"]:
        if exists("image", image):
            run(["podman", "rmi", image])  # Podman refuses images still used by containers.
    state["phase"] = "reclaimed"
    atomic_text(state_path, json.dumps(state, indent=2))


def database_backup(backup_root):
    backup = backup_root / ("docling-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    backup.mkdir(parents=True, mode=0o700)
    temporary = backup / "before-docling.dump.partial"
    with temporary.open("wb") as stream:
        run(["podman", "exec", "postgres", "pg_dump", "-p", "5434", "-U", "postgres", "-d", "postgres", "-Fc"], stdout=stream)
    if temporary.stat().st_size == 0:
        raise ValueError("Database backup is empty; migration was not applied.")
    temporary.rename(backup / "before-docling.dump")
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reclaim-app-images", action="store_true",
                        help="Take the app offline and remove only its recorded current images before rebuilding")
    parser.add_argument("--backup-dir", type=Path, default=Path.home() / "company-backups",
                        help="Approved persistent directory for the Postgres backup")
    args = parser.parse_args()
    if sys.platform != "linux":
        raise ValueError("Run on the company Coder host after copying the package files.")
    # Scan active source only; migrations may contain isolated historical data literals.
    forbidden = re.compile(r"GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai")
    source = list((REPO / "backend/app").rglob("*.py")) + list((REPO / "backend").glob("requirements*.txt"))
    if any(forbidden.search(path.read_text(encoding="utf-8")) for path in source):
        raise ValueError("Active provider-specific source remains; reconcile the company baseline before deploying.")
    inspect_mounts({name: STORES[name] for name in ("postgres", "neo4j")})
    if not args.reclaim_app_images:
        if (RECORDS / "reclaim-state.json").exists():
            raise ValueError("An interrupted cleanup exists. Rerun with --reclaim-app-images to resume.")
        inspect_mounts(STORES)
    graphroot = Path(output(["podman", "info", "--format", "{{.Store.GraphRoot}}"])).resolve()
    if graphroot.is_relative_to(Path("/tmp")):
        raise ValueError("Podman graphroot is temporary; preserve and restore the established persistent store first.")
    print(f"Persistent image-store free: {shutil.disk_usage(graphroot).free / 1024**3:.2f} GiB. Normal app builds still need space.", flush=True)
    run(["bash", "scripts/company/docling-runtime.sh", "start"])
    run(COMPOSE + ["config"], stdout=subprocess.DEVNULL)
    backup_root = args.backup_dir.expanduser().resolve()
    if backup_root.is_relative_to(Path("/tmp")):
        raise ValueError("Choose a persistent backup directory; /tmp is reserved for rebuildable conversion files.")
    backup_root.mkdir(parents=True, mode=0o700, exist_ok=True)
    if not args.reclaim_app_images:
        # Normal deployment keeps the old app running until its replacement images build.
        run(COMPOSE + ["build", "--no-cache", "backend", "frontend"])
    psql = ["podman", "exec", "postgres", "psql", "-p", "5434", "-U", "postgres", "-d", "postgres", "-v", "ON_ERROR_STOP=1"]
    active = output(psql + ["-Atc", "SELECT count(*) FROM evidence_ingestion_jobs WHERE status IN ('queued','processing');"])
    resuming = args.reclaim_app_images and (RECORDS / "reclaim-state.json").exists()
    if active != "0" and not resuming:
        raise ValueError("Evidence jobs are queued/running. Let them finish, then rerun this command.")
    if args.reclaim_app_images:
        reclaim_app_images()
    else:
        run(COMPOSE + ["stop", "backend", "memory-worker"])
        if exists("container", "evidence-worker"):
            run(["podman", "stop", "evidence-worker"])
    print("App consumers stopped; Postgres and Neo4j remain running. If this fails, rerun the same command to resume.", flush=True)
    backup = database_backup(backup_root)
    if args.reclaim_app_images:
        # Free image space is now available; the backup must succeed before migration.
        run(COMPOSE + ["build", "--no-cache", "backend", "frontend"])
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
    (RECORDS / "reclaim-state.json").unlink(missing_ok=True)
    print("Deployment commands finished. Backup:", backup)
    print("Upload a NEW document, review it, confirm indexing, then check a cited answer and mixed-source memory draft.")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        if sys.platform != "linux":
            raise ValueError("Run on the company Coder host.")
        import fcntl
        if RECORDS.is_symlink():
            raise ValueError("Private deployment records must not be a symlink.")
        RECORDS.mkdir(parents=True, mode=0o700, exist_ok=True)
        if RECORDS.stat().st_uid != os.getuid() or RECORDS.stat().st_mode & 0o077:
            raise ValueError("Private deployment records must be owned by this user with mode 0700.")
        with (RECORDS / "deployment.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("Another deployment is running; wait for it to finish.")
            main()
    except Exception as error:
        print("STOP:", str(error) if isinstance(error, ValueError) else type(error).__name__, file=sys.stderr)
        print("No volume cleanup or fresh database initialization was performed. Check the failing step before continuing.", file=sys.stderr)
        sys.exit(1)
