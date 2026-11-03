# Company Docling trial handover — 2026-10-08

## R2 follow-up: direct Python conversion

The user supplied Nexus screenshots showing PyPI packages, including
`docling-slim==2.92.0`, and confirmed no Docling Serve package/image was available.
They invoked company-code-context and authorized making the Python approach work.
The R1 implementation notes below are historical; its pending service/image URL
is no longer a prerequisite for this direct Python trial.

R2 updates the company snapshot and creates
`company-context/transfers/company_docling_python_r2_2026-10-08.zip` plus its loose folder.
It is a nine-file additive overlay requiring R1's source, migration and frontend,
and every earlier prerequisite already documented for R1. If neither is deployed,
copy/merge R1 source then R2 source before building. Do not start the R1 Serve
service. The local Windows v6 application remains on its previous HTTP integration.

The evidence worker derives from the company's built backend image and installs
CPU Docling in /opt/docling. A child process enforces timeout, excludes provider
and database credentials, disables remote inference/downloads, and rejects Python
socket connections. This is not an OS network sandbox. Models mount read-only;
PDF/images use layout/TableFormer/EasyOCR, while office/HTML/Markdown use parsers.
The .markdown alias is copied temporarily to .md for Docling detection. Normalized
artifacts, Qwen embeddings, Postgres lifecycle, explicit confirmation and company
multi-source memory behavior remain. No automatic re-ingestion is introduced.

The archive excludes tests, dependencies and weights. An explicit provisioning
helper fetches model artifacts only on an approved machine; a separate runtime
check loads models and optionally converts an approved sample with container
networking disabled. The build requires the inherited HTTPS company Nexus and CA,
plus Linux/Python 3.13 CPU torch 2.9.1+cpu and torchvision 0.24.1+cpu. Availability
of those dependencies cannot be inferred from the docling-slim screenshot.

Real local office/HTML/Markdown checks use the pinned Docling/core libraries with
available Windows dependencies, not a built company Linux image. Company Nexus
resolution, full clean-image build, actual PDF/image OCR weights, disk/RAM capacity
and deployment remain unverified. No database migration or company action ran.


R2 verification completed: 79 backend tests passed, including six real offline
DOCX/PPTX/HTML/HTM/MD/Markdown conversions. Preflight passed before and after the
R2 overlay; merged Compose validated with placeholder settings. No frontend files
changed in R2. Tests remain in company_code/backend/tests and outside the ZIP.

The user requested a ZIP containing the code for the local v6 Docling trial and
step-by-step instructions for the separate company machine. The company-code-context
skill was applied. The company snapshot, relevant transfer revision READMEs and
file differences were reviewed before preparing a new Docling R1 family.

## Authority and scope

The local v6 working tree supplied conversion changes. `company_code/` supplied
company-specific multi-source memory APIs, review controls, provider-neutral
settings, host networking and external volume contracts. These were merged in an
isolated workspace and verified before updating the targeted snapshot files.
No live company checkout was available. No deployment, migration, registry pull,
database change or remote message was performed.

The package is `company-context/transfers/company_docling_primary_r1_2026-10-08.zip`, with
a matching loose folder and README. It includes 22 production paths, an exact
FILES_TO_COPY.txt, baseline hashes, integrity manifests and read-only preflight.
It is an additive overlay for the documented current company baseline, not a full
repository bootstrap. Earlier prerequisites are named in its README and ledger.
Tests remain in the snapshot and are excluded from the transfer.

## Company adaptations

- Retained multi-source draft/promotion, source IDs, confirmed subject-system
  context, compact review, separate statuses and structured retrieval filters.
- Saved conversion artifacts feed each selected source's memory draft without
  reopening/reconverting the original; selected sections remain isolated.
- Added explicit company CA loading for Docling HTTPS while bypassing ambient
  proxy routing. Existing model clients and assignments are not replaced.
- Carried forward the document processor because conversion requires document
  profile helpers missing from the pre-change snapshot; included structural-noise
  filtering from the current processor.
- Added compose.docling.yaml for memory-only and dedicated evidence workers and
  optional compose.docling-local.yaml for a CPU server bound to localhost.
  Both workers share the company backend image and exact upload volume.
- Preserved main Compose, Dockerfiles, Nexus configuration, credentials, private
  cases, database images and all external data volumes.

## Verification

- 60 adapted backend tests passed, covering conversion, artifact reuse, section
  selection, routes, lifecycle, memory drafts, company multi-source reuse, CA
  handling and workers.
- 12 frontend tests and TypeScript/Vite production build passed.
- Transfer preflight passed before and after application to isolated snapshots.
- Incremental SQL and 28 static repository SQL calls parsed successfully.
- Merged Docker Compose configuration validated with placeholder-only settings.
  The actual Podman 1.0.6 runtime has not been executed locally.
- Three old company memory-test fixtures failed identically before adaptation;
  their successful responses were updated to the existing five-note minimum and
  their unavailable-service expectation to the existing error message. No product
  behavior was changed to satisfy them.

Mocked conversion tests do not establish live OCR quality. The company machine
still needs approved image/service availability, capacity, migration, runtime and
representative-document verification.

## Pending user follow-up

The user said they will attach Nexus screenshots after this packaging task and
are confused about finding the URL. Finish this package with the internal image
setting explicitly pending; inspect the screenshots when supplied. Do not invent
an internal registry path or confuse a PyPI wheel/browser URL with a container
pull reference. Reference upstream target: docling-serve-cpu v1.36.0. Shared
internal Docling is supported if local disk/RAM is insufficient.

The last recorded company home disk had only about 1.1 GiB free. The guide checks
current graphroot, persistent capacity and mounts before pulling/building; avoids
data-volume deletion and host-wide cleanup; and recreates only changed services.
Git branches do not isolate named volumes. Existing uploads remain searchable;
identical reuploads reuse old chunks, and controlled reprocessing is not added.

## Standalone temporary smoke kit follow-up

User supplied updated storage output: /home/coder and Podman graphroot share a
10 GB filesystem with 433 MB free. Root overlay reports 437 GB free shared host
capacity, not a confirmed workspace quota or persistent allocation. User explicitly
requested simple Docling/Torch test files in temporary space. Created a separate
standalone diagnostic R1 ZIP/folder; production R1/R2 and snapshot are unchanged.
No remote company access was available, so the guide runs the kit under a fresh
/tmp directory on the company machine. It uses a separate venv and temporary
cache paths, preserves TLS/Nexus and performs no database or Podman writes.

Synthetic MD/HTML/DOCX and CPU tensor tests passed locally with existing pinned
Docling and CPU Torch inspection dependencies. GPU Torch 2.13.0/torchvision 0.28.0
installation is selected for the company trial but unverified. Missing PDF weights
are reported separately; the PDF sample has embedded text and does not validate
scanned OCR. Optional model retrieval requires an approved reachable source.
