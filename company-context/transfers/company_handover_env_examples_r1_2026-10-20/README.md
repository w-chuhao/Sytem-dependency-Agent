# Company handover and environment examples R1

Prepared 20 October 2026. Independent documentation/template family, revision R1.
There are no earlier revisions in this family to incorporate or require. This is
not a cumulative application release and contains no runtime code overlays.
The user explicitly requested deploying the handover documents, AGENTS.md and
company environment examples, so those are the exact FILES_TO_COPY.txt paths.

## What is included

- The entire current handover/ folder, including the detailed setup guide.
- The existing company_code/AGENTS.md, copied verbatim as root AGENTS.md for the
  company checkout. The local Windows AGENTS.md is not substituted into Coder.
- Five placeholder-only configuration examples at repository-relative locations.
- Transport-only README, ENVIRONMENT_EXAMPLES.md, FILES_TO_COPY.txt, preflight.py
  and SHA256SUMS.txt. Do not copy these transport helpers into the live repository.

No private .env/postgres.env/runtime.env files, tokens, certificates, private cases,
tests, production application code, dependencies, database data, model weights or
.json members are included. No JSON renaming is necessary. Documentation may name
JSON paths, but the referenced private files are not transported.

COPY_TO_REPO/ mirrors the repository root:

```text
COPY_TO_REPO/
  AGENTS.md
  .env.example
  backend/.env.example
  frontend/.env.example
  infra/sql/postgres.env.example
  scripts/company/docling_runtime/runtime.env.example
  handover/
    README.md
    architecture/  development/  data/  ai/  company/
    quality/  roadmap/  reference/  setup-instructions/
    environment-examples/
```

The environment-example source copies inside handover/ intentionally accompany
its documentation; the five copies at root-relative paths are ready to install.
Use the real filename AGENTS.md, not agent.md. Review/merge an existing live
AGENTS.md or newer handover edits before replacing them.

## Existing checkout and runtime prerequisites

This bundle can install documentation/examples in an existing company repository.
It cannot create a runnable company checkout by itself. Application source,
approved Dockerfiles/Nexus/CA configuration, private settings, volumes and approved
assets must already be obtained through the company process. Detailed instructions
describe the evidence R22-R24, agent R6 and Docling R9/R10 context and their prior
prerequisites or equivalent merged behavior. No earlier production revision is
included here, installed by this bundle, or proven live by its presence.

Handover links to backend/, frontend/, docs/, company_code/ and output/transfers/
are repository references, not extra application/source archives hidden in this
bundle. Follow them where those paths exist in the target checkout; maintain the
current company source/docs separately. The internal handover chapters and all
five environment templates are included.

## Stage outside the target repository

Put this ZIP in a staging location outside the company checkout. Extract there;
do not put the ZIP inside the target repository or unzip over live files.

```sh
mkdir -p "$HOME/handover-staging"
unzip /path/to/company_handover_env_examples_r1_2026-10-20.zip -d "$HOME/handover-staging"
TRANSFER_DIR="$HOME/handover-staging/company_handover_env_examples_r1_2026-10-20"
TARGET_REPO=/path/to/verified/company/checkout
python3 -B "$TRANSFER_DIR/preflight.py" --target "$TARGET_REPO"
```

The standard-library preflight requires Python 3.10+ and is read-only. It verifies
all file hashes, exact requested copy scope and safe destination containment. It
does not inspect private env values, change source or validate runtime readiness.

## Compare, back up, then copy individual reviewed files

```sh
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    diff -u "$TARGET_REPO/$path" "$TRANSFER_DIR/COPY_TO_REPO/$path" || true
  else
    printf 'NEW: %s\n' "$path"
  fi
done < "$TRANSFER_DIR/FILES_TO_COPY.txt"
```

If any live documentation/example is newer or conflicting, merge it deliberately.
Do not run the full replacement loop unchanged for such paths. Set REVIEWED_FILES
to a checked list excluding manually merged paths if needed. All list entries
must remain relative to the repository root as in FILES_TO_COPY.txt.

