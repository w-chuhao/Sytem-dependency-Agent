# Company Docling: confirmed temporary trial and next implementation plan

Implementation follow-up: R3–R8 source and transfers now exist. The latest
R8 additive correction retains database/upload volumes and uses one Compose file
plus the host runtime launcher. See [current October 9 progress](../../../docs/company-context/current-session-2026-10-09.md)
for prerequisites, six changed files, record clearing and pending rollout checks.
The plan below is historical; it does not confirm deployment.

Recorded 2026-10-09. This is the handover for the next implementation chat.
The user confirmed the standalone Torch/Docling trial works on company Coder
and selected temporary storage for the conversion runtime only. Application
code, configuration, volumes and durable data must remain in the existing
persistent home directory. This document records the result and requested plan;
the production integration described below has not been implemented yet.

## 1. Confirmed working baseline

The user extracted the complete diagnostic R2 kit into:

```text
/home/coder/projects/TRIAL_DIR
```

The kit is:

- [Diagnostic R2 README](../../../output/transfers/company_docling_temp_smoke_r2_2026-10-08_txt/README.md).
- `output/transfers/company_docling_temp_smoke_r2_2026-10-08_txt.zip`.
- The corresponding loose folder under `output/transfers/`.

It installed a separate Python environment and generated synthetic documents
under temporary storage. The user reported this exact successful result:

```text
PASS: Torch import, torchvision import and CPU matrix calculation.
Docling: 2.92.0
PASS: MD conversion and expected text; tables: 1
PASS: HTML conversion and expected text; tables: 1
PASS: DOCX conversion and expected text; tables: 0
PDF/OCR: NOT TESTED. Needs layout/table/EasyOCR weights; see README.
Tests finished. Temporary environment: /tmp/docling-smoke.3cXW4d
```

Treat this as user-confirmed execution on the company machine, not merely the
earlier local Windows verification. The path is a historical observation and
may disappear; it must not become a hard-coded production requirement.

Confirmed:

- Torch and torchvision import and perform a CPU calculation.
- Docling 2.92.0 converts Markdown, HTML and DOCX locally.
- Markdown and HTML sample tables become structured Docling tables.
- DOCX table count zero is expected: that sample contains no table.
- The temporary installation approach works for these basic tests.

Not confirmed:

- PDF model loading, scanned PDF/image OCR, PDF table extraction or PPTX.
- Production ingestion, review, indexing, citations or memory promotion through
  the application using this temporary runtime.
- Restoration after workspace replacement, automatic process supervision or
  end-to-end recovery of a conversion interrupted by workspace shutdown.
- Availability of layout/TableFormer/EasyOCR weights from an accessible source.

### Dependency versions: preserve the tested direction

The diagnostic requirements request this combination:

```text
torch==2.13.0
torchvision==0.28.0
docling-core==2.73.0
docling-ibm-models==3.13.0
docling-parse==5.3.2
easyocr==1.7.2
docling-slim[standard,feat-ocr-easyocr]==2.92.0
```

The posted output explicitly confirms Docling 2.92.0, but omits Torch's printed
version/build lines and a full dependency inventory. Use the requirements as the
requested baseline; capture actual installed versions before declaring the whole
environment exactly reproduced. Do not replace Docling with 2.123.1 simply because
that wheel also appears in Nexus. It requires different companion packages and
was not the version tested here.

Accept a GPU-enabled Torch distribution when that is what Nexus supplies, while
explicitly forcing conversion and tensors onto CPU. A GPU-enabled package does
not mean the application must call a remote GPU/model service. Its GPU libraries
can substantially increase installation size. The production R2 CPU-only wheel
pins and CUDA rejection are not the successful diagnostic baseline.

## 2. Storage constraint and user-selected direction

The user reported:

| Item | Reported observation | Implication |
| --- | --- | --- |
| `/home/coder` | `/dev/sdo`, ext4, 9.8 GB, 433 MB free | Keep durable data here; do not add large conversion dependencies |
| Podman graphroot | `/home/coder/.local/share/containers/cs-innovation-storage` | Existing images and named volumes remain here |
| `/` including `/tmp` | Container overlay, 437 GB free on the backing filesystem | Candidate temporary space; not an assigned persistent capacity |
| RAM from `free -h` | 59 GiB available | Reported view only; container memory limits were not checked |

