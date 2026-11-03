"""Check temporary storage and install a separate Nexus-only diagnostic environment."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent


def environment():
    env = dict(os.environ)
    cache = ROOT / "cache"
    env.update({
        "TMPDIR": str(ROOT / "tmp"), "PIP_NO_CACHE_DIR": "1",
        "XDG_CACHE_HOME": str(cache), "TORCH_HOME": str(cache / "torch"),
        "HF_HOME": str(cache / "huggingface"), "HF_HUB_CACHE": str(cache / "huggingface" / "hub"),
        "EASYOCR_MODULE_PATH": str(cache / "easyocr"),
        "DOCLING_CACHE_DIR": str(cache / "docling"),
        "PYTHONPYCACHEPREFIX": str(cache / "pycache"),
        "HF_HUB_DISABLE_TELEMETRY": "1", "PYTHONNOUSERSITE": "1",
    })
    if env.get("SSL_CERT_FILE"):
        env.setdefault("PIP_CERT", env["SSL_CERT_FILE"])
    return env


def pip_config(key):
    result = subprocess.run([sys.executable, "-m", "pip", "config", "get", key], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def is_nexus(value):
    try:
        url = urlsplit(value)
        host = url.hostname or ""
        return url.scheme == "https" and (host == "nexus.ngine.htd.gov.sg" or host.endswith(".nexus.ngine.htd.gov.sg"))
    except ValueError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="Install dependencies after preflight passes")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Use Python 3.10 or newer, preferably 3.13 for the wheels shown in Nexus.")
    if ROOT.is_relative_to(Path.home().resolve()):
        parser.error("Extract this kit outside your home directory, into temporary storage such as /tmp.")
    free = shutil.disk_usage(ROOT).free / 1024**3
    print("Python:", sys.version.split()[0], "| trial directory:", ROOT)
    print(f"Filesystem free: {free:.1f} GiB (shared capacity; workspace quota may be lower)")
    if free < 12:
        parser.error("Less than 12 GiB free; stop before the potentially large GPU-enabled install.")
    index = os.environ.get("PIP_INDEX_URL") or pip_config("install.index-url") or pip_config("global.index-url")
    extras = " ".join([os.environ.get("PIP_EXTRA_INDEX_URL", ""), pip_config("install.extra-index-url"), pip_config("global.extra-index-url")]).split()
    trusted = os.environ.get("PIP_TRUSTED_HOST") or pip_config("install.trusted-host") or pip_config("global.trusted-host")
    if not is_nexus(index) or any(not is_nexus(url) for url in extras) or trusted:
        parser.error("Need your existing HTTPS company Nexus pip index and CA. Public fallback/trusted-host is disabled. Do not paste credentials into reports.")
    print("PASS: configured HTTPS company Nexus index; values withheld.")
    if not args.install:
        print("Preflight only. Next: python3 prepare.py --install")
        return 0
    (ROOT / "tmp").mkdir(exist_ok=True)
    (ROOT / "cache").mkdir(exist_ok=True)
    env = environment()
    python = ROOT / ".venv" / "bin" / "python"
    if not python.exists():
        subprocess.run([sys.executable, "-m", "venv", str(ROOT / ".venv")], check=True, env=env)
    subprocess.run([str(python), "-m", "pip", "install", "--no-cache-dir", "--index-url", index,
                    "-r", str(ROOT / "requirements.txt")], check=True, env=env)
    subprocess.run([str(python), "-m", "pip", "check"], check=True, env=env)
    print("PASS: isolated dependencies installed. Next: bash run.sh")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as error:
        # The command may contain a credential-bearing Nexus index URL.
        print("FAIL: installation/check command exited", error.returncode,
              "— inspect the preceding package or TLS error; command withheld.")
        raise SystemExit(1)
    except OSError as error:
        print("FAIL: setup could not run:", type(error).__name__)
        raise SystemExit(1)
