"""Run offline local Docling checks; PDF separately requires supplied model weights."""

import argparse
import importlib.metadata
from pathlib import Path
import tempfile

from docling_runtime import MissingModels, convert, disable_network
from make_samples import PHRASE, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", action="store_true")
    parser.add_argument("--models", type=Path, default=ROOT / "models")
    args = parser.parse_args()
    disable_network()
    try:
        print("Docling:", importlib.metadata.version("docling-slim"))
    except importlib.metadata.PackageNotFoundError:
        print("FAIL: Docling is not installed in this Python environment.")
        return 1
    suffixes = ["pdf"] if args.pdf else ["md", "html", "docx"]
    failures = 0
    for suffix in suffixes:
        request = {"version": "2.92.0", "artifacts": str(args.models.resolve()), "languages": ["en"],
                   "threads": 2, "format": suffix, "maxPages": 10, "maxBytes": 1_000_000,
                   "source": str(ROOT / "samples" / f"runbook.{suffix}")}
        try:
            with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as directory:
                request["output"] = str(Path(directory) / "result.json")
                result = convert(request)
                text = "\n".join(item.get("text", "") for item in result["document"].get("texts", []))
                assert PHRASE in text, "Expected sample phrase missing"
                print(f"PASS: {suffix.upper()} conversion and expected text; tables:", len(result["document"].get("tables", [])))
        except MissingModels:
            failures += 1
            print("FAIL: PDF model folder/EasyOcr weights missing. Supply --models; see README.")
        except Exception as error:
            failures += 1
            print(f"FAIL: {suffix.upper()}:", type(error).__name__, str(error))
    if not args.pdf:
        print("PDF/OCR: NOT TESTED. Needs layout/table/EasyOCR weights; see README.")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
