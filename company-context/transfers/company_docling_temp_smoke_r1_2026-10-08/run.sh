#!/usr/bin/env bash
# Run only synthetic documents in the temporary diagnostic environment.
set -euo pipefail
cd -- "$(dirname -- "$0")"
export TMPDIR="$PWD/tmp"
export XDG_CACHE_HOME="$PWD/cache"
export TORCH_HOME="$PWD/cache/torch"
export HF_HOME="$PWD/cache/huggingface"
export HF_HUB_CACHE="$HF_HOME/hub"
export EASYOCR_MODULE_PATH="$PWD/cache/easyocr"
export DOCLING_CACHE_DIR="$PWD/cache/docling"
export PYTHONPYCACHEPREFIX="$PWD/cache/pycache"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
export PYTHONNOUSERSITE=1
mkdir -p -- "$TMPDIR" "$XDG_CACHE_HOME"
if [ ! -x .venv/bin/python ]; then
  echo 'Run python3 prepare.py --install first.'
  exit 1
fi
.venv/bin/python make_samples.py
.venv/bin/python check_torch.py
.venv/bin/python check_docling.py "$@"
