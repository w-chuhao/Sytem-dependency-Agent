"""Provision models only on a machine authorized to download upstream artifacts.

Transfer helper, not application code. The runtime never invokes this script.
Run in the pinned Docling Python environment, then transfer the resulting folder
through your organization's approved model-artifact route.
"""

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--languages", nargs="+", default=["en"])
    parser.add_argument("--allow-upstream-downloads", action="store_true")
    args = parser.parse_args()
    if not args.allow_upstream_downloads:
        parser.error("Use --allow-upstream-downloads only on an approved model-provisioning machine.")
    if importlib.metadata.version("docling-slim") != "2.92.0":
        parser.error("Use docling-slim==2.92.0 and the supplied pinned requirements.")
    # Explicit provisioning is separate from the offline document-conversion runtime.
    os.environ["HF_HUB_OFFLINE"] = "0"
    os.environ["TRANSFORMERS_OFFLINE"] = "0"
    from docling.utils.model_downloader import download_models
    import easyocr
    destination = args.destination.resolve()
    destination.mkdir(parents=True, exist_ok=True)
    download_models(output_dir=destination, with_layout=True, with_tableformer=True,
        with_tableformer_v2=False, with_code_formula=False, with_picture_classifier=False,
        with_rapidocr=False, with_easyocr=False)
    easyocr.Reader(args.languages, gpu=False, model_storage_directory=str(destination / "EasyOcr"),
        download_enabled=True, verbose=False)
    hashes = {}
    for path in sorted(destination.rglob("*")):
        if path.is_file() and path.name != "MODEL_MANIFEST.json":
            with path.open("rb") as stream:
                hashes[path.relative_to(destination).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    manifest = {"doclingSlim": "2.92.0", "languages": args.languages, "files": hashes}
    (destination / "MODEL_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Prepared", len(hashes), "model files. Transfer the whole directory, preserving subdirectories.")


if __name__ == "__main__":
    main()
