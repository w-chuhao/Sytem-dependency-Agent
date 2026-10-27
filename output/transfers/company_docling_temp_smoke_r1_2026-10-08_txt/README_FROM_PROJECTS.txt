Docling/Torch trial: instructions after extraction into ~/projects/TRIAL_DIR

Your extracted files are assumed to be directly inside:
  /home/coder/projects/TRIAL_DIR

That folder is on your nearly full persistent home disk. Keep the small test files
there, but run a COPY from /tmp so packages, models and caches use temporary space.
This standalone trial does not change your app, databases or Podman volumes.

1. Copy the extracted files into a fresh temporary folder

Run these commands together in your company Coder terminal:

  SOURCE_DIR="$HOME/projects/TRIAL_DIR"
  test -f "$SOURCE_DIR/prepare.py" || { echo 'prepare.py not found: check your extracted folder'; }

If you see the 'not found' message, stop and find the folder containing prepare.py.
Otherwise continue:

  TRIAL_WORK_DIR=$(mktemp -d /tmp/docling-smoke.XXXXXX)
  cp -a "$SOURCE_DIR/." "$TRIAL_WORK_DIR/"
  cd "$TRIAL_WORK_DIR"
  pwd
  df -hT .

pwd should show /tmp/docling-smoke.something, NOT /home/coder/projects/TRIAL_DIR.
The shell variable TRIAL_WORK_DIR is a path; TRIAL_DIR is your actual folder name.
If you open a new terminal, cd to the exact temporary path printed by pwd.

2. Optional: verify files and restore the manifest extension

Verify the supplied files, allowing for a manifest you already renamed:

  if [ -f MANIFEST.json ] && [ ! -f MANIFEST.txt ]; then
    sed 's/  MANIFEST\.txt$/  MANIFEST.json/' SHA256SUMS.txt | sha256sum -c -
  else
    sha256sum -c SHA256SUMS.txt
  fi

Stop if a supplied file reports FAILED. This new README is an extra instruction
file and is not part of the original package checksum list.

If MANIFEST.txt is still present, rename it:

  if [ -f MANIFEST.txt ] && [ ! -e MANIFEST.json ]; then
    mv MANIFEST.txt MANIFEST.json
  fi

Renaming is optional for running these tests; the test runner does not read the
manifest. Never rename requirements.txt or FILES_TO_COPY.txt.

3. Check Python, available space and Nexus configuration

  python3 --version
  python3 prepare.py

This preflight does not install packages. It needs Python >=3.10 (prefer 3.13),
at least 12 GiB filesystem free and your existing HTTPS company Nexus pip index.
Reported free space is shared filesystem capacity, not a guaranteed workspace
quota. If preflight fails, STOP here and send the error without credentials.

If the error says the Nexus index is missing, the host Python does not necessarily
inherit your Dockerfile's pip settings. Obtain the actual approved Nexus PyPI
/simple endpoint from your existing company configuration. Set it in this terminal:

  export PIP_INDEX_URL='https://YOUR-ACTUAL-NEXUS-HOST/repository/YOUR-PYPI-REPO/simple'

The line above is a PLACEHOLDER, not a working URL. Do not paste it unchanged.
If the company CA is not already trusted, use the existing CA file:

  export PIP_CERT='/actual/path/to/company-ca.pem'

Then rerun python3 prepare.py. Keep TLS verification enabled; no trusted-host or
public registry fallback. The guard expects nexus.ngine.htd.gov.sg or its subdomains.
If your approved hostname differs, send only the hostname, not credentials.

If Python is too old, use an already available newer interpreter, e.g. python3.13,
for BOTH prepare commands. Do not install/replace the system Python for this test.

4. Install dependencies in this temporary folder

Only after preflight passes:

  python3 prepare.py --install

This creates .venv here and downloads dependencies through Nexus with no pip cache.
It tries Torch 2.13.0, torchvision 0.28.0 and Docling 2.92.0. GPU-enabled Torch is
accepted for this diagnostic trial, but may require large NVIDIA dependencies.
Those packages must also be available through Nexus. No GPU is needed for the CPU
calculations. The full company package combination has not been verified remotely.

If installation fails, STOP and send the last error lines. Examples:
  - No matching distribution: required version/wheel is not available for Python.
  - Certificate verification: company CA configuration needs fixing.
  - No space left: workspace quota or filesystem capacity was reached.
  - Failed to create venv / ensurepip: this interpreter lacks working venv support.

Do not run global pip install, sudo, --no-deps, or image/volume pruning.
If interrupted, rerun the install in the SAME temporary directory.

5. Run the basic tests

  bash run.sh

This generates tiny synthetic files and checks:
  - Torch and torchvision import.
  - A CPU matrix calculation, regardless of whether Torch includes GPU support.
  - Docling extraction from Markdown, HTML and DOCX with expected text.

Expected: PASS for Torch and those three document formats.
PDF/OCR: NOT TESTED is expected at this stage, not a basic-test failure.
These checks use local files; no company documents, database calls or embeddings.
Model downloads and Python network connections are disabled during conversion.

Paste the output of python3 prepare.py and bash run.sh into the chat. If installation
fails, paste its last error lines instead. Remove credentials from any pasted output.

6. Optional PDF/model test: only after basic tests pass

The kit includes a tiny PDF with embedded text. Its conversion uses Docling's PDF
pipeline and requires compatible layout/table/EasyOCR English weights.
The Python package wheels do NOT establish that these trained files are present.

If approved model files are already available:

  bash run.sh --pdf --models /actual/path/to/docling-models

Replace the path. The folder must include the expected Docling layout/table files
and an EasyOcr subdirectory. A PDF pass is not a scanned-image OCR-quality test.

If no model folder exists, stop after the basic checks for now. Optional download
instructions are in the original README.md; they require an approved reachable
model source and are not run automatically.

7. What happens after a workspace restart

The original scripts remain in ~/projects/TRIAL_DIR. The temporary environment
may disappear when the workspace container is replaced. If it does, repeat these
copy/install steps. No persistent database or upload volume is moved or deleted.
This is a compatibility test, not production Docling integration.
