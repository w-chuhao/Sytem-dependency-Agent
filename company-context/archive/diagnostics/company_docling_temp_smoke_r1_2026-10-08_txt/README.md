# Temporary Torch/Docling smoke kit — diagnostic R1

Standalone tests explicitly requested by the user. This starts a separate
diagnostic family; it does not replace production Docling R1/R2 and requires
neither. FILES_TO_COPY.txt is deliberately empty: nothing is copied into the app.
No Podman/Docker changes, database writes, secrets, weights or dependencies are
included. Extract and run only in temporary storage outside /home/coder.

## Text-extension transport copy

This is a transport variant of diagnostic R1, with unchanged test scripts.
MANIFEST.json is supplied as MANIFEST.txt. After extracting, optionally verify
transport checksums first, then restore its original extension:

```bash
sha256sum -c SHA256SUMS.txt
mv MANIFEST.txt MANIFEST.json
```

Run these from the extracted directory. SHA256SUMS.txt refers to the transported
.txt name, so verify before renaming. The test runner does not read the manifest;
renaming it simply restores the original manifest filename. No .json files are
included in this ZIP. JSON files generated during execution stay on the company
machine and are not part of the transfer.

## Run on company Coder

Upload the ZIP to your normal Downloads location. Change the ZIP path below if
your upload tool uses another location. The small source ZIP can reside in home;
the environment, samples, caches and outputs go in /tmp.

```bash
TRIAL_DIR=$(mktemp -d /tmp/docling-smoke.XXXXXX)
unzip "$HOME/Downloads/company_docling_temp_smoke_r1_2026-10-08_txt.zip" -d "$TRIAL_DIR"
cd "$TRIAL_DIR"
df -hT "$TRIAL_DIR"
python3 prepare.py
```

Preflight reports Python/storage and checks your existing company pip index. It
requires Python >=3.10 (prefer 3.13) and at least 12 GiB filesystem free for this
potentially large GPU-enabled trial. This is a heuristic, not a quota check.
If you have several interpreters, use the chosen interpreter for both prepare
commands. No package installation happens until --install is supplied.

If the Nexus check fails, your shell Python may not have the pip settings used
by your application Dockerfile. Set PIP_INDEX_URL to your actual approved HTTPS
Nexus PyPI /simple endpoint, and PIP_CERT to the existing company CA file if
needed, then retry. Preserve certificate verification; do not use trusted-host.
Do not send credentials or full private configuration in your output.
The guard accepts nexus.ngine.htd.gov.sg and its subdomains; do not invent a URL
from a wheel's /packages browser path. Use the existing approved pip endpoint.

Then install and test:

```bash
python3 prepare.py --install
bash run.sh
```

The installer uses only your configured HTTPS company Nexus. It pins Torch
2.13.0 + torchvision 0.28.0 (the official matched pair; your screenshot showed
Torch 2.13.0 Python 3.13 Linux). Nexus still must provide torchvision and all
transitive dependencies including any NVIDIA libraries. These are diagnostic
pins, not a verified production combination. Docling stays at 2.92.0 so the
conversion API remains comparable with R2. Newer Docling is not required.

If pip reports 'No matching distribution', retain that package name/version and
the Python version printed by preflight. If it reports a certificate/index error,
fix company CA/access first. Do not install on your host/global Python or bypass
dependencies with --no-deps. A GPU-enabled build is accepted, but calculations
and Docling model options explicitly use CPU. No GPU is required for the test.

Expected outcomes:

- Torch import, torchvision import and CPU matrix calculation: PASS.
- Markdown, HTML and DOCX: conversion succeeds and expected sample text appears.
- PDF/OCR: NOT TESTED by the default run; this is not a failure of the basic test.

If installation is interrupted, rerun it in this same directory. No automatic
deletion or production changes occur. /tmp may be wiped on container replacement;
re-extract and rerun when needed. The host's 437 GB reported free is shared space,
not your workspace allocation. If the trial exhausts a quota, stop the install.

## Optional PDF/model test

Default tests do not download model weights or send documents anywhere. Conversion
uses offline flags and a Python socket guard; this is not an OS sandbox.

If approved model artifacts are already available, run:

```bash
bash run.sh --pdf --models /actual/path/to/docling-models
```

The directory must have compatible layout/TableFormer artifacts and an EasyOcr
subdirectory with English weights. A missing-model result means the wheel install
alone was not enough. The synthetic PDF has embedded text; a pass does NOT prove
scanned-PDF OCR quality. A separate scanned sample is required for that.

If this company machine has an approved outbound model download route, the
included fetch_models.py is an OPTIONAL explicit provisioning helper:

```bash
# Only if outbound model retrieval is permitted and reachable.
TMPDIR="$PWD/tmp" XDG_CACHE_HOME="$PWD/cache" HF_HOME="$PWD/cache/huggingface" \
TORCH_HOME="$PWD/cache/torch" EASYOCR_MODULE_PATH="$PWD/cache/easyocr" \
DOCLING_CACHE_DIR="$PWD/cache/docling" PYTHONPYCACHEPREFIX="$PWD/cache/pycache" \
.venv/bin/python fetch_models.py "$PWD/models" --languages en --allow-upstream-downloads
bash run.sh --pdf --models "$PWD/models"
```

This downloads trained model files; it does not upload documents. Nexus wheels
do not establish that these upstream model sources are accessible. Without a
reachable model source, run the basic tests and report PDF as not tested.

## Contents and local validation

prepare.py, requirements.txt, run.sh, check_torch.py, make_samples.py,
check_docling.py, docling_runtime.py, fetch_models.py, README.md,
FILES_TO_COPY.txt (empty), MANIFEST.txt and SHA256SUMS.txt.
Synthetic samples are generated at runtime. No production deployment is performed.
Local validation: actual Markdown/HTML/DOCX conversion and expected text checks
passed using Docling 2.92.0/core 2.73.0 in an isolated Windows inspection environment.
Torch import, torchvision import and CPU matrix calculation passed with the local
Torch 2.9.1+cpu/torchvision 0.24.1+cpu pair. An import-order issue in that Windows
environment was resolved by loading Pillow before Torch; the final checker includes
that order. Bash syntax, Python syntax, Nexus rejection checks and temporary-cache
paths were checked. PDF correctly fails without model files. Company Nexus install,
Linux Torch 2.13.0/torchvision 0.28.0, GPU libraries, actual model loading and scanned
PDF OCR remain unverified. No company commands were executed remotely.

References: [Torch version pairs](https://pytorch.org/get-started/previous-versions/),
[Docling 2.92.0](https://github.com/docling-project/docling/blob/v2.92.0/pyproject.toml).
