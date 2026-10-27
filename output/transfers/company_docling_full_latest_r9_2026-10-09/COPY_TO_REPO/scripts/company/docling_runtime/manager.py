"""Explicit lifecycle for disposable conversion only; never operates on app volumes."""

import argparse
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time

from common import PORT, REPO, atomic_text, digest, read_json, runtime_environment, source_fingerprint
from install import ensure_runtime, probe
from smoke import request, smoke

HERE = Path(__file__).resolve().parent
RECORDS = HERE / ".runtime-records"
CONFIG = RECORDS / "runtime.env"


def private_directory(path):
    if path.is_symlink():
        raise ValueError("Refusing a symlink runtime/records directory.")
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.stat()
    if info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Runtime/records directory must be owned by this user with mode 0700.")


def temporary_root():
    # Fixed direct child of /tmp: no user-provided recursive-delete target.
    root = Path("/tmp") / f"cs-innovation-docling-{os.getuid()}"
    private_directory(root)
    if root.resolve().parent != Path("/tmp").resolve():
        raise ValueError("Runtime must stay directly under /tmp.")
    return root


def process_identity(pid):
    try:
        data = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        if data[0] == "Z":
            return None
        return data[19]  # Linux starttime; PID reuse must never target an unrelated process.
    except (OSError, IndexError):
        return None


def running(marker):
    return bool(marker and marker.get("start") and process_identity(marker["pid"]) == marker["start"])


def config_token():
    if CONFIG.is_symlink():
        raise ValueError("Refusing symlink runtime configuration.")
    if CONFIG.exists():
        info = CONFIG.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise ValueError("Private runtime.env must be owned by this user with mode 0600.")
        entries = dict(line.split("=", 1) for line in CONFIG.read_text().splitlines() if "=" in line)
        token = entries.get("DOCLING_API_KEY", "")
        if len(token) < 32:
            raise ValueError("Runtime authentication configuration is incomplete.")
        return token
    token = secrets.token_hex(32)
    atomic_text(CONFIG, "EVIDENCE_CONVERSION_ENGINE=docling\nDOCLING_BACKEND=http\n"
                f"DOCLING_URL=http://127.0.0.1:{PORT}\nDOCLING_VERSION=2.92.0\n"
                "DOCLING_TIMEOUT_SECONDS=610\nDOCLING_HTTP_RUNTIME=company-temporary-python-r3\n"
                f"DOCLING_API_KEY={token}\n")
    return token


def stop(root):
    marker = read_json(root / "service.json")
    if running(marker):
        os.kill(marker["pid"], signal.SIGTERM)
        for _ in range(100):
            if not running(marker):
                break
            time.sleep(0.1)
        if running(marker):
            raise ValueError("Converter did not stop gracefully; inspect it before rebuilding. No unrelated PID was killed.")
    (root / "service.json").unlink(missing_ok=True)


def start(root, token):
    marker = read_json(root / "service.json")
    if running(marker):
        if marker.get("sourceFingerprint") != source_fingerprint():
            raise ValueError("Runtime source changed. Run stop, then start to load the copied code; dependencies will be reused.")
        health = request("/health", token)
        if health.get("instance") != marker["instance"] or not health.get("basicReady"):
            raise ValueError("Existing converter is not ready. Inspect status; use stop/start to retry.")
        print("Reusing the running converter.")
        return
    with socket.socket() as listener:
        if sys.platform == "linux":
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            listener.bind(("127.0.0.1", PORT))
        except OSError:
            raise ValueError("Port 5001 is occupied. No process was stopped; resolve the conflict first.")
    python = ensure_runtime(root, RECORDS)
    instance = secrets.token_hex(16)
    # Credentials are read from persistent CONFIG, never passed on the command line or saved in /tmp.
    with (root / "service.log").open("ab") as log:
        process = subprocess.Popen([str(python), "-B", str(HERE / "service.py"), str(root), str(CONFIG), instance],
                                   env=runtime_environment(root), stdin=subprocess.DEVNULL,
                                   stdout=log, stderr=log, start_new_session=True)
    marker = {"pid": process.pid, "start": process_identity(process.pid), "instance": instance,
              "sourceFingerprint": source_fingerprint()}
    atomic_text(root / "service.json", json.dumps(marker))
    print("Checking offline CPU imports and basic document conversion through HTTP...", flush=True)
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline and process.poll() is None:
        try:
            health = request("/health", token)
            if health.get("instance") == instance and health.get("basicReady"):
                print("Ready: MD/HTML/DOCX verified. PDF/OCR models:", "loaded (quality still needs sample checks)" if health["pdfReady"] else "unavailable")
                return
        except (OSError, ValueError):
            pass
        time.sleep(1)
    stop(root)
    raise ValueError("Converter startup/readiness failed. See temporary service.log; no application data was changed.")


