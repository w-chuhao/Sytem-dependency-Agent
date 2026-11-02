# November 2: handover transfer and Docling recovery

## Authority and observed state

This records user-supplied company terminal output and local archive inspection.
The live checkout was not accessed or refreshed into `company_code/`. The user
was operating in `~/projects/cs-innovation` on branch `rag-v3`. Presence of that
branch and execution of refresh do not prove every R31 prerequisite was deployed.

The handover R2 bundle includes the current handbook, company operator scripts,
migrations, configuration examples and scoped agent guides (92 deployment paths).
It incorporates handover R1 and the R11 operator layout; its README lists six
old paths for conditional retirement. It does not carry the application's RAG
refresh/backfill implementation. Those require the earlier application transfers.

## Confirmed failure sequence

- RAG refresh with apply selected three sources; every conversion failed with
  `Document conversion service is unavailable or rejected this file.` The final
  result was `{"sources": 3, "failed": 3, "apply": true}`, exit code 1.
  The error alone does not distinguish connectivity, authorization or file rejection.
- Running the host wrapper with explicit Bash produced `set: pipefail` invalid
  option errors. Windows CRLF shell endings explain this even when using Bash.
  After the line-ending repair, execution reached the installer instead.
- Start and smoke then reported `Saved dependency lock uses a different
  Python/architecture/specification. Review records before replacing it.` Status
  reported the converter stopped or its temporary runtime lost.
- Current interpreter: `/home/coder/pyenv/shims/python3`, Python **3.12.11**.
  Saved/current Python, `x86_64` architecture and Linux all matched. Historical
  3.13 baseline notes are not the interpreter observed in this incident.
- Only the requirements bytes differed. Saved SHA256:
  `ffb68a373c29fbd4f7513ab497d39b9750aa2b7bd0a6b35b81e6020be3e79fa7`.
  Current SHA256:
  `c46d5922273fcff5d05dbea1448f0f249abab19e7d7a47e3a018382ae3e9b7d8`.
  Local inspection reproduced these exact hashes from the packaged requirements:
  LF gives the saved hash; CRLF gives the current hash. Dependency declarations
  are identical. This confirms a formatting mismatch, not a Python mismatch.

## Correct repair and retained evidence

Follow [Docling troubleshooting](../../handover/setup-instructions/04-temporary-docling.md#transfer-line-endings-and-saved-dependency-lock).
Normalize the four transferred shell wrappers and Docling requirements to LF.
For this exact requirements mismatch, normalize the file, verify the saved hash,
then run host `start`, `status`, `smoke` and retry one source via the backend CLI.
Do not regenerate the lock, edit its fingerprint, archive dependency records or
rebuild the runtime merely to repair these line endings. Earlier conversational
advice to archive records/rebuild was conditional; the exact diagnosis supersedes it.

The manager owns a temporary virtual environment. No backend-container activation
is needed to launch it; the wrapper uses host `python3`. Backend refresh runs in
the backend container and calls this host conversion service.

No successful post-repair start, smoke test or document refresh was supplied.
Do not report recovery, refreshed documents or R31 acceptance as verified.
The 435.2 GiB free-space message was a filesystem report, not a workspace-quota
measurement. No quota exhaustion was established by these errors.

## R31 manual-copy deployment preference

The user requested extracting R31 somewhere outside the repo, then manually
copying/merging only the nine FILES_TO_COPY.txt production paths into the repo.
Keep helpers and metadata in staging; compare and back up live originals first.
The [operator runbook](../../handover/future-changes.md#r31-manual-file-copy-update)
contains staged preflight, Docling start/status/smoke, backend/frontend rebuild,
individual consumer recreation, health checks and selected-source refresh commands.

R31 adds no scripts. Existing Compose loads the private runtime.env under
scripts/company/docling_runtime/.runtime-records/ for backend and both workers.
Preserve that tooling and configuration; R30 app.rag_refresh remains required.
R31 requires the evidence/AI/Docling baseline listed in its README and retains
R25-R28 evaluation separately. The transfer service/repository preserve the newer
R23 baseline; do not replace them with older company_code counterparts.
Saving an existing source's review needs an explicit source-specific refresh
before indexed chunks change. No successful R31 deployment or acceptance is
established by the requested workflow or the failed refresh attempts above.

## Transfer limitation and prevention

Handover R2 passed byte-for-byte ZIP integrity, but preserved CRLF in Linux
inputs. Integrity checks alone therefore did not establish Linux usability.
The original ZIP and matching folder remain historical, unchanged by this
documentation update. Recipients must apply the documented normalization.
A future replacement needs a new revision, LF normalization for shell wrappers
and fingerprinted requirements, plus checks of actual archive-member bytes.
Git LF rules for those paths can prevent future checkouts from recreating this
problem, but do not repair the existing ZIP. No such rule or replacement package
is claimed to have been installed by this documentation-only update.
