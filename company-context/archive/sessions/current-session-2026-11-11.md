# November 11, 2026 - docs ZIP audit before porting

The user requested review and updates to the docs ZIP before moving files into
company Coder. No live checkout was connected. The latest docs package was R6;
review covered the handbook revision family and evidence R37/R38.

R6 passed CRC and file-link checks. One member was stale relative to the current
company candidate: docs/ai/conversational-retrieval.md. Updated that owning page,
handover/ai/investigation-workflow.md and the first-use chapter in local and company
documentation. Changes explain concise simple lookups, AI explanation for
non-simple investigations, placement of requested recovery actions and live
acceptance examples. Four stale heading links in the AI/legacy handover were
repaired, also changing company handover/future-changes.md. V6 remains a future
proposal, with no runtime change.

Prepared handbook R7 with the same 107 destination Markdown paths plus transport
README. Exact inventory/hash, dependencies and checks live in the single
[ledger](../../transfers/versions.md#company_handover_md_r7_2026-11-11).
Archive inventory/CRC, source/staging/member equality and file/heading links were
checked. Application tests/builds were not rerun for Markdown-only changes.
Existing baseline HEAD: 9166299; no new commit/tag. Private settings/data untouched.

Unzip locally, compare/merge individual files and copy into remote Coder. Docs
need no rebuild; the described prompt/UI behavior needs R38 or equivalent code.
R5 environment templates and R36 rollback, when applicable, remain separate.
Sending, live installation and model compliance are unverified. User intent to
port is not confirmation that delivery or deployment already happened.

## Later request: single-file command shortcuts

User requested only a Markdown file with whole-workspace rebuild, RAG refresh
and Docling restart, plus local/source-context synchronization. Added matching
handover/shortcut-command.md to the local handbook and company snapshot, and
linked it from both handbook indexes. The file targets company Coder Bash,
not the local Windows/Compose Docling service. Rebuild covers backend/frontend
images and individually recreates API/both workers/frontend while retaining
stateful services and named volumes. Refresh uses app.rag_refresh --apply for
default-team; Docling uses supported stop/start/status/smoke actions.

Recorded additive handbook R8 (single Markdown file, no ZIP requested), checked
against current company Compose, refresh CLI and runtime-manager source. R7
archive is preserved unchanged. Commands were not executed; live readiness,
refresh results and sending/installation remain unverified. No application
source, private configuration, data, models or running services changed.

## Later request: focus setup on repository takeover

User asked whether prerequisite steps 1-3 were needed, requested keeping space
checks and assuming all company access already exists. Replaced access-request
onboarding with opening the shared company repository, checking persistent and
temporary capacity, and retaining private settings/runtime records. CA setup
remains conditional because access alone does not configure certificate trust.
Snapshot Dockerfiles were inspected and remain generic; the documented need to
preserve live company-approved build configuration is retained.

Updated setup-instructions/01-prerequisites-and-ca.md, setup-instructions/README.md,
initial-setup.md and setup-instructions/AGENTS.md under both local and company
handover trees. Updated environment/source guidance and snapshot provenance.
Repaired the checklist's old chapter-01 heading link. Documentation links and
diff checked; no app tests/builds needed or live commands executed. No new
transfer/revision generated; R7/R8 artifacts remain unchanged, next handbook R9.

## Later request: audit all docs and package takeover guidance

User requested extending the takeover rule throughout docs and a new ZIP.
Audited maintained local/company handbook and docs for access onboarding and
setup/source assumptions. Applied the rule to handbook entry points/AGENTS,
company environment/source guidance, docs index/AGENTS and deployment guide,
retaining the earlier prerequisite/setup/checklist edits. Company source guide
now describes its own backend/frontend correctly. Personal local development
requirements and historical/raw evidence retain their separate scope.

Prepared cumulative handbook R9: 108 destination Markdown documents (R7 plus
R8 shortcuts), no code or private settings. Existing packages preserved. Exact
inventory, SHA and dependency/status details are in the single ledger. CRC,
Markdown scope, source/staging/member equality, all destination file/heading
links and diff whitespace checks passed. No app tests/builds or live operations.
Local/company documentation and relevant context synchronized. Sending and live
installation unverified; next handbook R10, evidence R39 unchanged.
