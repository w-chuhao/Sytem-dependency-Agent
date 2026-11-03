"""Build-time installation using the inherited company Nexus and CA configuration."""

import os
import subprocess
import sys
from urllib.parse import urlsplit


def pip_setting(key):
    result = subprocess.run([sys.executable, "-m", "pip", "config", "get", key], capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def approved_index(value):
    url = urlsplit(value)
    host = url.hostname or ""
    return url.scheme == "https" and (host == "nexus.ngine.htd.gov.sg" or host.endswith(".nexus.ngine.htd.gov.sg"))


def main():
    index = os.environ.get("PIP_INDEX_URL") or pip_setting("install.index-url") or pip_setting("global.index-url")
    extras = " ".join([os.environ.get("PIP_EXTRA_INDEX_URL", ""), pip_setting("install.extra-index-url"), pip_setting("global.extra-index-url")]).split()
    insecure = os.environ.get("PIP_TRUSTED_HOST") or pip_setting("install.trusted-host") or pip_setting("global.trusted-host")
    if not approved_index(index) or any(not approved_index(url) for url in extras) or insecure:
        print("Build stopped: inherit an HTTPS company Nexus pip index and trusted CA from the backend image; public fallback and trusted-host are disabled.")
        return 1
    environment = dict(os.environ)
    if environment.get("SSL_CERT_FILE"):
        environment.setdefault("PIP_CERT", environment["SSL_CERT_FILE"])
    # Do not print resolved URLs: the company pip configuration may contain credentials.
    return subprocess.call([sys.executable, "-m", "pip", "install", "--no-cache-dir", "--index-url", index,
        "-r", "/opt/docling-requirements.txt"], env=environment)


if __name__ == "__main__":
    raise SystemExit(main())
