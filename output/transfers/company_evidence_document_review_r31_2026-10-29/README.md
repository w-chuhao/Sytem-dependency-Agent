# Company document-aware ingestion and review — R31

Prepared October 29, 2026. Narrow, non-cumulative evidence-family overlay.
Requires the existing evidence R5–R19 baseline, R22 (incorporating R20/R21),
R23/R24, R29/R30, AI-agent R1–R6 and Docling R9/R10 or equivalent merged code.
Keep the independent R25–R28 evaluator changes. Relevant available R1–R30
references were compared; historical changes are prerequisites, not additional
files to copy from this package. No company deployment or model-quality result
is claimed.

Nine production paths are listed in FILES_TO_COPY.txt. The service and evidence
repository retain the newer R23 OpenSearch/parent-chunk baseline; the older
company snapshot counterparts are not suitable replacements for those files.
Other paths add reviewed ingestion, review UI/API and R30 invalidation. Tests,
configuration, schemas, dependencies, credentials, and private data are excluded.
SHA256SUMS.txt and BASELINE.txt contain transport metadata; no rename is needed.

## Review and refresh behavior

Upload preview offers a document review for incident reports, FAQs, runbooks,
manuals, architecture documents and general documents. Mixed DOCX documents
review each included section; selected child sources inherit those reviews.
The category and system-confirmation flow stays available independently.

Generate optional model proposals, inspect each source quote, edit the proposed
text, accept or reject each item, then save the review before confirming ingestion.
Only saved accepted proposals receive derived search representations. Their
embeddings use the reviewed text, while retrieved text and citations point to
the supporting quotation. Original passages remain indexed. FAQ pairs use
explicit Q:/A: or Question:/Answer: notation; unmatched text retains ordinary
chunks. Runbook/manual representations group bounded passages within headings
and physical boundaries. Existing parent passages remain available.

Proposal generation samples at most 12 passages in three bounded calls, with
4,000 characters per passage; the UI shows sampled versus total passage counts.
Summaries describe supplied passages, not guaranteed whole-document coverage.
Invalid model output returns ordinary-chunk fallback without indexed proposals.

For an existing active source, open its source ID under “Review an existing
document”, review and save, then run the existing R30 command for that source:

```sh
docker compose exec backend python -m app.rag_refresh --help
docker compose exec backend python -m app.rag_refresh --source-id SOURCE_UUID --dry-run
docker compose exec backend python -m app.rag_refresh --source-id SOURCE_UUID --apply
```

Use the same scope options as the source when it is outside the default scope.
Saving review does not immediately alter existing chunks. R30 detects review
changes and records their digest after refresh. A repeated refresh stabilizes.
Unmappable approved quotations and existing durable-reference safeguards block
replacement for review instead of silently dropping citations. Do not run a
whole-corpus refresh before trying selected documents.

## Install from staging

Transfer the folder or ZIP to staging outside the checkout and extract there.
Set the actual paths:

```sh
TRANSFER_DIR=/home/coder/transfer-staging/company_evidence_document_review_r31_2026-10-29
TARGET_REPO=/home/coder/projects/cs-innovation
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

A baseline mismatch requires reviewing and manually merging the V3 changes into
the newer live file. Preserve newer live edits; do not run the copy loop blindly.
After comparison confirms the paths are suitable, retain a backup and copy:

```sh
BACKUP_DIR=/home/coder/transfer-backups/document-review-r31
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
python3 "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO" --installed
cd "$TARGET_REPO"
docker compose build --no-cache backend frontend
docker compose up -d --force-recreate --no-deps backend
docker compose up -d --force-recreate --no-deps memory-worker
docker compose up -d --force-recreate --no-deps evidence-worker
docker compose up -d --force-recreate --no-deps frontend
```

Before rebuilding, check active company source for forbidden provider-specific
code using the company handover guidance. Preserve TLS, model routes and named
volumes. Manually merged files may legitimately differ from package checksums.

## Verification

Offline review and R30 tests pass against the reconstructed company baseline;
local evidence-service regressions, frontend typecheck and production build
also pass. Tests remain in company_code/backend/tests and backend/tests.

On the company machine, review one incident, FAQ, runbook/manual and architecture
document, including a selected mixed DOCX section. Confirm rejected/pending items
are absent from search, quotes keep section/page/table citations, and FAQ answers
remain paired. On an active source, save a review, dry-run/apply R30 for that
source, then rerun to verify stability. Check UI errors and source-specific
reference blocks. Formal evaluator/baseline changes remain deferred by request.
