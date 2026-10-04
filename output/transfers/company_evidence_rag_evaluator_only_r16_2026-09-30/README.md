# Evidence-RAG evaluator-only transfer — R16

Date: 2026-09-30. This is a narrow, additive repackaging of the R15 evaluator
and its matching pytest entrypoint. It contains no new retrieval or scoring
behavior. It is **not cumulative or standalone**: the company checkout must
already contain R5–R15 of the evidence-first routing/document-profile RAG
family, especially R15's `EvidenceService.search(..., filters=...)` and top-K
retrieval implementation. If preflight reports that R15 is missing, apply the
R15 transfer first; copying this evaluator alone will not implement filters.

## Exact files

`FILES_TO_COPY.txt` lists only these four repo-relative files:

- `backend/app/evaluation_test/evidence_rag/__init__.py`
- `backend/app/evaluation_test/evidence_rag/cases.py`
- `backend/app/evaluation_test/evidence_rag/runner.py`
- `backend/tests/test_evidence_rag_evaluation.py`

The pytest file is included because this request explicitly asks for the test
transfer. The other three files are evaluator-only application modules. The
package also contains this README, `preflight.py`, `FILES_TO_COPY.txt`, and
`MANIFEST.sha256` for transfer verification. It excludes the company-local
filled `evaluation_cases.json`, sample cases, reports, uploaded evidence,
credentials, `.env`, TLS/CA material, settings, migrations, Compose, frontend,
and service/repository code. The source is the current `company_code/` snapshot,
not a verified live-company checkout.

## Stage, compare, copy

Transfer the ZIP to `/home/coder/` (or adjust its source path), not into the
repository. Extract into a staging directory outside the checkout:

```sh
mkdir -p /home/coder/transfers
unzip -q /home/coder/company_evidence_rag_evaluator_only_r16_2026-09-30.zip -d /home/coder/transfers
TRANSFER_DIR=/home/coder/transfers/company_evidence_rag_evaluator_only_r16_2026-09-30
TARGET_REPO=/home/coder/projects/cs-innovation
python "$TRANSFER_DIR/preflight.py" "$TARGET_REPO"
while IFS= read -r path; do
  diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If any live file has newer or conflicting work, merge that file manually; do
not run the unchanged copy loop for it. When the four replacements are safe:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
cd "$TARGET_REPO"
rg -n 'GeminiTextClient|GeminiEmbeddingClient|GEMINI_|google-genai|langchain-google-genai' backend/app backend/requirements.txt backend/.env.example
```

The provider scan should have no active-source matches. Resolve any matches
before rebuilding. Preserve the live `.env`, gateway, TLS/CA setup, private
case file, reports, and named data volumes. Rebuild the shared backend image
and recreate both consumers without `-v`:

```sh
docker compose build --no-cache backend
docker compose up -d --force-recreate --no-deps backend memory-worker
docker compose exec backend python -m pytest tests/test_evidence_rag_evaluation.py -q
```

## Run and print `aps-baseline.json`

From the company repository root, the runner uses the existing private
`backend/app/evaluation_test/evidence_rag/evaluation_cases.json`. It prints a
compact comparison and writes the full JSON report inside the persistent
`evidence_uploads` volume. Then copy that report to the existing ignored
checkout directory and print the complete JSON:

```sh
cd /home/coder/projects/cs-innovation
docker compose exec -e EVIDENCE_RAG_EVALUATION_LIMIT=5 -e EVIDENCE_RAG_EVALUATION_REPORT=/app/data/evidence_uploads/evaluation-reports/aps-baseline.json backend python -m app.evaluation_test.evidence_rag.runner
podman cp backend:/app/data/evidence_uploads/evaluation-reports/aps-baseline.json backend/evaluation_reports/aps-baseline.json
podman exec backend python -m json.tool /app/data/evidence_uploads/evaluation-reports/aps-baseline.json
```

The saved JSON has `summary` and `results`; each result includes the expected
answer spans, Rank-1 source/text/scores, top-K ranking diagnostics, generated
answer, and failure reason when applicable. Only Rank 1 is used to generate an
answer. A benchmark exit status of 1 can mean case failures even though the
report was written. If the runner instead raises a traceback, check the error
before copying or trusting an older `aps-baseline.json`.
