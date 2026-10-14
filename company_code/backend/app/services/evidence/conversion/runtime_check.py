"""Standalone offline readiness/smoke check, run with /opt/docling/bin/python."""

import argparse
import importlib.metadata
from pathlib import Path
import tempfile

from local_runner import create_converter, convert, disable_network


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=Path("/opt/docling-models"))
    parser.add_argument("--version", default="2.92.0")
    parser.add_argument("--languages", nargs="+", default=["en"])
    parser.add_argument("--file", type=Path, help="Optional local PDF/PNG/DOCX/PPTX/MD/HTML for actual conversion")
    args = parser.parse_args()
    disable_network()
    request = {"version": args.version, "artifacts": str(args.models), "languages": args.languages,
        "threads": 2, "format": "pdf", "maxPages": 200, "maxBytes": 10_000_000}
    try:
        import torch
        if torch.version.cuda is not None:
            raise ValueError("CPU PyTorch distribution required")
        converter = create_converter(request)
        from docling.datamodel.base_models import InputFormat
        # Loads actual weights with networking disabled; checks more than file existence.
        converter.initialize_pipeline(InputFormat.PDF)
        if args.file:
            formats = {".pdf": "pdf", ".png": "image", ".jpg": "image", ".jpeg": "image", ".docx": "docx",
                ".pptx": "pptx", ".md": "md", ".markdown": "md", ".html": "html", ".htm": "html"}
            request.update({"source": str(args.file.resolve()), "format": formats[args.file.suffix.lower()]})
            with tempfile.TemporaryDirectory(prefix="docling-smoke-") as directory:
                request["output"] = str(Path(directory) / "result.json")
                result = convert(request)
                print("PASS: local conversion completed; text items:", len(result["document"].get("texts", [])))
        print("PASS: CPU runtime and offline PDF/OCR/table model loading; docling-slim", importlib.metadata.version("docling-slim"))
        return 0
    except Exception as error:
        print("FAIL:", type(error).__name__, "— check dependencies, model folder and language weights. No network downloads were enabled.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
