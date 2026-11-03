# CSV import preview pagination — R1

Prepared October 20, 2026. First revision in the independent **CSV import preview
pagination** family. This is a narrow, additive frontend overlay, not a cumulative
application release. No earlier R revision is incorporated or required in this
family. It requires the existing editable CSV import flow and its current
ImportRowCard callback contract; no earlier evidence-import, graph-workspace,
AI-agent or backend transfer is required specifically by this change.

The company snapshot and historical transfer file lists were checked. No earlier
transfer replaces ImportPreview.tsx. Earlier evidence-import frontend R1–R3 and
graph-workspace R1–R2 modify separate files. Their controls.css, evidence panel,
chat, provider settings and deployment files are excluded and remain intact.
The company snapshot is a preparation candidate, not a live checkout capture.

## Behavior

- Five editable CSV rows per page; rows with validation issues appear first.
- Original CSV row numbers and order within each issue/ready group are retained.
- Previous/Next, numbered navigation and visible row/page counts. Numbered buttons
  use a sliding window of at most five buttons for large uploads.
- Edits remain in the parent import state when changing pages. All rows remain
  available to the existing explicit Apply edited rows action, in CSV order.
- Existing fields, validation messages, graph behavior and APIs are preserved.
  Pagination changes only the display list. Clearing the preview resets its page.
  Validation messages still reflect the backend's most recent validation result.

## Exact included files

Production paths (the complete FILES_TO_COPY.txt):

1. frontend/src/components/import/ImportPreview.tsx
2. frontend/src/components/import/importPreviewPagination.ts
3. frontend/src/styles/import-preview.css

Transfer-only: README.md, FILES_TO_COPY.txt, BASELINE.sha256, MANIFEST.sha256,
preflight.mjs. No tests, JSON files, dependencies, built assets, backend files,
settings, secrets, certificates, migrations or data are included. No JSON rename
is needed. Tests are retained locally and in company_code/, outside the ZIP.

## Stage, compare and copy individual files

The ZIP is only transport. Transfer it to a staging directory **outside** the
target repository and extract there. Example Linux/Coder commands (set the ZIP
location and target path to your actual paths):

```sh
STAGING_DIR="$HOME/transfer-staging/csv-preview-r1"
mkdir -p "$STAGING_DIR"
unzip /path/to/company_csv_import_preview_pagination_r1_2026-10-20.zip -d "$STAGING_DIR"
TRANSFER_DIR="$STAGING_DIR"
TARGET_REPO=/home/coder/projects/cs-innovation

node "$TRANSFER_DIR/preflight.mjs" "$TARGET_REPO"

while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'New file: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Stop on any preflight failure. If a file has newer or conflicting live edits,
merge the pagination changes into that file; do not run the copy loop unchanged.
Baseline hashes normalize CRLF to LF. Already-applied matching files are accepted.
Preflight scans active source/dependency declarations for disallowed company
provider references without reading private environment files.

After reviewing the comparison and a successful preflight:

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"

cd "$TARGET_REPO/frontend"
npm run typecheck
npm run build
cd "$TARGET_REPO"
docker compose build --no-cache frontend
docker compose up -d --force-recreate --no-deps frontend
docker compose ps
```

Use existing company dependency/Nexus configuration. Rebuild/recreate **frontend
only**. The company wrapper uses Podman Compose 1.0.6; verify that the frontend
container was actually recreated. Preserve all private settings and named volumes.
Open the Coder-forwarded frontend port 8080 and refresh.

## Verification and acceptance

Local TypeScript/production build and frontend tests cover ordering, all-page
reachability, empty/short/exact/final pages, bounded page buttons, retained edited
data/stable IDs and original CSV serialization order. Component render checks
cover five editable cards, issue-first order, page counts, disabled navigation
and accessible page labels. Company files are byte-identical to the locally
verified implementation. No live company deployment or browser check is claimed.

On the company UI, preview at least 12 rows with issues late in the CSV. Check
that the issue rows lead page 1, pages show 1–5 / 6–10 / 11–12, the first Previous
and last Next controls are disabled, and an edit persists after Next then Previous.
Verify source-system selection and all existing target/protocol/propagate fields.
Apply only when you intend to write; confirm every intended row is included,
including rows on other pages. Check clear/reload and a narrow/mobile viewport.

For rollback, restore the previous ImportPreview.tsx from your own reviewed
checkout backup and rebuild/recreate frontend. The two new unreferenced files may
remain; no database or backend rollback is required.
