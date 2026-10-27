"""Nexus-only setup with process-local TLS repair and a persistent version lock."""

import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

from common import atomic_text, digest, read_json, runtime_environment

HERE = Path(__file__).resolve().parent


def pip_config(key):
    result = subprocess.run([sys.executable, "-m", "pip", "config", "get", key],
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def nexus_environment(root):
    # Capture file-based settings BEFORE disabling config loading. Never modify pip.conf.
    env = dict(os.environ)
    for variable, setting in [("PIP_INDEX_URL", "index-url"), ("PIP_EXTRA_INDEX_URL", "extra-index-url"),
                              ("PIP_CERT", "cert"), ("PIP_CLIENT_CERT", "client-cert"),
                              ("PIP_PROXY", "proxy")]:
        value = env.get(variable) or pip_config("install." + setting) or pip_config("global." + setting)
        if value:
            env[variable] = value
    env.setdefault("PIP_INDEX_URL", "https://nexus.ngine.htd.gov.sg/repository/public-pypi-pxy/simple/")
    env.setdefault("PIP_CERT", env.get("SSL_CERT_FILE", ""))
    if not env["PIP_CERT"]:
        env.pop("PIP_CERT")
    for value in [env["PIP_INDEX_URL"], *env.get("PIP_EXTRA_INDEX_URL", "").split()]:
        url = urlsplit(value)
        if url.scheme != "https" or not (url.hostname == "nexus.ngine.htd.gov.sg" or
                                        (url.hostname or "").endswith(".nexus.ngine.htd.gov.sg")):
            raise ValueError("Package index must use HTTPS company Nexus; configured values withheld.")
    for variable in ["PIP_TRUSTED_HOST", "PIP_FIND_LINKS", "PIP_NO_INDEX", "PIP_TARGET", "PIP_PREFIX",
                     "PIP_USER", "PIP_ROOT", "PYTHONPATH", "PYTHONHOME"]:
        env.pop(variable, None)
    # Retain original HOME for proxy/auth helpers, but redirect every library/build cache.
    env.update({key: value for key, value in runtime_environment(root).items() if key != "HOME"})
    env.update({"PIP_CONFIG_FILE": os.devnull, "PIP_NO_CACHE_DIR": "1", "PIP_DISABLE_PIP_VERSION_CHECK": "1"})
    return env


def failure_message(output):
    lower = output.lower()
    if any(word in lower for word in ["no space left", "disk quota", "errno 28", "errno 122"]):
        return "Temporary storage/quota exhausted. Free approved temporary space; persistent data was not changed."
    if any(word in lower for word in ["certificate", "sslerror", "tls"]):
        return "TLS verification failed. Check the existing company PIP_CERT/SSL_CERT_FILE configuration."
    if any(word in lower for word in ["401", "403", "unauthorized", "forbidden"]):
        return "Nexus authentication failed. Restore approved authentication in the current shell/config."
    if any(word in lower for word in ["no matching distribution", "could not find a version"]):
        return "A pinned package/wheel is unavailable for this Python/architecture in Nexus. No version was substituted."
    return "Dependency setup failed. Check Nexus access, compatible Python wheels and temporary disk quota."


def checked(command, env, timeout=3600):
    result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        # Pip output may contain authenticated URLs; never echo or persist it.
        raise ValueError(failure_message(result.stdout + result.stderr))
    return result.stdout


def probe(python, root, models=None):
    command = [str(python), str(HERE / "probe.py")]
    if models:
        command.append(str(models))
    result = subprocess.run(command, env=runtime_environment(root), capture_output=True, text=True, timeout=600)
    if result.returncode:
        raise ValueError("Offline dependency/CPU/model loading failed. Check pinned dependencies or supplied model weights.")
    return json.loads(result.stdout.strip().splitlines()[-1])


def ensure_runtime(root, records):
    if sys.version_info < (3, 10):
        raise ValueError("Use Python >=3.10 with venv support; 3.13 is the company baseline.")
    specification = {"requirements": digest(HERE / "requirements.txt"), "python": sys.version.split()[0],
                     "machine": platform.machine(), "system": platform.system()}
    fingerprint = hashlib.sha256(json.dumps(specification, sort_keys=True).encode()).hexdigest()
    python = root / ".venv/bin/python"
    marker = read_json(root / "installed.json")
    record = read_json(records / "environment.json")
    if marker and marker.get("fingerprint") != fingerprint:
        raise ValueError("Runtime specification changed. Run docling-runtime.sh rebuild.")
    if marker and python.exists():
        inventory = probe(python, root)
        if inventory == marker["inventory"]:
            return python
        raise ValueError("Installed runtime changed. Run docling-runtime.sh rebuild.")
    free = shutil.disk_usage(root).free / 1024**3
    print(f"Temporary filesystem free: {free:.1f} GiB; actual workspace quota may be lower.", flush=True)
    if free < 12:
        raise ValueError("Need at least 12 GiB reported temporary free space for the tested Torch distribution.")
    env = nexus_environment(root)
    atomic_text(root / "installing.txt", fingerprint)
    if not python.exists():
        checked([sys.executable, "-m", "venv", str(root / ".venv")], env)
    arguments = [str(python), "-m", "pip", "install", "--only-binary=:all:", "--no-cache-dir",
                 "-r", str(HERE / "requirements.txt")]
    if record:
        if record["fingerprint"] != fingerprint:
            raise ValueError("Saved dependency lock uses a different Python/architecture/specification. Review records before replacing it.")
        lock = records / "requirements-installed.txt"
        if digest(lock) != record["lockSha256"]:
            raise ValueError("Saved dependency lock checksum mismatch.")
        arguments += ["-r", str(lock)]
    print("Installing pinned dependencies from company Nexus (TLS verified; URLs withheld)...", flush=True)
    checked(arguments, env)
    checked([str(python), "-m", "pip", "check"], env)
    inventory = probe(python, root)
    if not all(re.fullmatch(r"[A-Za-z0-9_.-]+==[A-Za-z0-9_.+!-]+", line) for line in inventory["packages"]):
        raise ValueError("Unexpected dependency metadata; refusing to save an unsafe lock.")
    if record and inventory != record["inventory"]:
        raise ValueError("Installed inventory differs from saved lock; runtime not marked ready.")
    atomic_text(records / "requirements-installed.txt", "\n".join(inventory["packages"]) + "\n")
    record = {"fingerprint": fingerprint, "specification": specification, "inventory": inventory,
              "lockSha256": digest(records / "requirements-installed.txt")}
    atomic_text(records / "environment.json", json.dumps(record, indent=2))
    atomic_text(root / "installed.json", json.dumps(record))
    (root / "installing.txt").unlink(missing_ok=True)
    return python
