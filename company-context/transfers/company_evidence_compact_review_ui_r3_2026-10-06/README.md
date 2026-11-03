# Evidence import compact review UI — R3

Date: 2026-10-06. Family: evidence import frontend.
This is a narrow, additive transfer, not a cumulative repository package.
Live company deployment is not confirmed.

## Changes

- Compact, paginated section summaries (eight rows per page), with inclusion,
  category and linked-system counts.
- One deduplicated systems overview across included sections.
- A single expanded section editor, extracted excerpts, and a needs-review filter.
- Bulk system assignment that preserves existing links and excludes omitted sections.
- Long-term memory promotion below evidence review, collapsed by default.

The company panel preserves multi-source memory selection, confirmed subject
system IDs, string-array normalization, and separate ingestion/summary status
streams. The local single-source panel was not copied over the company version.
Confirmation and promotion API contracts remain unchanged.

## Required earlier revisions

The live checkout must already contain these revisions or verified equivalent
merged behavior:

- Evidence-import frontend R1 and R2. R2 incorporates R1's status placement.
  R2 identifier: `company_evidence_r5_frontend_status_placement_r2_2026-09-08`.
- Evidence-memory subject-systems/reuse R1–R4:
  `company_evidence_memory_subject_systems_r1_2026-09-08`,
  `company_evidence_memory_summary_system_ids_r2_2026-09-09`,
  `company_evidence_multi_source_memory_draft_r3_2026-09-09`, and
  `company_evidence_multi_source_memory_types_r4_2026-09-09`.
- Evidence-first/classification R5:
  `company_evidence_first_knowledge_lookup_rag_v1_full_routing_evidence_classification_r5_2026-09-08`.

The replacement panel and stylesheet retain relevant earlier frontend behavior,
but earlier hooks, API clients, backend files and classification infrastructure
are prerequisites and are not supplied by this ZIP. Historical extracted
transfer folders were reviewed. No earlier production file is carried forward
solely to recreate a full baseline.

## Exact package contents

Production files (also listed in `FILES_TO_COPY.txt`):

1. `frontend/src/components/import/EvidenceImportPanel.tsx`
2. `frontend/src/components/import/EvidenceSectionReview.tsx`
3. `frontend/src/components/import/evidenceReviewModel.ts`
4. `frontend/src/styles/controls.css`

Transfer-only files: `README.md`, `FILES_TO_COPY.txt`, `SHA256SUMS.txt`,
`PRE_DEPLOY_CHECK.py`.

Tests are intentionally excluded. The focused review-model regression tests
remain available in the main repository and company snapshot at
`frontend/src/components/import/evidenceReviewModel.test.ts`.
No backend files, configuration, secrets, certificates, dependency manifests,
lockfiles, migrations, data, generated bundles or private evidence are included.

## Stage, compare, then copy individual files

Transfer the ZIP to a staging directory outside the live repository. The ZIP is
only a transport artifact. These commands assume it arrived in `~/Downloads`:

```sh
STAGING_ROOT="$HOME/company-transfers"
PACKAGE=company_evidence_compact_review_ui_r3_2026-10-06
mkdir -p "$STAGING_ROOT/$PACKAGE"
unzip "$HOME/Downloads/$PACKAGE.zip" -d "$STAGING_ROOT/$PACKAGE"
TRANSFER_DIR="$STAGING_ROOT/$PACKAGE"
TARGET_REPO=/home/coder/projects/cs-innovation

python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO"

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'New file: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Compare any newer or conflicting live edits and merge them deliberately. Do
not run this copy loop unchanged if the comparison reveals such edits:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

python3 "$TRANSFER_DIR/PRE_DEPLOY_CHECK.py" "$TARGET_REPO" --installed
cd "$TARGET_REPO"
docker compose build --no-cache frontend
docker compose up -d --force-recreate --no-deps frontend
```

If files were manually merged, `--installed` reports intentional byte differences;
review those differences and run the normal frontend typecheck/build before
rebuilding. The preflight checks source contracts and hashes; it cannot prove
that all historical backend behavior is deployed.

Only the frontend needs rebuilding. Keep the company's TLS, Nexus settings,
provider assignments, credentials, `.env` files and named volumes. Do not use
volume deletion or pruning commands. The preflight scans active company backend
source and dependency declarations for prohibited provider-specific references;
resolve any reported match before rebuilding.

## Verification

Preparation passed: company snapshot typechecking using the existing local
frontend dependency/type runtime; browser bundling and desktop/mobile interaction
checks; all local frontend tests (11); read-only preflight including installed
candidate hashes and provider-neutral scanning; and ZIP member/hash verification.
Browser checks included company mixed-source default selection, draft inputs,
source exclusion, promotion references and confirmed subject systems. A full
production build passed for the local UI; the company production build and live
gateway/backend behavior must still be verified on the company machine.

On the company machine, refresh the browser after recreating the frontend and check:

1. A mixed document shows section summaries and one systems overview; long
   documents paginate instead of expanding every editor.
2. A section with unavailable classification can be categorized manually.
   Excluding a section removes its links from the overview and preserves its
   exclusion in confirmation.
3. Bulk assignment adds selected system links without removing existing ones.
4. Confirm and ingest; ingestion progress/errors remain under review controls.
5. Open memory promotion below review. All mixed-document child sources are
   selected by default. Exclude one and generate a draft; only the selected
   source IDs should reach the existing draft API.
6. Promotion retains all selected source references and confirmed/reviewed
   subject system IDs. Summary/promotion status remains in the memory panel.

No live gateway request, database write or company deployment is performed
during package preparation.
