# Environment template destinations

All five templates below are already at the correct paths under COPY_TO_REPO/.

| Template | Private destination / use |
| --- | --- |
| .env.example | Repository-root .env; fill Compose secrets privately |
| backend/.env.example | backend/.env; company gateway/database/search settings |
| infra/sql/postgres.env.example | infra/sql/postgres.env; retained SQL credentials |
| frontend/.env.example | Optional frontend/.env.local; public browser endpoints only |
| scripts/company/docling_runtime/runtime.env.example | Reference for generated .runtime-records/runtime.env; do not copy/rename it into the private generated path |

Never overwrite an existing private env file. Preserve working database passwords,
model roles, TLS trust and runtime tokens. The Docling manager generates its real
private configuration with correct ownership/permissions; run its start command.
Workers share backend settings; OpenSearch CA runtime state is a certificate, not
another env file. These are company examples, not the Windows provider settings.

Detailed safe creation commands and configuration precedence are in
[COPY_TO_REPO/handover/environment-examples/README.md](COPY_TO_REPO/handover/environment-examples/README.md).
Only templates are transported. No private configuration was read to create them.