def provision_models(root, source):
    source = source.resolve(strict=True)
    if not source.is_dir() or source == root or source.is_relative_to(root):
        raise ValueError("Supply an approved model directory outside this runtime; files are copied only into /tmp.")
    files = list(source.rglob("*"))
    if any(path.is_symlink() for path in files):
        raise ValueError("Model source must contain regular files/directories, not symbolic links.")
    if not (source / "EasyOcr").is_dir():
        raise ValueError("Model directory needs the Docling layout/TableFormer structure and EasyOcr weights.")
    required = sum(path.stat().st_size for path in files if path.is_file())
    if shutil.disk_usage(root).free < required + 1024**3:
        raise ValueError("Insufficient temporary space for supplied model weights.")
    staging = root / ("models-staging-" + secrets.token_hex(4))
    shutil.copytree(source, staging)
    probe(root / ".venv/bin/python", root, staging)
    manifest = {str(path.relative_to(staging)): digest(path)
                for path in sorted(staging.rglob("*")) if path.is_file()}
    (root / "models-manifest.json").unlink(missing_ok=True)
    if (root / "models").exists():
        (root / "models").rename(root / ("models-retired-" + secrets.token_hex(4)))
    staging.rename(root / "models")
    atomic_text(root / "models-manifest.json", json.dumps(manifest, sort_keys=True))
    atomic_text(RECORDS / "models-manifest.json", json.dumps(manifest, sort_keys=True, indent=2))
    print("Offline model loading passed. No model source/download route is assumed; restore models after /tmp loss.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "status", "smoke", "stop", "rebuild", "models"])
    parser.add_argument("source", nargs="?", type=Path)
    args = parser.parse_args()
    if sys.platform != "linux":
        parser.error("Run this launcher on the company Linux Coder host.")
    import fcntl
    os.umask(0o077)
    private_directory(RECORDS)
    with (RECORDS / "lifecycle.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another runtime operation is in progress; wait for it to finish.")
        root = temporary_root()
        if args.action == "stop":
            stop(root)
            print("Converter stopped; dependencies, persistent uploads and databases retained.")
            return
        token = config_token()
        if args.action == "status":
            marker = read_json(root / "service.json")
            if not running(marker):
                print("Stopped or temporary runtime lost. Run docling-runtime.sh start.")
                return 1
            health = request("/health", token)
            if health.get("instance") != marker["instance"]:
                raise ValueError("Port/process identity mismatch.")
            print(json.dumps(health, indent=2))
            return 0 if health.get("basicReady") else 1
        if args.action == "rebuild":
            stop(root)
            # No recursive deletion: rename only our verified private directory for rollback.
            retired = root.with_name(root.name + "-retired-" + secrets.token_hex(4))
            root.rename(retired)
            print("Previous disposable runtime retained at", retired)
            root = temporary_root()
        if args.action == "models":
            if args.source is None:
                parser.error("models requires a path to approved Docling weights")
            stop(root)
            ensure_runtime(root, RECORDS)
            provision_models(root, args.source)
        start(root, token)
        if args.action == "smoke":
            smoke(token)


if __name__ == "__main__":
    try:
        sys.exit(main() or 0)
    except KeyboardInterrupt:
        print("Interrupted. Re-run start to resume setup; persistent data is unchanged.")
        sys.exit(1)
    except Exception as error:
        # Avoid exposing URL-bearing urllib/pip errors or environment values.
        print("ERROR:", str(error) if isinstance(error, ValueError) else type(error).__name__ + "; check runtime status and temporary disk/quota.")
        sys.exit(1)