The platform team is unavailable for the time being. Do not make contacting them,
expanding storage or obtaining a Docling Serve image a prerequisite for basic
implementation. Work from the proven temporary Python installation.

The root overlay is not a persistent alternative to home. Files may survive some
process/container restarts but can disappear on workspace/container replacement.
The reported 437 GB is shared backing capacity, not a guarantee of the workspace's
quota. Check available space before installation and report quota failures clearly.

### Required storage split

| Persistent under current `/home/coder` | Rebuildable under `/tmp` |
| --- | --- |
| Repository, setup/start scripts and dependency specifications | Docling/Torch virtual environment and their transitive libraries |
| Private `.env`, credentials and company CA configuration | Pip/build scratch directories and bytecode caches |
| Existing Postgres and Neo4j named volumes | Hugging Face, Torch, EasyOCR and Docling runtime caches |
| Evidence uploads and saved conversion artifacts | Model weights, only if a reachable approved source can restore them |
| Job/review state, audit and converter provenance in Postgres | Per-request conversion scratch files and temporary service process state |
| Small installed-version/requirements/checksum records | The disposable conversion process itself |

"Only Docling and PyTorch in temporary storage" includes their necessary
dependencies, caches, model files and a small conversion-only service wrapper.
It does not mean moving the full backend or database stack there.

Preserve these exact established named-volume identities:

```text
cs-innovation_htx-postgres-data
cs-innovation_htx-neo4j-data
cs-innovation_htx-neo4j-logs
cs-innovation_evidence_uploads
```

Expected mounts include Postgres `/var/lib/postgresql`, Neo4j `/data` and `/logs`,
and shared uploads `/app/data/evidence_uploads`. Verify against live inspection
before deployment; the snapshot is not proof of current mounted data.

Do not change Podman's graphroot, migrate named volumes to `/tmp`, replace them
with new empty volumes, prune volumes, or reset Podman. A persistent bind-mount
migration was discussed earlier but is unnecessary for this selected plan.
Existing Podman image storage also stays where it is. Avoid introducing another
large Docling image into that storage.

## 3. Pip/Nexus diagnosis that made the trial usable

The documented company package index is:

```text
https://nexus.ngine.htd.gov.sg/repository/public-pypi-pxy/simple/
```

The host shell initially had no installed Torch; `ModuleNotFoundError` from its
ordinary Python did not prove that Nexus packages or the isolated runtime failed.
Run checks with the temporary environment's interpreter or its `run.sh`.

The original installer stopped with a generic index/CA message. Diagnosis showed:

```text
Index protocol: https
Index hostname: nexus.ngine.htd.gov.sg
Index accepted: True
trusted-host configured: True
Extra indexes accepted: True
```

The blocker was the installer's refusal of `trusted-host`, not a bad index URL.
Its initial check did not actually establish whether the CA worked. The follow-up
run used a process-local override: capture the existing approved index/extra indexes
and certificate settings, remove the inherited TLS bypass, and ignore pip config
files for that child process. Saved company pip configuration was left unchanged.
The user subsequently reported the successful output above.

The next implementation should incorporate that approach into the simple launcher
instead of making the user repeat a diagnostic sequence. Preserve TLS verification,
company proxy/environment routing where needed, authentication, `PIP_CERT`,
`PIP_CLIENT_CERT` and applicable `SSL_CERT_FILE`/system trust. Do not print credentials
or resolved URLs containing them. Do not modify global/user pip configuration or
add public index fallbacks. Capture necessary existing configuration before disabling
config loading; ignoring files first can discard the working CA or index.

## 4. Commands available now: rerun or rebuild the standalone trial

### Reuse the successful environment, if it still exists

```bash
cd /tmp/docling-smoke.3cXW4d
bash run.sh
```

This reruns CPU and basic document checks, not a production service. It does not
need a new package download if the existing environment is intact. If the path is
gone, rebuild from the persistent extracted test files using the next block.

### Fresh rebuild with the known trusted-host workaround

The unchanged diagnostic R2 launcher alone can still hit the trusted-host guard.
Use this full command sequence from the persistent kit folder when that setting
remains configured. It creates a new temporary environment and reruns the tests:

