# 04. Install and restore the host Docling document converter

[Setup index](README.md) | [Back to database setup](03-company-containers-and-databases.md) | [Failure recovery](07-recovery-and-maintenance.md)

## Separate temporary converter software from persistent runtime records

The company converter is a host Python HTTP process bound to `127.0.0.1:5001`. It is not installed in backend and not a company Compose service. The Linux-only manager sets up a private virtual environment and redirects model/cache/scratch writes under:

```text
/tmp/cs-innovation-docling-<numeric-user-id>/
  .venv/                 dependencies
  cache/ home/ tmp/      disposable library caches and scratch
  models/                copied approved model weights, when supplied
  service.log            temporary service output
  service.json           process identity marker
  installed.json         temporary environment verification marker
```

Small persistent records remain in the checkout:

```text
scripts/company/docling_runtime/.runtime-records/
  runtime.env                 generated API key and consumer settings
  environment.json            interpreter/specification/inventory record
  requirements-installed.txt  dependency version lock
  models-manifest.json        hashes, not model weights
  lifecycle.lock              operation lock
```

The dependency manager requires owner-only runtime/records directories (0700) and private configuration (0600), refuses symlinks and checks Linux process start identity before stopping its own process. It does not operate on application volumes. Keep records intact during routine recovery.

## 1. Check Python, company package access, and temporary space

From the company checkout, ensure chapter 01's CA/Nexus shell settings and approved authentication work. Confirm Python/venv, port 5001 and temporary space:

```sh
python3 --version
python3 -m venv --help >/dev/null
df -h /tmp
ss -ltn '( sport = :5001 )'
test -f scripts/company/docling-runtime.sh
test -f backend/app/services/evidence/conversion/local_runner.py
```

The installer needs at least 12 GiB reported temporary free space and compatible binary wheels in Nexus. Its pinned requirements are in `scripts/company/docling_runtime/requirements.txt`, including Docling slim **2.92.0**, Torch **2.13.0** and torchvision **0.28.0** in the dependency lock. Preserve the matched set; do not install an arbitrary latest Docling or public PyTorch wheel to bypass a missing company artifact.

## 2. Start Docling and install missing dependencies

Run these commands on the **Coder host**, outside the backend container. The
wrapper invokes host `python3` and manages Docling's own temporary virtual
environment; manual activation is normally unnecessary. RAG refresh runs inside
the backend container and connects to this host service.

```sh
bash scripts/company/docling-runtime.sh start
```

On first run it creates private records and a random API token, creates the disposable venv, installs the pinned company-Nexus packages, checks dependencies, probes CPU imports and starts the authenticated service. It waits for basic conversion readiness, with a startup deadline up to 30 minutes. Installation can take substantially longer than a normal process restart.

The process is detached after successful startup; no terminal needs to stay open. Repeating `start` reuses a healthy matching process/dependency environment. It does not reinstall everything on every start. The manager keeps model downloads offline during conversion and does not assume a public model download route.

## 3. Verify readiness and basic document conversion

```sh
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
```

`smoke` exercises MD, HTML and DOCX through the same authenticated HTTP boundary, checking expected text and table output for applicable samples. Health reports `live`, `basicReady`, `pdfReady`, instance identity and converter provenance. Require `basicReady=true` for basic-format setup.

`pdfReady=false` means the basic converter is useful but its required PDF/image models are unavailable. It is not a dead service. Basic smoke does not qualify PDF/OCR, PPTX layout, or every real company document.

Do not call the host health endpoint without its API key and interpret 401 as a crash. The manager attaches the token automatically. The service deliberately rejects browser-origin requests; browsers should upload through FastAPI.

## 4. Install approved PDF and OCR model files

Obtain approved Docling layout/TableFormer and EasyOCR weights through the company distribution process. The source directory must be outside the runtime, contain regular files (no symlinks), and include the expected `EasyOcr` directory/model structure. A manifest alone does not contain the weights.

```sh
bash scripts/company/docling-runtime.sh models /path/to/approved/docling-model-directory
bash scripts/company/docling-runtime.sh status
```

The manager stops its service, ensures dependencies, copies weights into temporary staging, probes offline loading, records hashes, and restarts. Space must cover copied models plus at least 1 GiB headroom. Require `pdfReady=true`, then test a representative clean PDF, scan and table document through the application and inspect extracted text/citations. Ready models do not establish extraction quality.

Weights are copied under `/tmp`; restore them with `models APPROVED_PATH` after temporary storage loss. Keep the approved source distribution available outside the runtime. Do not put downloaded weights into Git or the handover folder.

## 5. Verify the evidence worker can reach Docling

Company Compose loads generated `runtime.env` into backend and workers and uses host networking. After containers are started in chapter 06, verify from the actual evidence-worker using settings without printing the API key:

```sh
podman exec evidence-worker python -c 'from app.core.config import get_settings; import httpx; s=get_settings(); r=httpx.get(s.docling_url+"/health",headers={"X-Api-Key":s.docling_api_key},trust_env=False,timeout=10); r.raise_for_status(); assert r.json()["basicReady"]; print("PASS: evidence-worker reaches ready Docling")'
```

If `runtime.env` was regenerated, the new token must reach containers through recreation; restarting only the converter cannot update an old worker environment.

## 6. Recover a stopped or unavailable converter

Use the smallest applicable recovery:

