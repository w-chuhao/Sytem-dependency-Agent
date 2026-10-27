"""Read-only package and company-checkout preflight for OpenSearch integration."""

import argparse
import hashlib
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXPECTED = (
    "compose.yaml",
    "scripts/company/opensearch_runtime/.gitignore",
)
BASELINE_COMPOSE_SHA256 = "0e519f2dedf0991de97ff5b2b395db92fc18cca6a2f706a8b2e0099586ad171a"
FORBIDDEN = ("DISABLE_SECURITY_PLUGIN=true", "ssl_verify=False", "verify_certs=False")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, help="Company checkout; read only")
    args = parser.parse_args()
    errors = []
    listed = tuple((ROOT / "FILES_TO_COPY.txt").read_text(encoding="utf-8").splitlines())
    if listed != EXPECTED:
        errors.append("Production path list differs from the reviewed two-file scope.")
    expected_hashes = {}
    for line in (ROOT / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        expected_hashes[name] = digest
    for name, digest in expected_hashes.items():
        file = (ROOT / name).resolve()
        if not file.is_relative_to(ROOT) or not file.is_file():
            errors.append(f"Missing or unsafe package file: {name}")
        elif hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            errors.append(f"Hash mismatch: {name}")
    for name in EXPECTED:
        if name not in expected_hashes:
            errors.append(f"Unhashed production file: {name}")
    compose = (ROOT / EXPECTED[0]).read_text(encoding="utf-8")
    for marker in (
        "public-docker-grp.nexus.ngine.htd.gov.sg/opensearchproject/opensearch:3.6.0",
        "discovery.type=single-node", "http.host=127.0.0.1",
        "OPENSEARCH_INITIAL_ADMIN_PASSWORD", "cs-innovation_opensearch-data",
        'OPENSEARCH_CA_CERT: "/app/opensearch-root-ca.pem"',
    ):
        if marker not in compose:
            errors.append(f"Missing Compose contract: {marker}")
    if any(token in compose for token in FORBIDDEN):
        errors.append("Security/TLS bypass found in Compose file.")
    if args.target:
        target = args.target.resolve()
        baseline = target / "compose.yaml"
        existing = baseline.read_text(encoding="utf-8-sig") if baseline.is_file() else ""
        normalized = existing.replace("\r\n", "\n").encode("utf-8")
        if hashlib.sha256(normalized).hexdigest() != BASELINE_COMPOSE_SHA256:
            errors.append("Live compose.yaml differs from the company snapshot: merge the R21 additions manually; do not copy the bundled full file unchanged.")
        for marker in ("backend:", "memory-worker:", "evidence-worker:",
                       "postgres:", "neo4j:", "network_mode: host",
                       "cs-innovation_htx-postgres-data", "cs-innovation_evidence_uploads"):
            if marker not in existing:
                errors.append(f"Company Compose baseline marker missing: {marker}")
        config = target / "backend/app/core/config.py"
        text = config.read_text(encoding="utf-8-sig") if config.is_file() else ""
        for marker in ("evidence_search_backend", "opensearch_url", "opensearch_ca_cert"):
            if marker not in text:
                errors.append(f"Apply evidence R20 before this runtime overlay: {marker}")
        for name in EXPECTED:
            if (target / name).is_file():
                print(f"Review existing target file before copying: {name}")
    if errors:
        for error in errors:
            print("ERROR:", error)
        raise SystemExit(1)
    print("PASS: two production files, hashes, pinned image, TLS and company baseline checked.")
    print("This does not verify Nexus pull, host capacity, OpenSearch startup or live app behavior.")


if __name__ == "__main__":
    main()