```bash
cd "$HOME/projects/TRIAL_DIR"

python3 - <<'PY'
import os
import subprocess
import prepare as p

env = dict(os.environ)
env["PIP_INDEX_URL"] = (
    env.get("PIP_INDEX_URL")
    or p.pip_config("install.index-url")
    or p.pip_config("global.index-url")
    or "https://nexus.ngine.htd.gov.sg/repository/public-pypi-pxy/simple/"
)
extras = " ".join([
    env.get("PIP_EXTRA_INDEX_URL", ""),
    p.pip_config("install.extra-index-url"),
    p.pip_config("global.extra-index-url"),
]).strip()
if extras:
    env["PIP_EXTRA_INDEX_URL"] = extras

for variable, setting in [("PIP_CERT", "cert"), ("PIP_CLIENT_CERT", "client-cert")]:
    value = (
        env.get(variable)
        or p.pip_config("install." + setting)
        or p.pip_config("global." + setting)
    )
    if value:
        env[variable] = value

env.pop("PIP_TRUSTED_HOST", None)
env["PIP_CONFIG_FILE"] = "/dev/null"
raise SystemExit(subprocess.call(["bash", "start_trial.sh"], env=env))
PY
```

If configuration is already acceptable, the kit's original shorter command is:

```bash
bash "$HOME/projects/TRIAL_DIR/start_trial.sh"
```

Every launcher invocation currently creates a fresh `/tmp/docling-smoke.*`
environment. Resume an interrupted installation in its printed directory rather
than continually creating new copies. Avoid automatic deletion of arbitrary
temporary paths or the currently running environment.

### Capture the working dependency inventory before it disappears

These are optional read-only queries plus small persistent report writes:

```bash
RUNTIME_PY=/tmp/docling-smoke.3cXW4d/.venv/bin/python
RECORD_DIR="$HOME/projects/TRIAL_DIR/runtime-records"
mkdir -p "$RECORD_DIR"
"$RUNTIME_PY" --version > "$RECORD_DIR/python-version-2026-10-09.txt"
"$RUNTIME_PY" -m pip freeze --all > "$RECORD_DIR/requirements-installed-2026-10-09.txt"
cd /tmp/docling-smoke.3cXW4d
bash run.sh
```

Inspect any freeze file for credential-bearing direct package URLs before sharing
or committing it. A requirements file with a few top-level pins is a starting
point, not full reproducibility. The next implementation should lock transitive
dependencies, record Python/architecture and validate package availability through
the approved Nexus. Do not silently switch to whatever version is newest.

### Optional PDF check when actual weights are available

```bash
cd /tmp/docling-smoke.3cXW4d
bash run.sh --pdf --models /actual/path/to/docling-models
```

Replace the model path. The basic trial does not obtain weights automatically.
`fetch_models.py` is an explicit provisioning helper, not an ingestion fallback.
If an approved model source is reachable, follow the diagnostic README's download
instructions with destination under the temporary runtime. Otherwise leave PDF/OCR
unverified. Do not claim wheels named `docling-ibm-models` contain all trained weights.

## 5. Recommended production integration for the next chat

### Keep the heavy environment outside the existing Podman image store

Recommended approach: a conversion-only Python service runs in the Coder host's
temporary virtual environment; the existing persistent application/evidence worker
calls it over a local HTTP boundary. It is on the same Coder workspace, not a new
remote company server. No platform provisioned VM or Docling Serve image is required.

```text
Persistent application API and evidence worker
  -> persistent upload + durable Postgres preparation job
  -> local conversion-only HTTP process
       code/launch specification: persistent repository
       Python environment/dependencies/models/scratch: /tmp
  -> structured conversion result
  -> existing normalization + persistent saved conversion artifact
  -> review + explicit confirmation
  -> company Qwen embedding service
  -> Postgres/pgvector evidence and memory workflows
```

This architecture is a recommendation to implement, not a service that exists
today. It avoids assuming a host venv can run inside the backend container.
Do not simply set `DOCLING_PYTHON_EXECUTABLE` inside a container to a host `/tmp`
interpreter or bind-mount the host venv into it: interpreter paths, libraries and
Python ABI can differ. The verified environment ran on the Coder host.

