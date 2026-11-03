# November 2: chat continuity, saved-chat visibility and Docling recovery

## Authority and observed state

This records user-supplied company terminal output and local archive inspection.
The live checkout was not accessed or refreshed into `company_code/`. The user
was operating in `~/projects/cs-innovation` on branch `rag-v3`. Presence of that
branch and execution of refresh do not prove every R31 prerequisite was deployed.

Later reports in this chat concern an immediate APS follow-up failure and blank
saved-chat choices. Those establish symptoms, not deployed source/image versions.
The candidate fixes and offline verification below are separate from live
acceptance. Earlier Docling evidence and recovery boundaries remain unchanged.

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

Follow [Docling troubleshooting](../../../handover/setup-instructions/04-temporary-docling.md#transfer-line-endings-and-saved-dependency-lock).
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
The [operator runbook](../../../handover/future-changes.md#r31-manual-file-copy-update)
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

## Chat continuity: symptom, source findings and final decision

The company chatbot answered what would happen if APS were down, then gave a
generic response to a next-step question in the same chat. The initial report
described both short-term and long-term memory as missing; the immediate follow-up
example does not establish deleted long-term-memory rows, failed ingestion or an
empty search projection. No live request trace, session IDs, database inspection
or final fix-deployment confirmation was supplied.

Source inspection found independent context-loss paths: six generated memory
notes could displace every real recent turn under a combined six-entry cap;
general-chat replies bypassed session saving; prompt history missed structured
assistant fields inside `payload.response`; empty new-session history could
replace browser context; and frontend mounting cleared cached session/history.
The existing twelve-hour inactive-session cleanup can also delete transcript
and state. That retention policy was found, not changed.

[Chat-continuity R1](../../transfers/versions.md#company_chat_continuity_r1_2026-11-02)
fixes those implementation paths except retention. Its four-file loose folder
has no R1 ZIP and remains a prerequisite for the latest backend overlay.

Chat-continuity R2 introduced prompt examples and a narrow regex fallback. The
user rejected phrase matching and requested an AI decision followed by a
short-term-memory call. R2 is historical/superseded; do not reintroduce its matcher.

The current candidate is
[chat-continuity R3](../../transfers/versions.md#company_chat_continuity_r3_2026-11-02)
and its [ZIP](../../transfers/versions.md#company_chat_continuity_r3_2026-11-02):

1. `ShortTermContextSelector` in `graph_chat/follow_up.py` asks the existing company
   `AITextClient` whether the message needs prior chat context. It sees no old
   transcript and accepts only a strict `requiresContext` boolean.
2. A request calls backend-owned `GraphChatMemoryCoordinator.prepare`, loading
   bounded current-session transcript/state. Otherwise `open_session` establishes
   ownership/attribution without exposing prior context to routing or answering.
3. Normal AI routing then chooses the route. Retrieval does not force graph_query.
   There is no R2 phrase matcher or APS-specific branch; meaning, arbitrary
   wording/languages, references and topic changes are model decisions.
4. A standalone turn reads existing state only after answering, for persistence
   merging, so saving its reply does not reset earlier working memory.

With no prior context available, selection is skipped. Otherwise it adds one
main-model call with purpose `session context selection` before normal routing.
Invalid output/provider failure conservatively loads bounded context without
forcing a route. `routeDecision.sessionContext` records `required` and `status`
(`model`, `unavailable`, `fallback`). Backend request identity and ownership control
the read; model-supplied session IDs cannot redirect it.

This is a backend-owned session read, not a new long-term recall tool or authority
to run generated queries. Approved long-term recall, validation, queues and review
remain. A proposal/queued job does not prove an active memory was saved. No provider
assignment, schema, search projection or retention policy changes in these patches.

## Saved-chat visibility: screenshot and final replacement

Saved chats were present/selectable but invisible. The
[original screenshot](../raw/2026-11-02-saved-chat-native-popup.png) shows a readable
closed New conversation control, blank-looking expanded native rows and a gray
highlighted row. Selecting a row still opened its correct chat. It does not prove
a browser/OS cause, blank API titles or that the R3 CSS was loaded. The supplied
image is retained byte-for-byte as evidence.

Workspace R3 tried explicit native select/option colors and light color-scheme.
The subsequent report/screenshot showed persistent symptoms. This CSS-only approach
is superseded and must not be described as accepted live recovery.

The current candidate is
[graph-workspace R4](../../transfers/versions.md#company_graph_chat_workspace_r4_2026-11-02)
and its [ZIP](../../transfers/versions.md#company_graph_chat_workspace_r4_2026-11-02).
It replaces the native popup with app-rendered HTML title buttons and scoped
styles. Empty/whitespace titles show Untitled chat. Existing session IDs/callbacks,
current/loading labels and New Chat remain. Keyboard navigation, Escape/focus,
outside closing, disabled states and a bounded scrolling menu are supported.
No additional dependency or backend change is needed.

## Current transfer selection and verification

Revision numbers are per family: chat-continuity R3 is distinct from workspace R3.
Neither current overlay is a complete application or a fresh live snapshot.

| Family | Required earlier state | Current candidate | Superseded/optional |
| --- | --- | --- | --- |
| Chat continuity | R1 plus AI-agent R1–R6 or equivalent | R3: five backend files | R2 is superseded and need not be installed |
| Graph workspace | R1/R2 and their prerequisites | R4: component plus stylesheet | R3 CSS-only fix is superseded and need not be installed |

The company snapshot has selected candidate edits, not a complete merged runtime.
Backend tests used a temporary overlay with AI-agent R5 `intent_routing.py` and
R6 `routing.py`; the unmerged snapshot lacks R5's
`has_read_only_information_request` policy method. Preserve company retries,
provider-neutral clients and R6 source-selection/presentation behavior. Do not
overwrite newer live source with the whole snapshot or the Windows backend.

Final chat-continuity R3 verification: **112 focused backend tests passed**.
Scripted selector/integration tests cover both decisions for the same question,
varied/multilingual text, boolean/failure handling, selection-before-retrieval,
same-session scope, persistence merging and session/curation/serialization behavior.
Existing routing/tool tests isolate selection for their own stage. Earlier R1/R2
counts of 94/118 belong to historical test sets, not live model-quality results.

Final workspace R4 verification: **25 frontend tests and build/typecheck passed**.
Fixture-backed headless Chrome with a dark preference verified visible labels,
mouse/keyboard session IDs, Escape/focus, outside closing, busy states and a 380px
viewport. Desktop/narrow screenshots were inspected. These checks used the real
component/CSS and fixture sessions, not the live company API/browser. Windows and
company frontend replacements match; the R3 selector is company-targeted, not a
claim that both backend trees are identical.

New ZIPs were verified byte-for-byte against their loose folders, with LF production
files and no tests/private data/JSON members. Manifests, hashes and read-only
preflight accompany each transfer. Historical artifacts stay unchanged; this
context-only update creates no new production revision or ZIP.

## Remaining deployment and acceptance work

Extract/stage outside the checkout, compare/back up live source, then copy/merge
only each `FILES_TO_COPY.txt` production path. Skip superseded overlays. Backend
changes need a shared-image rebuild and individual recreation of backend,
memory-worker and evidence-worker. R1 browser restoration and workspace R4 require
frontend rebuild/recreation; R4 alone needs only frontend. Follow package READMEs,
preserving volumes, private settings/certificates and Docling runtime records.
No database clearing or destructive recovery is implied.

Confirm the APS two-turn example with a stable session ID, context-selection
metadata and grounded next-step response. Check any requested memory job/review
result separately. After R4, hard-refresh and verify readable choices and correct
history loading. A remaining native select may indicate old source/assets; verify
the copied component, rebuilt/recreated frontend and cache before changing data.
No final R3/R4 live deployment/acceptance or long-term-memory data recovery has
been established in this chat.
