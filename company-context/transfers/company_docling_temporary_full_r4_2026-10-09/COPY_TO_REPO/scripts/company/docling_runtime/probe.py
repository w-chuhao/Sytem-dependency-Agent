"""Offline dependency/CPU probe; optional PDF pipeline loading, without app imports."""

import importlib.metadata
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "backend/app/services/evidence/conversion"))
from local_runner import create_converter, disable_network


def main():
    disable_network()
    import torch
    import torchvision
    assert torch.ones((2, 2), device="cpu").matmul(torch.ones((2, 2), device="cpu")).sum().item() == 8
    assert importlib.metadata.version("docling-slim") == "2.92.0"
    create_converter({"format": "md", "version": "2.92.0"})
    if len(sys.argv) > 1:
        converter = create_converter({"format": "pdf", "version": "2.92.0", "artifacts": sys.argv[1],
                                      "threads": 2, "languages": ["en"]})
        from docling.datamodel.base_models import InputFormat
        converter.initialize_pipeline(InputFormat.PDF)
    packages = sorted({f"{d.metadata['Name']}=={d.version}" for d in importlib.metadata.distributions()})
    print(json.dumps({"python": sys.version.split()[0], "packages": packages,
                      "torch": torch.__version__, "torchvision": torchvision.__version__, "device": "cpu"}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Offline dependency/CPU/model probe failed.", file=sys.stderr)
        sys.exit(1)