The documented Compose stack uses host networking. A loopback URL such as
`http://127.0.0.1:5001` is a candidate, subject to checking port availability and
actual reachability from the evidence worker. Keep the conversion service bound
to loopback; do not expose it as a public workspace endpoint. Use authentication
where appropriate for other local processes, without persisting API keys in `/tmp`.

### Reuse current conversion contracts and preserve behaviour

Relevant company snapshot code:

- `company_code/backend/app/services/evidence/conversion/client.py`.
- `company_code/backend/app/services/evidence/conversion/local_runner.py`.
- `company_code/backend/app/services/evidence/conversion/preparation.py`.
- `company_code/backend/app/services/evidence/conversion/normalizer.py`.
- `company_code/backend/app/services/evidence/conversion/artifacts.py`.
- `company_code/backend/app/evidence_worker.py`.
- `company_code/backend/app/core/config.py`.
- `company_code/compose.yaml` and `company_code/compose.docling.yaml`.

The HTTP client currently posts multipart files to `/v1/convert/file` with
conversion options and optional `X-Api-Key`. It expects a successful response
containing `document.json_content`, `processing_time` and `errors`. Either implement
that compatible bounded contract in the lightweight wrapper, or add a focused
typed adapter. Do not assume an arbitrary custom service matches Docling Serve.

The existing HTTP mode is selected with `DOCLING_BACKEND=http`; the current
snapshot defaults to Python mode and `/opt/docling/bin/python`. The HTTP field
`DOCLING_VERSION` historically refers to Docling Serve 1.36.0. A custom temporary
Python service must record the real Docling version and conversion options in
artifact fingerprints/provenance, rather than masquerading as that Serve version.
These details require code changes and are not solved by setting environment
variables alone.

Keep uploads, normalized artifacts and completed evidence persistent. The local
converter should receive only the file/options it needs, not database credentials,
AI API keys or ownership/lifecycle responsibilities. The backend owns authorization,
scope, saved output and job lifecycle. Source bytes and normalized text must not
appear in ordinary diagnostic logs.

Enforce CPU accelerator settings regardless of Torch build, bounded input size,
supported formats, conversion timeout, one conversion at a time initially, and
failure on incomplete conversion. Keep external VLM services, remote inference,
picture description and unrelated enrichments disabled. Download dependencies
or weights only during explicit provisioning, never during an ingestion request.

Retain existing preview, section selection, confirmation, deduplication, indexing,
citation/provenance and company multi-source memory contracts. Keep Qwen embeddings
and their configured dimensions, provider-neutral model clients and current text
model assignments. No automatic re-ingestion of old documents is requested.

## 6. Required reproducible runtime lifecycle

Implement one persistent launcher in the repository with operations equivalent to:

```bash
# PROPOSED interface for the next implementation; this script does not exist yet.
cd "$HOME/projects/cs-innovation"
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
bash scripts/company/docling-runtime.sh stop
bash scripts/company/docling-runtime.sh rebuild
```

`start` should ensure dependencies and start the service, reusing a valid existing
environment. `rebuild` should explicitly reconstruct the disposable environment
and restart, without touching persistent data. The final handover must name the
actual implemented commands; do not present the proposed ones as working today.

Implementation requirements:

1. Store launcher/service source, dependency specifications and small provenance
   manifests under the persistent repository. Keep private runtime configuration
   in the established persistent configuration location, excluded from Git.
2. Use a user-scoped temporary root, for example `/tmp/cs-innovation-docling-$UID`,
   with appropriate permissions. Validate any selected path before replacing it.
   Keep the venv, bytecode, pip scratch, HF/Torch/EasyOCR/Docling caches and weights
   inside that root. Check actual free space and report quota failures.
3. Capture the successful dependency inventory. Select compatible Python/Linux
   wheels, lock versions and record a dependency fingerprint. Reuse only when
   interpreter/version/fingerprint and import checks match; resume safe interrupted
   installs. Do not trust a partial directory just because it exists.
4. Preserve company Nexus/TLS settings through a process-local setup environment,
   including the known trusted-host workaround. Return distinct, actionable errors
   for missing package, bad certificate, authentication, quota and bad interpreter.
5. Make dependency installation atomic or mark incomplete state explicitly. Prevent
   two launches installing/running concurrently. Never remove another user's files,
   arbitrary `/tmp` trees, running conversion scratch or persistent upload artifacts.