| Situation | Action |
| --- | --- |
| Stopped process; temporary dependencies retained | `start`, then `status` and `smoke` |
| Process exists but fails readiness | Inspect status/log, then `stop` followed by `start` |
| Copied runtime Python/source changed | `stop`, then `start` to load new code |
| Saved dependency specification/inventory changed | Investigate version/lock compatibility; use `rebuild` only for the reviewed matching specification |
| `/tmp` lost | `start` reinstalls using persistent lock; restore models separately |
| Port 5001 occupied | Identify its owner/process; manager will not kill an unrelated process |
| 401 from worker | Check runtime token/env freshness; recreate consumers if settings changed |
| PDF/image `missing_models` | Restore approved weights; no database reset |

Common stop/start sequence:

```sh
bash scripts/company/docling-runtime.sh stop
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh smoke
```

`stop` leaves dependencies, records, original uploads and database stores in place. For logs:

```sh
DOCLING_TEMP_ROOT="/tmp/cs-innovation-docling-$(id -u)"
tail -n 100 "$DOCLING_TEMP_ROOT/service.log"
```

Review logs privately before sharing. Do not use `killall python` or recursively delete `/tmp` to restart this service.

## 7. Rebuild only for reviewed dependency changes

```sh
bash scripts/company/docling-runtime.sh rebuild
```

It stops the owned service and **renames** its verified temporary root to a retained sibling before creating a new runtime. It does not reclaim the old directory's disk space. Allow capacity for both. It also does not bypass an incompatible persistent lock: a Python/architecture/requirements change may require a reviewed replacement of the saved records, while preserving the token/settings and a rollback copy.

Do not delete `.runtime-records` to silence a checksum/version error. Resolve whether the incoming source, interpreter or package inventory changed. For ordinary outages, `start` or `stop`/`start` is sufficient.

## Fix Windows line endings without changing the saved dependency lock

Example: after transferring files from Windows, Bash reports `set: pipefail`
as an invalid option even when invoked explicitly with `bash`. A hidden CR at
the line ending can become part of the option. Normalize the four wrappers:

```sh
sed -i 's/\r$//' scripts/company/compose.sh scripts/company/docling-deploy.sh \
  scripts/company/docling-runtime.sh scripts/company/fresh-setup.sh
```

The separate saved-lock error compares exact requirements bytes, exact Python
version, architecture and OS. Inspect these without modifying the runtime:

```sh
command -v python3
python3 --version
python3 - <<'PY'
import hashlib
import json
import platform
from pathlib import Path

folder = Path('scripts/company/docling_runtime')
saved = json.loads((folder / '.runtime-records/environment.json').read_text())
raw = (folder / 'requirements.txt').read_bytes()
current = dict(requirements=hashlib.sha256(raw).hexdigest(),
               python=platform.python_version(), machine=platform.machine(),
               system=platform.system())
for key, value in current.items():
    old = saved['specification'].get(key)
    print(key, 'MATCH' if old == value else 'DIFFERENT', 'saved:', old, 'current:', value)
print('LF requirements hash:', hashlib.sha256(raw.replace(b'\r\n', b'\n')).hexdigest())
PY
```

When Python, architecture, and LF-normalized dependency contents match the
saved lock, repair formatting and retry:

```sh
sed -i 's/\r$//' scripts/company/docling_runtime/requirements.txt
sha256sum scripts/company/docling_runtime/requirements.txt
bash scripts/company/docling-runtime.sh start
bash scripts/company/docling-runtime.sh status
bash scripts/company/docling-runtime.sh smoke
```

`sed -i` removes end-of-line CR characters in place; package declarations stay
the same. `sha256sum` only reads the file. Keep the saved dependency records:
no fingerprint edit, lock replacement or runtime rebuild is needed for this
formatting-only repair. For a genuine interpreter or dependency change, compare
the intended versions before considering a reviewed lock replacement. Smoke
tests cover basic formats; verify the actual uploaded file separately.

For future transfers, normalize shell scripts and fingerprinted requirements to
LF before packaging and inspect archive bytes. Suggested Git rules are
`*.sh text eol=lf` and
`scripts/company/docling_runtime/requirements.txt text eol=lf`; review and commit
renormalization separately. Rules alone do not change an already-created ZIP.

## Verify conversion and resume document jobs after recovery

Check the actual Coder interpreter, saved dependency lock, LF line endings,
converter status, and a representative smoke conversion after recovery.
Test PDF/OCR models separately when those formats are required.

Restoring Docling is different from refreshing stored document chunks. Original
uploads and `.conversion.json` review artifacts are persistent; losing `/tmp`
does not erase them or the Postgres/OpenSearch records. Stored-document refresh may need the restored
converter for a first stored-source refresh, then can reuse its private raw
conversion cache for later chunk-only changes. Its normal command runs do not
restart containers or reinstall Docling. See [refresh operations](../company/operations.md#understand-stored-document-refresh-and-handle-failures).

Inspect the evidence job's stage/attempt state. The pipeline has bounded retries and abandoned-job recovery; a converter outage can leave work queued or terminally failed. Restore readiness first, then use the application's supported retry/reupload behavior. Identical content can reuse an existing source; verify the returned job/source state rather than assuming every reupload creates a clean document. Do not clear Postgres, remove uploads or rerun database setup to repair the converter.

Source basis: [manager](../../company-context/company_code/scripts/company/docling_runtime/manager.py), [installer](../../company-context/company_code/scripts/company/docling_runtime/install.py), [smoke](../../company-context/company_code/scripts/company/docling_runtime/smoke.py), and [temporary-runtime plan](../../company-context/archive/plans/docling-temporary-runtime-plan-2026-10-09.md).
