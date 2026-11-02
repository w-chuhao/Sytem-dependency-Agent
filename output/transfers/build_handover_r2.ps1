$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$repo = (Get-Location).Path
$name = 'company_handover_env_examples_r2_2026-11-02'
$dest = Join-Path $repo "output/transfers/$name"
if ((Test-Path $dest) -and (Get-ChildItem $dest -Force | Select-Object -First 1)) { throw 'Package already exists; preserve the existing artifact.' }
New-Item -ItemType Directory -Path $dest -Force | Out-Null
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Write-Text($path, $body) {
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path)) | Out-Null
    [IO.File]::WriteAllText($path, ($body -replace "`r`n", "`n"), $utf8)
}
$files = @{}
function Add-File($source, $target) { $files[$target] = Join-Path $repo $source }
# Review each relevant historical revision and all its archive entries.
Get-ChildItem output/transfers/company_docling*.zip | Where-Object Name -NotMatch 'smoke' | ForEach-Object {
    $archive = [IO.Compression.ZipFile]::OpenRead($_.FullName)
    try {
        foreach ($entry in $archive.Entries) {
            if ($entry.FullName -match '(?i)README.md$') {
                $reader = New-Object IO.StreamReader($entry.Open())
                try { $null = $reader.ReadToEnd() } finally { $reader.Dispose() }
            }
        }
    } finally { $archive.Dispose() }
}
# R1 is incorporated as an explicit cumulative documentation/template baseline.
$prior = Join-Path $repo 'output/transfers/company_handover_env_examples_r1_2026-10-20'
foreach ($path in Get-Content "$prior/FILES_TO_COPY.txt") {
    $old = Join-Path $prior "COPY_TO_REPO/$path"
    if (Test-Path $old) { $files[$path] = $old }
}
Get-ChildItem handover -Recurse -File | ForEach-Object {
    $relative = $_.FullName.Substring($repo.Length + 1).Replace('\','/')
    Add-File $relative $relative
}
rg --files backend frontend docs -g AGENTS.md | ForEach-Object {
    $relative = $_.Replace('\','/')
    Add-File $relative $relative
}
Get-ChildItem company_code/scripts/company,company_code/backend/migrations -Recurse -File | Where-Object { $_.Extension -in '.py','.sh','.sql','.md','.txt' -and $_.FullName -notmatch '__pycache__' } | ForEach-Object {
    $relative = $_.FullName.Substring($repo.Length + 1).Replace('\','/')
    Add-File $relative ($relative -replace '^company_code/','')
}
Add-File 'backend/migrations/20261014_evidence_chunk_parents.sql' 'backend/migrations/20261014_evidence_chunk_parents.sql'
Add-File 'backend/migrations/AGENTS.md' 'backend/migrations/AGENTS.md'
Add-File 'company_code/AGENTS.md' 'AGENTS.md'
foreach ($path in ($files.Keys | Sort-Object)) {
    $target = Join-Path $dest $path
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
    [IO.File]::Copy($files[$path], $target)
}
# Adapt guides to their deployed company location, rather than shipping local-provider guidance.
foreach ($path in @('backend/AGENTS.md','backend/app/AGENTS.md','frontend/AGENTS.md')) {
    $body = Get-Content (Join-Path $dest $path) -Raw
    $body = $body -replace 'local FastAPI backend','company FastAPI backend'
    $body = $body -replace '(?s)- This local backend is not automatically.*?provider settings\.','- Use the live company source and root AGENTS.md as authority. Preserve provider-neutral AI clients, private settings and later merged overlays.'
    Write-Text (Join-Path $dest $path) $body
}
$rootGuide = Get-Content "$dest/AGENTS.md" -Raw
Write-Text "$dest/AGENTS.md" ($rootGuide + "`n## Handover navigation`n`nStart at handover/README.md. Use handover/initial-setup.md for installation and handover/future-changes.md for updates and recovery. Follow the nearest AGENTS.md in backend/, frontend/, docs/ and handover/ to read only the relevant branch.`n")
Write-Text "$dest/scripts/company/docling_runtime/AGENTS.md" ((Get-Content "$dest/scripts/company/docling_runtime/AGENTS.md" -Raw).Replace('../../../../handover/', '../../../handover/'))
Write-Text "$dest/frontend/AGENTS.md" ((Get-Content "$dest/frontend/AGENTS.md" -Raw) -replace 'The company Coder frontend may differ from this local source\. Compare the\s+live checkout and `\.\./company_code/frontend/` before company deployment\.', 'Compare incoming transfers with the live checkout before replacing frontend source.')
Write-Text "$dest/backend/migrations/README.md" @'
# Company migrations and explicit data operations

All schema and migration helpers live here. See ../../handover/initial-setup.md
and ../../handover/future-changes.md for commands, examples and prerequisites.
company_setup_migrations.py supplies the ordered backend/memory, evidence and
Docling SQL plan for scripts/company/fresh-setup.sh. The two company_* SQL files
are fresh-database inputs; dated SQL files are conditional existing-schema upgrades.
Frontend has no SQL migration. Parent passages use 20261014_evidence_chunk_parents.sql.
Graph normalization, re-embedding and clearing are separate explicit operations.
Installing these files does not authorize running SQL or clearing any database.
'@
Write-Text "$dest/scripts/company/AGENTS.md" @'
# Company operator scripts

Read ../../handover/initial-setup.md or ../../handover/future-changes.md first.
fresh-setup.sh coordinates retained-store setup; docling-runtime.sh manages the
host converter. docling_runtime/AGENTS.md maps its Python helpers. Schema and
migration files live in ../../backend/migrations/. Check the live checkout,
script help and retained volumes before invoking setup or data operations.
'@
$paths = @($files.Keys | Sort-Object)
Write-Text "$dest/FILES_TO_COPY.txt" (($paths -join "`n") + "`n")
$inventory = ($paths | ForEach-Object { '- `' + $_ + '`' }) -join "`n"
Write-Text "$dest/README.md" @'
# Company handover, scripts and agent directory — R2

Prepared 2 November 2026. Cumulative within the handover/environment-example
family: incorporates and supersedes R1 (20 October). R1 need not be installed.
This includes the entire current handover, its configuration examples, all
current scoped backend/frontend/docs/handover AGENTS.md guides, a company root
guide, and the consolidated company operator scripts and migration directory.
Company-specific guides replace local-provider guidance where necessary.
Snapshot-only company_code/ and historical output/transfers/ agent guides are
not deployed: their corresponding live paths are mapped to the checkout root.
Tests/AGENTS.md is documentation; no test code is included.

The operator script set carries forward Docling R9 cumulative (applicable
R1–R8), R10 PostgreSQL 18 correction and R11 migration layout. These revisions
were reviewed; only their current operator scripts are included, not their
Dockerfiles, Compose, application code or infrastructure. Requires that compatible
R9/R10 company runtime/infrastructure already exists. R11's five operator files
are included, so it need not be separately copied. Fresh SQL is included for
reference/setup, never automatically executed. The parent-passage SQL is from
the R20/R22 schema baseline; apply only after checking the existing database.

RAG refresh, parent/evidence/memory backfills and evaluation are commands in the
application, not moved scripts. This ZIP does not install or replace them.
Refresh requires R30 plus R29, R22 (incorporates R20/R21), R23/R24, evidence
R5–R19, AI-agent R1–R6 and Docling R9/R10 or equivalent merged code. Retain R31
review/invalidation changes if installed; never replace newer app code with
the older snapshot. Run command --help against the live code before use.

## Stage, compare and copy

Extract outside the company checkout. Change paths to your actual locations:

```sh
mkdir -p "$HOME/transfer-staging"
unzip /path/to/company_handover_env_examples_r2_2026-11-02.zip -d "$HOME/transfer-staging"
TRANSFER_DIR="$HOME/transfer-staging/company_handover_env_examples_r2_2026-11-02"
TARGET_REPO=/home/coder/projects/cs-innovation
(cd "$TRANSFER_DIR" && sha256sum -c SHA256SUMS.txt)
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

Review every difference. Merge newer or conflicting live edits individually;
use the following loop only when all listed replacements have been reviewed.
Existing private .env files are retained; .env.example files are templates.

```sh
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/$path" "$TARGET_REPO/$path"
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
cd "$TARGET_REPO"
bash -n scripts/company/fresh-setup.sh scripts/company/docling-runtime.sh
python3 -m py_compile backend/migrations/company_setup_migrations.py scripts/company/docling_runtime/setup.py
bash scripts/company/fresh-setup.sh --check
```

The check requires the existing company tools, private files and retained
volumes. Installing this documentation/operator layout needs no image rebuild,
container recreation, SQL execution or data clearing. Do not run plain setup,
re-embedding, migration --apply or clearing as an installation test. Future
backend/worker changes use the rebuild instructions in handover/future-changes.md.
Shell wrappers can be invoked with bash; the copy loop intentionally uses 0644.

## Moved files and old paths to retire

Only remove each old file after comparing/merging its live edits and confirming
the destination works. These paths are relative to TARGET_REPO:

| Old path | Current destination |
| --- | --- |
| handover/commands/initial-setup/README.md | handover/initial-setup.md |
| handover/commands/future-changes/README.md | handover/future-changes.md |
| handover/commands/README.md | handover/README.md plus the two command guides above |
| backend/scripts/clear_postgres_tables.sql | backend/migrations/clear_postgres_tables.sql |
| backend/scripts/migrate_simplified_graph_schema.py | backend/migrations/migrate_simplified_graph_schema.py |
| backend/scripts/reembed_qwen3_embedding_4b.py | backend/migrations/reembed_qwen3_embedding_4b.py |

The SQL clearing script's command-path comment changed; compare its SQL body.
Compare all Python content, including any company model adaptations. Update
local automation and links pointing to old paths before removing them. Example
comparison (repeat for each row):

```sh
diff -u "$TARGET_REPO/backend/scripts/reembed_qwen3_embedding_4b.py" "$TARGET_REPO/backend/migrations/reembed_qwen3_embedding_4b.py" || true
rg -n 'backend/scripts/(clear_postgres_tables|migrate_simplified_graph_schema|reembed_qwen3_embedding_4b)|handover/commands/' "$TARGET_REPO" -g '*.md' -g '*.py' -g '*.sh'
```

After reviewing all six rows and repairing active references, remove only the
listed old files if present. Run from the verified checkout:

```sh
cd "$TARGET_REPO"
rm -f -- handover/commands/initial-setup/README.md handover/commands/future-changes/README.md handover/commands/README.md
rm -f -- backend/scripts/clear_postgres_tables.sql backend/scripts/migrate_simplified_graph_schema.py backend/scripts/reembed_qwen3_embedding_4b.py
rmdir -- handover/commands/initial-setup handover/commands/future-changes handover/commands 2>/dev/null || true
```

rmdir removes only empty directories. Keep backend/scripts/: evaluators or
company-local scripts can still live there. Keep scripts/company/docling_runtime/
and its private runtime records, SQL files, Compose, Dockerfiles, certificates,
private env files, uploads, model assets, all named volumes and historical ZIPs.
Do not delete another folder merely because it is absent from this bundle.

## Where to start and verification boundary

Open handover/README.md, then initial-setup.md or future-changes.md. Each has a
scenario summary and examples. Agents start at AGENTS.md and follow scoped maps.
docs/ AGENTS.md maps existing design documents: those documents must already
exist in the live checkout; this is not a complete docs/ or application export.
Snapshot/history references in handbook chapters are contextual and may be
absent on the company laptop. Use the live source as authority.

No credentials, private environment files, certificates, model weights, test
code or JSON archive members are packaged. No JSON rename is needed. Local
packaging verifies exact file inventory and SHA256 ZIP contents. Live company
deployment, script execution, databases and service health remain unverified.

FILES_TO_COPY.txt lists every requested deployment path, including handbook
READMEs and agent guides. This README, file list and SHA256SUMS.txt remain in
staging. The ZIP only transports the folder; deploy individual listed files.

## Exact included deployment files

'@
[IO.File]::AppendAllText("$dest/README.md", "`n$inventory`n", $utf8)
$sums = foreach ($path in $paths) { (Get-FileHash -LiteralPath "$dest/$path" -Algorithm SHA256).Hash.ToLower() + '  ' + $path }
Write-Text "$dest/SHA256SUMS.txt" (($sums -join "`n") + "`n")
$zip = "$dest.zip"
[IO.Compression.ZipFile]::CreateFromDirectory($dest, $zip, [IO.Compression.CompressionLevel]::Optimal, $true)
$archive = [IO.Compression.ZipFile]::OpenRead($zip)
try {
    foreach ($entry in $archive.Entries) {
        if ($entry.FullName.EndsWith('.json')) { throw 'JSON member found' }
        if ($entry.Name -eq '') { continue }
        $stream = $entry.Open()
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') } finally { $sha.Dispose(); $stream.Dispose() }
        $relative = $entry.FullName.Substring($name.Length + 1)
        if ($hash -ne (Get-FileHash -LiteralPath "$dest/$relative" -Algorithm SHA256).Hash) { throw "Hash mismatch: $relative" }
    }
} finally { $archive.Dispose() }
Write-Output "Verified $($paths.Count) deployment files; ZIP: $zip"