6. Resolve model provisioning separately. An approved internal artifact source or
   authorized reachable source must provide weights after temporary storage loss.
   Record compatible model identities and hashes; validate before signalling PDF
   readiness. If no source exists, basic formats can pass while PDF/OCR remains
   unavailable with a clear message. Do not promise automatic model restoration yet.
7. Load models and check readiness before accepting relevant conversions. Distinguish
   process liveness, basic-format readiness and PDF/OCR model readiness. A process
   returning HTTP 200 is not proof it can convert a scanned PDF.
8. Manage the actual service PID/port, graceful shutdown and startup failure. A live
   existing process should be reused or reported, not duplicated. Do not kill an
   unrelated process occupying the port. Service logs/process markers may be
   temporary; durable ingestion failures and provenance stay in the application.
9. After a workspace replacement, the persistent command should reconstruct only
   the conversion runtime. Persistent databases/uploads must be reused. Backend
   jobs must fail/retry visibly while the service is absent and support bounded
   recovery of interrupted work. Do not mark missing conversions as completed.
10. Automatic workspace startup is optional if no supported Coder startup hook is
    available. Provide a reliable explicit one-command start/rebuild first. Do not
    claim the manual launcher is already an automatic supervisor.

Reproducibility depends on access to the pinned packages and weights as well as
space. Temporary storage does not create those artifacts or make repository
availability guaranteed. If weights cannot be restored, preserve the PDF/OCR
limitation rather than consuming the last persistent free space without agreement.

## 7. Verification and deployment requirements

Before finalising changes in the next chat:

- Verify actual versions and CPU behaviour in the company-compatible environment.
- Repeat the already successful MD/HTML/DOCX checks through the service boundary.
- Add representative PDF/image/table/PPTX checks once their dependencies/weights
  are available; do not infer their success from the basic test.
- Test bad files, missing models, unavailable converter, partial responses,
  hard timeout, interrupted setup, concurrent starts and process/port conflicts.
- Exercise upload -> preparation -> review -> explicit confirm -> indexing -> cited
  retrieval, selected-section exclusion and company multi-source memory drafts.
- Verify saved artifacts are reused without requiring the temporary original
  conversion scratch, and remain accessible after the converter is rebuilt.
- Stop/restart the converter and simulate missing temporary runtime files without
  removing database/upload data; verify reconstruction and job recovery.
- Inspect persistent volume names/mounts before and after. No empty replacement
  databases, lifecycle resets or graph changes are acceptable.
- Confirm no heavy Docling libraries/weights are added to the persistent backend
  image or `/home/coder` caches by the new setup.

Application code changes may still require rebuilding the normal shared backend
image and recreating backend/memory-worker plus any evidence worker. Preserve the
company Podman Compose 1.0.6 rules and documented image contracts. The 433 MB home
headroom may still constrain even ordinary application image builds; report that
separately rather than silently changing graphroot or deleting images/volumes.

For packaging, read the current transfer ledger and existing production Docling
R1/R2 first. At the time of this handover, the next production conversion revision
would be R3 if no later revision has been created; diagnostic smoke R2 is a separate
family. Preserve earlier archives, package only needed production changes, include
file-first copy instructions and leave `.json` transport names as `.txt` where
requested. The user cannot transfer JSON filenames reliably. Include restoration
instructions/checksums where runtime code expects JSON; do not rename unrelated
TXT files. Tests may be supplied separately or included when explicitly requested.

## 8. Next-chat brief

Use the following request with this document:

> Apply company-code-context and implement the plan in
> docs/company-context/docling-temporary-runtime-plan-2026-10-09.md.
> The temporary Torch/Docling 2.92.0 basic trial is confirmed working on my company
> Coder machine. Put only the conversion environment, dependencies, caches and
> restorable models in temporary storage. Keep my app, existing Podman storage,
> all named volumes, uploads, saved artifacts and durable data in the current
> persistent home directory. Provide one command to start/reuse/rebuild the
> runtime, incorporate the process-local Nexus/TLS workaround, preserve current
> RAG/review/memory behaviour and prepare the company transfer. PDF/OCR weights
> are not yet verified. Compare the company snapshot and transfer history before
> editing, and do not move or delete my persistent volumes.

This documentation task did not alter production code, execute remote commands,
download weights, deploy a service or migrate any data.