```sh
REVIEWED_FILES="$TRANSFER_DIR/FILES_TO_COPY.txt"
BACKUP_DIR="$HOME/handover-backups/r1-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BACKUP_DIR"
while IFS= read -r path; do
  if [ -f "$TARGET_REPO/$path" ]; then
    install -D -m 0644 "$TARGET_REPO/$path" "$BACKUP_DIR/$path"
  fi
done < "$REVIEWED_FILES"
while IFS= read -r path; do
  install -D -m 0644 "$TRANSFER_DIR/COPY_TO_REPO/$path" "$TARGET_REPO/$path"
done < "$REVIEWED_FILES"
```

Deployment uses the individual listed files; COPY_TO_REPO/ itself is not a new
folder to place inside the live checkout. No filled private configuration path
appears in the copy list, and examples remain examples until edited separately.

## Create private files only when absent

Read ENVIRONMENT_EXAMPLES.md and handover/environment-examples/README.md first.
Add private destinations to local exclusions before editing. Existing working
private files should be retained and amended manually if required.

From the verified target root:

```sh
cd "$TARGET_REPO"
for example in .env.example backend/.env.example infra/sql/postgres.env.example; do
  destination=${example%.example}
  if [ ! -e "$destination" ]; then
    (umask 077; cp --no-clobber "$example" "$destination")
    printf 'Created private template: %s; fill placeholders before startup.\n' "$destination"
  else
    printf 'Preserving existing configuration: %s\n' "$destination"
  fi
done
```

Do not copy the Docling example into .runtime-records. Its manager generates the
real authenticated file and enforces its permissions. The optional frontend file
is for development public URLs, never model keys or database passwords.

## Verification and service impact

Open handover/README.md and handover/setup-instructions/README.md in the target.
Confirm AGENTS.md is the reviewed company version and the five examples are at
the paths above. Applying docs/examples alone needs no build, migration, container
recreation or service restart. If you later change real runtime environment values,
follow the setup guide's consumer recreation rules and functional acceptance.
No company deployment, env replacement or live service test is performed by this
packaging task.

## Exact included repository files

The following list exactly matches FILES_TO_COPY.txt. Transport-only helpers above
are additional archive members and are not deployed:

- `.env.example`
- `AGENTS.md`
- `backend/.env.example`
- `frontend/.env.example`
- `handover/README.md`
- `handover/ai/investigation-workflow.md`
- `handover/ai/memory-and-review.md`
- `handover/architecture/product-and-status.md`
- `handover/architecture/system-design.md`
- `handover/company/environment.md`
- `handover/company/operations.md`
- `handover/company/source-and-revisions.md`
- `handover/data/neo4j.md`
- `handover/data/postgres.md`
- `handover/data/rag-and-opensearch.md`
- `handover/development/backend.md`
- `handover/development/frontend.md`
- `handover/environment-examples/.env.example`
- `handover/environment-examples/README.md`
- `handover/environment-examples/backend/.env.example`
- `handover/environment-examples/frontend/.env.example`
- `handover/environment-examples/infra/sql/postgres.env.example`
- `handover/environment-examples/scripts/company/docling_runtime/runtime.env.example`
- `handover/quality/verification-and-evaluation.md`
- `handover/reference/glossary-and-source-map.md`
- `handover/roadmap/future-platform.md`
- `handover/setup-instructions/01-prerequisites-and-ca.md`
- `handover/setup-instructions/02-configuration.md`
- `handover/setup-instructions/03-company-containers-and-databases.md`
- `handover/setup-instructions/04-temporary-docling.md`
- `handover/setup-instructions/05-opensearch.md`
- `handover/setup-instructions/06-testing-and-first-use.md`
- `handover/setup-instructions/07-recovery-and-maintenance.md`
- `handover/setup-instructions/08-local-development.md`
- `handover/setup-instructions/09-setup-history.md`
- `handover/setup-instructions/README.md`
- `infra/sql/postgres.env.example`
- `scripts/company/docling_runtime/runtime.env.example`
