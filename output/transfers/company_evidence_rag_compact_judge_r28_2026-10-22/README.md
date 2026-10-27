# Compact AI relevance judging — R28

Prepared October 22, 2026. Evidence-first routing/document-profile RAG family.
This is an **additive, non-cumulative two-file overlay requiring R27** and its
baseline: R26/R25, evidence R5–R19, R22 (incorporating R20/R21), R23/R24,
AI-agent R1–R6 and Docling R9/R10, or verified equivalent merged state. Earlier
family source records, available archive READMEs and the company counterpart
were reviewed. Existing transfer archives remain unchanged.

## Behavior and exact files

Only deploy these matched production files from `FILES_TO_COPY.txt`:

1. `backend/app/evaluation_test/evidence_rag/relevance/contract.py`
2. `backend/app/evaluation_test/evidence_rag/relevance/service.py`

The judge keeps five passages per call and evaluates every returned passage up
to ten: normally two uncached batches per case. It requests only short IDs and
relevant/irrelevant/uncertain labels. The prompt contains the question, expected
facts, text, and populated system/filter context and section headings. Source
IDs, citations, cache hashes, scores and human labels stay backend-side. Batch
IDs 1–5 map back to exact passage/cache identities even if responses are reordered.
Missing, duplicate, unknown or unsupported labels/IDs are rejected. No generated
reasons or supporting quotes are requested or retained in the details sidecar;
quote validation is intentionally removed. Schema checks cannot guarantee that
the model's relevance decision is correct.

The hardcoded 4,096-token override is removed. The R27 company text client now
applies its existing configured verifier budget: **16,384 in the user-reported
live configuration**. No token limit is hardcoded or changed by R28. A judge
model override continues to use the selected client's existing defaults.
Local calls retain their existing client/provider defaults. Compact requests
reduce prompt/output overhead but do not guarantee lower total reasoning-token
usage or eliminate truncation. Known `finish_reason=length` failures are saved
as sanitized `output_truncated` diagnostics. Other errors retain their existing
categories; failures are not cached.

Rubric version becomes `passage-relevance-v2-labels`. Old cache entries remain
in the existing private cache but cannot match new rubric keys; the first v2
run requires fresh judgments. Later identical v2 inputs reuse their judgments.
Do not compare v1 and v2 AI scores as if they used the same judge contract.
Uncertain/error cases remain unscored, human precision stays independent, and
deterministic hit/coverage/answer-MRR scores and case files are unchanged.
Report version remains 22; judge metadata identifies the new rubric. Full
passage identities, text and labels remain in the private details sidecar.

Transfer-only files: README.md, FILES_TO_COPY.txt, BASELINE_SHA256.txt,
SHA256SUMS.txt and preflight.py. No tests, private cases, reports, cache data,
settings, credentials, certificates, provider/client replacements, dependencies,
deployment files or JSON members are packaged. No transport renaming is needed.

## Stage and inspect outside the live checkout

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_evidence_rag_compact_judge_r28_2026-10-22.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_evidence_rag_compact_judge_r28_2026-10-22"
TARGET_REPO="$HOME/projects/cs-innovation"  # verify the live checkout path

python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Preflight is read-only and standard-library-only. It checks package hashes,
syntax, provider neutrality, R27 dependencies and the company's configured
budget/client contracts. It does not read private settings or make network
calls. Missing prerequisites fail. `REVIEW` means live edits differ from the
reviewed baseline and must be compared/merged. Read all diffs before copying;
do not replace newer live customizations blindly.

## Back up, copy reviewed individual files and rebuild

The ZIP is transport only. Copy or merge the two paths, not transfer helpers.
Use the copy loop unchanged only when both complete-file replacements are safe:

```sh
BACKUP_DIR="$HOME/transfer-backups/evaluator-r28-$(date +%Y%m%d-%H%M%S)"
while IFS= read -r path; do
  mkdir -p "$BACKUP_DIR/$(dirname "$path")"
  cp -p "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

cd "$TARGET_REPO"
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
```

These separate recreation commands match the documented Podman Compose 1.0.6
environment. Verify actual service names. No migration, re-ingestion, index
rebuild, dependency installation, private-setting replacement or volume operation
is needed. Preserve all existing model assignments, CA trust and named volumes.

## Smoke-test one previously failing case first

Run from the live repository root. This evaluates only `maintenance-plan-owner`
with the normal retrieval limit, real verifier and new rubric. It temporarily
copies that case from the existing private dataset without modifying the original
case file. Temporary case data is removed in `finally`. Results, judge details
and cache stay in the private persistent report directory. A unique report path
prevents accidentally copying an older result if execution fails.

