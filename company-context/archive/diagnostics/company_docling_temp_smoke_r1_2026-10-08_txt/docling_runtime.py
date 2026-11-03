"""Standalone entrypoint for the separate Docling environment; no app imports.

Executed once per conversion so the parent can enforce a hard timeout and reclaim
model memory. Network downloads and optional remote inference are disabled.
"""

import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import sys
import time


class MissingModels(ValueError):
    pass


class VersionMismatch(ValueError):
    pass


def disable_network():
    """Fail closed on Python socket connections, including remote image URLs."""
    os.environ.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"})
    def audit(event, _args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.gethostbyname"}:
            raise PermissionError("Network access is disabled during document conversion.")
    sys.addaudithook(audit)


def create_converter(request):
    if importlib.metadata.version("docling-slim") != request["version"]:
        raise VersionMismatch()
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.pipeline_options import EasyOcrOptions, PdfPipelineOptions
    from docling.document_converter import DocumentConverter, ImageFormatOption, PdfFormatOption

    input_format = InputFormat(request["format"])
    options = {}
    if request["format"] in {"pdf", "image"}:
        artifacts = Path(request["artifacts"])
        if not artifacts.is_dir() or not (artifacts / "EasyOcr").is_dir():
            raise MissingModels()
        pipeline = PdfPipelineOptions(
            artifacts_path=artifacts,
            do_ocr=True, do_table_structure=True,
            enable_remote_services=False, allow_external_plugins=False,
            do_picture_classification=False, do_picture_description=False,
            do_code_enrichment=False, do_formula_enrichment=False,
            accelerator_options=AcceleratorOptions(device=AcceleratorDevice.CPU, num_threads=request["threads"]),
            ocr_options=EasyOcrOptions(lang=request["languages"], use_gpu=False,
                download_enabled=False, model_storage_directory=str(artifacts / "EasyOcr")),
        )
        options = {
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline),
            InputFormat.IMAGE: ImageFormatOption(pipeline_options=pipeline),
        }
    return DocumentConverter(allowed_formats=[input_format], format_options=options)


def convert(request):
    source = Path(request["source"]).resolve(strict=True)
    if not source.is_file() or source.stat().st_size > request["maxBytes"]:
        raise ValueError("Invalid document size.")
    # Docling 2.92 recognizes .md but not our supported .markdown alias.
    # Keep the upload untouched; this copy shares the parent's temporary lifetime.
    if source.suffix.lower() == ".markdown":
        canonical = Path(request["output"]).with_name("input.md")
        shutil.copyfile(source, canonical)
        source = canonical
    converter = create_converter(request)
    from docling.datamodel.base_models import ConversionStatus
    from docling_core.types.doc import ImageRefMode
    started = time.monotonic()
    result = converter.convert(source, raises_on_error=False,
        max_num_pages=request["maxPages"], max_file_size=request["maxBytes"])
    if result.status != ConversionStatus.SUCCESS:
        raise ValueError("Incomplete conversion.")
    export_path = Path(request["output"]).with_suffix(".document.json")
    result.document.save_as_json(export_path, image_mode=ImageRefMode.PLACEHOLDER)
    document = json.loads(export_path.read_text(encoding="utf-8"))
    return {"status": "success", "document": document,
        "processingSeconds": time.monotonic() - started, "warningCount": len(result.errors)}


def main():
    request = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    disable_network()
    try:
        result = convert(request)
    except VersionMismatch:
        result = {"status": "failure", "error": "version"}
    except MissingModels:
        result = {"status": "failure", "error": "missing_models"}
    except (ImportError, importlib.metadata.PackageNotFoundError):
        result = {"status": "failure", "error": "dependencies"}
    except Exception:
        # Do not return library tracebacks or extracted document content in errors.
        result = {"status": "failure", "error": "conversion"}
    Path(request["output"]).write_text(json.dumps(result), encoding="utf-8")
    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    sys.exit(main())
