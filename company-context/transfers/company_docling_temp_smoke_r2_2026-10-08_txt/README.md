# Temporary Docling/Torch test kit — diagnostic R2

## Start here

Extract ALL files directly into this folder on your company machine:

```text
/home/coder/projects/TRIAL_DIR
```

You should see start_trial.sh and prepare.py directly inside TRIAL_DIR, not inside
another nested folder. This small source folder can stay on your persistent disk.

Run just ONE command in the company Coder terminal:

```bash
bash "$HOME/projects/TRIAL_DIR/start_trial.sh"
```

No separate preflight command, virtualenv activation, pip URL command, chmod,
JSON rename, Docker rebuild or app deployment is needed.

The launcher copies the required scripts into a fresh /tmp/docling-smoke.* folder,
checks Python/space/Nexus, installs in a temporary .venv and runs the tests. Large
packages and caches stay in temporary storage, outside your nearly full home disk.
It uses the documented company Nexus URL if PIP_INDEX_URL is not already set:
https://nexus.ngine.htd.gov.sg/repository/public-pypi-pxy/simple/
Existing Nexus/CA settings are preserved, including TLS verification.

## What to expect

Installation may take time and substantial space. The setup requires Python >=3.10
(prefer 3.13) and at least 12 GiB reported filesystem free; workspace quota may be
lower than that reported free space. It tests the available standard Torch 2.13.0
with matching torchvision 0.28.0, and keeps Docling at 2.92.0. Nexus must supply
all dependencies. GPU-enabled Torch is accepted, but calculations explicitly use
CPU and do not require a GPU.

Expected results:

- PASS: Torch/torchvision import and CPU matrix calculation.
- PASS: Docling Markdown, HTML and DOCX conversion with expected sample text.
- PDF/OCR: NOT TESTED. This is expected in the basic run.

If it stops, do not proceed manually or install globally. Send the last error
lines with credentials removed. Missing packages, certificate errors, unavailable
venv support and storage quotas are separate from a Docling conversion failure.
If you already set PIP_INDEX_URL to a placeholder or public URL, correct it using
the documented company endpoint; the installer rejects public fallback.

The launcher prints the actual temporary path. To resume an interrupted install,
cd to that printed path, then run:

```bash
python3 prepare.py --install
bash run.sh
```

Opening a new terminal loses the shell's directory selection. If the temporary
folder disappears after workspace replacement, rerun the one launcher command.
Rerunning the launcher creates a NEW temporary environment; resume in the printed
folder to reuse an incomplete install. Nothing is automatically deleted.

## Optional PDF test, after the basic tests pass

If compatible approved layout/table/EasyOCR English weights are already available,
cd to the printed temporary folder and run:

```bash
bash run.sh --pdf --models /actual/path/to/docling-models
```

The model folder needs the Docling artifact structure, including EasyOcr.
The synthetic PDF has embedded text; a PASS is not proof of scanned-document OCR.
No model files are supplied or downloaded by the launcher.

fetch_models.py is an optional explicit download helper for an approved reachable
model source. Only if outbound model retrieval is permitted, from the temporary
folder, run:

```bash
TMPDIR="$PWD/tmp" XDG_CACHE_HOME="$PWD/cache" HF_HOME="$PWD/cache/huggingface" \
TORCH_HOME="$PWD/cache/torch" EASYOCR_MODULE_PATH="$PWD/cache/easyocr" \
DOCLING_CACHE_DIR="$PWD/cache/docling" PYTHONPYCACHEPREFIX="$PWD/cache/pycache" \
.venv/bin/python fetch_models.py "$PWD/models" --languages en --allow-upstream-downloads
bash run.sh --pdf --models "$PWD/models"
```

If model retrieval is unavailable, stop at the basic tests and report PDF/OCR as
not tested. Conversion disables downloads and Python socket connections; that is
an application guard, not an OS sandbox. Only synthetic files are converted here.

## Scope, transport and verification

This is diagnostic R2, a complete standalone replacement for the temporary smoke
kit R1. It includes R1's test scripts and the new one-command launcher. No earlier
ZIP or production Docling R1/R2 is required. It does NOT replace production code.
FILES_TO_COPY.txt is empty: nothing is deployed into your app. All tests are
included because the user explicitly requested them.

Your source, app, Podman image storage, databases and upload volumes stay as they
are. No cleanup, migration, database calls, embedding calls or service changes run.
MANIFEST.txt contains JSON but its filename is .txt; the ZIP has no .json files.
You do NOT need to rename it to run the tests. Runtime JSON outputs stay on the
company machine. If desired, verify transport files in the extracted folder:

```bash
sha256sum -c SHA256SUMS.txt
```

Local verification: the underlying Torch CPU calculation and actual Docling
Markdown/HTML/DOCX tests passed with local Torch 2.9.1 CPU and Docling 2.92.0.
Missing PDF models produce a clear failure. The new Bash launcher syntax and ZIP
integrity were checked. Company Nexus installation, Linux Torch 2.13.0 plus
 torchvision 0.28.0, workspace quota, weights and scanned OCR remain unverified.
No remote company commands have been executed.

Exact files: start_trial.sh, START_HERE.txt, README.md, prepare.py, requirements.txt,
run.sh, check_torch.py, make_samples.py, check_docling.py, docling_runtime.py,
fetch_models.py, FILES_TO_COPY.txt, MANIFEST.txt, SHA256SUMS.txt.