```sh
SMOKE_REPORT="/app/data/evidence_uploads/evaluation-reports/aps-r28-smoke-$(date +%Y%m%d-%H%M%S).json"
docker compose exec -T \
  -e EVIDENCE_RAG_EVALUATION_AI_JUDGE=1 \
  -e EVIDENCE_RAG_EVALUATION_LIMIT=10 \
  -e EVIDENCE_RAG_EVALUATION_VERBOSE=0 \
  -e EVIDENCE_RAG_EVALUATION_REPORT="$SMOKE_REPORT" \
  backend python - <<'PY'
import json
import os
from pathlib import Path
import tempfile

from app.evaluation_test.evidence_rag import runner

source = Path(os.getenv("EVIDENCE_RAG_EVALUATION_CASES") or runner.DEFAULT_CASES_PATH)
payload = json.loads(source.read_text(encoding="utf-8"))
payload["cases"] = [c for c in payload["cases"] if c["caseId"] == "maintenance-plan-owner"]
if len(payload["cases"]) != 1:
    raise ValueError("Expected exactly one maintenance-plan-owner case in the configured dataset.")

directory = Path(os.environ["EVIDENCE_RAG_EVALUATION_REPORT"]).parent
directory.mkdir(parents=True, exist_ok=True)
temporary = None
try:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", dir=directory, delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(payload, stream)
    os.environ["EVIDENCE_RAG_EVALUATION_CASES"] = str(temporary)
    status = runner.main()
finally:
    if temporary is not None:
        temporary.unlink(missing_ok=True)
raise SystemExit(status)
PY
smoke_status=$?

mkdir -p backend/evaluation_reports
if [ "$smoke_status" -eq 0 ]; then
  docker compose exec -T backend cat "$SMOKE_REPORT" \
    > backend/evaluation_reports/aps-r28-smoke.json.tmp &&
  mv backend/evaluation_reports/aps-r28-smoke.json.tmp backend/evaluation_reports/aps-r28-smoke.json
fi
```

If your private dataset is supplied by a custom exec environment variable,
include the same `-e EVIDENCE_RAG_EVALUATION_CASES=/your/container/path` above.
The same applies to a custom scope or evaluator-only model override. The main
report is not printed by this command; execution errors remain on stderr.
The temporary host copy is renamed away after success.

Before the full benchmark, inspect the smoke report in your editor:

- reportVersion=22, retrievalLimit=10, expected backend/fallback diagnostics;
- `aiJudge.model` matches the intended verifier and rubricVersion is
  `passage-relevance-v2-labels`;
- errorCount/cacheErrorCount are zero and the AI precision is scored. A valid
  uncertain result can still exit zero: inspect `uncertainCaseCount` and
  `scoredCaseCount`, not just the process exit code.

If it fails, inspect the corresponding `.judge-details.json` in the persistent
directory. `output_truncated` identifies the known token-limit failure. Preserve
the diagnostics before changing anything further. Live quality/success are not
established by the offline checks performed while preparing this transfer.

## Full run and private artifacts

After the smoke check, use the same full-run command as R27 with AI_JUDGE=1,
LIMIT=10 and the normal report path. The new rubric's cached smoke judgments
can be reused. Configured report output stays silent except stderr errors;
copy it to your selected host file after success. Do not copy a stale report
after an input/write failure. The private sidecar keeps text, real IDs and labels;
the compact main report keeps hit ranks/miss details and aggregate scores.
Keep all cases, caches and report artifacts out of Git and transfer archives.

## Verification and rollback

Local: 110 tests passed; company: 116 tests passed. Two private/live tests skip
in each environment. Coverage includes short-ID mapping across/reordered batches,
strict label schemas, prompt field minimization, configured 16,384-token company
budget inheritance, preserved legacy cache entries/new-rubric invalidation,
cache reuse, truncation diagnostics, failure/uncertainty handling, unchanged
deterministic and precision scores, and silent report output. Tests remain in
company_code outside the ZIP. No live company deployment or model call was made.
Preflight passed before and after overlaying R28 on the actual R23–R27 source
contracts. Transferred code scored a synthetic case with mixed, reordered
labels, preserved an old cache entry and reused all ten new cached labels.

To roll back, restore the two backed-up files and rebuild/recreate the shared
backend consumers. Existing v1 and v2 cache entries remain isolated by their
rubric keys; keep private data, settings and volumes intact. Disabling the AI
flag also allows deterministic evaluation without judging calls.
