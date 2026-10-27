#!/usr/bin/env bash
# One-command launcher for the standalone temporary diagnostic kit.
set -euo pipefail

SOURCE_DIR=$(cd -- "$(dirname -- "$0")" && pwd -P)
required=(prepare.py requirements.txt run.sh check_torch.py make_samples.py check_docling.py docling_runtime.py)
for file in "${required[@]}"; do
  if [ ! -f "$SOURCE_DIR/$file" ]; then
    echo "Missing $file. Put start_trial.sh beside the extracted test files."
    exit 1
  fi
done
if ! command -v python3 >/dev/null 2>&1; then
  echo 'python3 is unavailable in this terminal.'
  exit 1
fi

TRIAL_WORK_DIR=$(mktemp -d /tmp/docling-smoke.XXXXXX)
for file in "${required[@]}"; do
  cp -- "$SOURCE_DIR/$file" "$TRIAL_WORK_DIR/$file"
done
if [ -f "$SOURCE_DIR/fetch_models.py" ]; then
  cp -- "$SOURCE_DIR/fetch_models.py" "$TRIAL_WORK_DIR/fetch_models.py"
fi
cd -- "$TRIAL_WORK_DIR"
export PIP_INDEX_URL="${PIP_INDEX_URL:-https://nexus.ngine.htd.gov.sg/repository/public-pypi-pxy/simple/}"
echo "Temporary test folder: $TRIAL_WORK_DIR"
echo 'Installing from company Nexus. This may take time and substantial temporary space.'
echo "If installation is interrupted, resume with: cd '$TRIAL_WORK_DIR'"
echo 'Then run: python3 prepare.py --install'
python3 prepare.py --install
bash run.sh
echo "Tests finished. Temporary environment: $TRIAL_WORK_DIR"
