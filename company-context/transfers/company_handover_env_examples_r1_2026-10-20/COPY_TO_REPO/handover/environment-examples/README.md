# Company environment examples

These templates are written from the company settings, R22/R24 Compose contract, frontend variable readers and temporary Docling manager. No private `.env` was read to produce them. They are examples to edit privately, not a copy of the outgoing owner's configuration.

The directory below this README mirrors the **company repository root**. When applying the handover ZIP, the templates are already placed at these paths under `COPY_TO_REPO/`; do not copy this extra `environment-examples/` prefix into the live configuration paths.

| Included template, relative to repository root | Real configuration | How to use |
| --- | --- | --- |
| `.env.example` | `.env` | Compose interpolation; copy only if destination is absent, then fill privately |
| `backend/.env.example` | `backend/.env` | Provider-neutral company settings; retain existing working assignments |
| `infra/sql/postgres.env.example` | `infra/sql/postgres.env` | SQL role/database/password; match retained credentials |
| `frontend/.env.example` | `frontend/.env.local` for Vite development | Public API URLs only; Compose builds use the approved Dockerfile/build arguments |
| `scripts/company/docling_runtime/runtime.env.example` | `scripts/company/docling_runtime/.runtime-records/runtime.env` | Reference only: **do not rename/copy it to the live file**; the manager generates token/configuration |

The Docling example is deliberately outside `.runtime-records/`. Copying a template directory there with ordinary permissions can make the manager reject that private directory. Run `bash scripts/company/docling-runtime.sh start` from the company root; it creates the owned 0700 directory and private 0600 config with a random token. Preserve existing records/token during normal recovery.

OpenSearch's `.runtime-records/` contains a server CA, not another app `.env`. There is no separate worker `.env`: backend and both workers load the shared backend env plus generated Docling env, with Compose overrides. The root-level historical `postgres.env.example` and duplicate snapshot trees are not additional current configuration locations.

## Apply without replacing private settings

From the verified target checkout, after installing the examples:

```sh
for example in .env.example backend/.env.example infra/sql/postgres.env.example; do
  destination=${example%.example}
  if [ ! -e "$destination" ]; then
    (umask 077; cp --no-clobber "$example" "$destination")
    printf 'Created private template: %s; fill placeholders before startup.\n' "$destination"
  else
    printf 'Keeping existing private configuration: %s\n' "$destination"
  fi
done
```

Edit the new files privately, retain existing credentials for retained stores, and URL-encode DSN passwords. Do not run the copy loop for generated Docling config. For optional frontend host development, create `frontend/.env.local` from its example only if absent, then replace URLs with browser-reachable dev/proxy endpoints.

Templates use the company 2560-dimensional Qwen3 embedding contract and gateway-compatible clients. They are **not** replacements for the top-level Windows provider configuration. Main/verifier/agent route names are placeholders: use the current approved gateway spelling and preserve working assignments. Bootstrap passwords do not rotate already initialized database/search credentials.

Exclude private env files and runtime/certificate artifacts before editing; see [CA prerequisites](../setup-instructions/01-prerequisites-and-ca.md). Do not commit filled files. Changing private values requires affected consumers to be recreated; copying these documentation/examples alone requires no rebuild or restart.

Detailed configuration: [setup chapter 02](../setup-instructions/02-configuration.md), [temporary Docling](../setup-instructions/04-temporary-docling.md), [OpenSearch](../setup-instructions/05-opensearch.md).
