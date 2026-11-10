# November 6, 2026 - handbook R3, V5-only R35 and port audit

The user requested a full handover ZIP, synchronization of the local company
snapshot, and an audit of changes not ported to the company machine. Exclusions:
all interview material and RAG V6. During the task the user explicitly selected
inclusion of V5 application code too. No live company checkout was accessible.

Compared Git working-tree changes, current local source, the company snapshot,
retained R33/R34 packages, the full handover R1/R2 history and transfer ledger.
Found substantial handbook drift plus six missing current app guides. Synced
110 documentation/sample paths (13 newly present, 60 changed after LF
normalization); adapted snapshot-only links to the real company source paths,
removed interview navigation and V6 upgrade sections from company delivery.
Local original documentation retains its full current implementation content.
The sample uses System A-E and six columns, with no source ID column.

Runtime differences reviewed: company provider clients/TLS, bounded graph
reachability, Docling runtime/preparation, multi-source evidence promotion,
retrieval-only evaluator isolation and semantic session-context routing were
preserved. The company evidence fresh schema is older than local; dated
preparation/parent migrations provide those upgrades. Do not copy local
provider/configuration/schema files wholesale. No additional independent runtime
gap was established by this comparison. Remote absence cannot be proven from
candidate differences or uncertain delivery records.

V5/R33 had no confirmed sending. R35 carries its seven production paths plus
the later historical-incident/outage-advice prompt amendment. All seven original
R33 files match Git HEAD cbaa2f49a99590ce7be1269c1a7cb76bb319514d after LF
normalization. Six R35 files use that exact retained R33 source; constants.py
uses the amended current company snapshot. The main snapshot retains its V6
candidate. This deliberate pre-V6 baseline selection is explicit in the ledger
and transport README; never claim all R35 files equal the current V6 tree.
R35 requires R32 and its earlier evidence/agent/Docling/chat prerequisites,
incorporates R33 and does not require R34. It is not a full application backup.

A local V6-only workflow-edge change differs from the company snapshot and is
absent from the recorded R34 production inventory. It was not added here;
a separate V6 audit is required before that feature rollout. All V6 code,
configuration, frontend, feedback SQL and investigation evaluator are excluded.

Verification: 118 focused tests passed in an isolated pre-V6 company checkout
with all seven R35 files (retrieval, pipeline, graph chat and CSV suites).
The actual current company CSV importer also passed an offline in-memory sample
check: four rows, five nodes, three edges. All destination Markdown path links
resolve; seven Python files parse; active company provider scan and staged V6
import scan are clean. All 110 shipped docs/sample bytes match snapshot source.
ZIP CRC, inventory, member equality and filename exclusions passed. No live
model, database, SQL, container, configuration or data changes were made.

Prepared [ZIP](../../transfers/company_handover_r3_v5_r35_2026-11-06.zip),
[loose files](../../transfers/company_handover_r3_v5_r35_2026-11-06/) and
[copy/build instructions](../../transfers/company_handover_r3_v5_r35_2026-11-06/README.md).
Exact paths and hash live in the single
[revision ledger](../../transfers/versions.md#company_handover_r3_v5_r35_2026-11-06).
118 members: 110 docs/sample files, seven backend files and local README.
Sending and deployment are unconfirmed. Extract locally outside checkouts, then
compare/merge and copy individual files into Coder. Docs need no build; backend
V5 needs shared image rebuild and API/both-worker recreation. No frontend build,
migration, source refresh, re-embedding or index rebuild. Prior packages retained.
Next evidence revision R36; next handover revision R4.

## Later user correction: V5 already moved, Markdown only

The user confirmed V5 was already moved over and corrected the request to .md
files only. Cancelled the combined R3/V5-R35 handoff for this request, retaining
its historical artifacts and verification. Prepared Markdown-only handover R4:
complete handbook Markdown, supporting docs and structure.md; excludes Python,
CSV, templates/settings, SQL, interview and RAG V6. Source equality, exact member
inventory, Markdown-only scope and ZIP CRC passed. Snapshot runtime code was not
changed. Documentation synchronization remains intact. No rebuild is required.
V5 transfer is reported; exact sent artifact/date, later prompt amendment and live
deployment unverified. R4 sending/installation are unconfirmed. See the single
[ledger](../../transfers/versions.md#company_handover_md_r4_2026-11-06) and
[replacement ZIP](../../transfers/company_handover_md_r4_2026-11-06.zip).

## Later request: minimal environment examples across the repository

The user supplied their current backend environment field names and nonsecret
model/budget choices, then explicitly requested proper minimal examples for all
environment-example files. No real keys, endpoints, passwords or private env
files were inspected. This is a new template request after the earlier
Markdown-only scope correction, not permission to deploy the cancelled code.

Audited source ownership before editing: Settings, company/local Compose, frontend
URL derivation, SQL environment overrides and the Docling manager's generated
runtime file. Simplified 17 maintained examples, including handbook copies.
Retained the root standalone SQL example after proving it has an alternate
Compose consumer. Historical output/transfer/archive copies remain immutable.
Updated both handbook READMEs/configuration chapters and company context guides.

Company backend now has 16 required inputs/intentional overrides. Preserved
user-reported model routes, 16384-token limits, timeout120, memory-source120000,
candidate40 and OpenSearch. Removed duplicated default tuning, Compose connections,
Docling values and optional adapters. SQL needs only password; frontend one API
base; generated Docling sample remains reference-only. Local Windows example
keeps its Google-client and local connection boundary, with an explicit supported
embedding-model placeholder matching existing vector dimensions.

Validation passed: all 17 dotenv examples parse without duplicates/blank values;
matching company/handbook copies agree; both Settings classes accept the keys;
non-default budgets and omitted defaults verified; Compose injection, SQL
user/database, frontend derivation and generated Docling seven-field contract
checked against source. No runtime code/default changes, remote model calls or
application rebuild needed. Source/config parser checks replace unnecessary
runtime regression suites for this example/prose-only change.

Prepared [handover examples R5 ZIP](../../transfers/company_handover_env_examples_r5_2026-11-06.zip)
and [individual files](../../transfers/company_handover_env_examples_r5_2026-11-06/).
13 destination files plus local README; 13736 bytes;
SHA-256 `9a68c85d1ecccb665ac3ac5eb4175f6d575603cbb291de9907f9124f2e8ca3e9`. CRC/inventory and snapshot/staging/member bytes match.
Package excludes the local Windows example, private env files, certificates,
tests, application code and helpers. R5 replaces only the template subset from
R1/R2/R3 and explanation; R4 other Markdown remains valid. Existing live Compose
and manager infrastructure are prerequisites. Next handbook R6; evidence R36
unchanged. Prepared, sending/installation unconfirmed. Examples require no
restart, build, migration, refresh, backfill or re-embedding. Existing working
private env files should be retained, including harmless explicit default lines.

## Later decision: withdraw V6 implementation and restore V5

The user explicitly requested reverting all V6 changes, synchronizing local and
company source/docs, and documenting V6 only as a suggestion. This supersedes
the November 5 V6 implementation decision. No model/paraphrase quality benefit
was demonstrated; answer verification is separate from retrieval improvement.

R34 inventory/source comparison proved no later runtime edits on its changed
company files. Restored 37 tracked V5 files across both trees and removed 42
identified V6-only source/test files. Kept the later V5 incident/recovery prompt
amendment, provider-neutral/JSON/session-context adaptations, search/Docling,
V4/v22 behavior, minimal templates and unrelated handbook/CSV/interview work.
Seven V5 company files independently match the prepared pre-V6 R35 source.
Removed V6-only legacy-mode fixtures; retained independent offline unit isolation.

Current docs now label V6 as suggestion-only, with acceptance ideas for correct
paraphrases and false rejection/error separation instead of implementation claims.
Removed active V6 evaluator/migration instructions, replaced them with V5 rollback
steps, and clarified unrelated older Docling version labels. Historical original
preparation records remain as dated evidence; current routers/READMEs/provenance
state V5 restored and R34 withdrawn. No private env, data or live runtime changed.

Validation: local backend 545 passed, 2 skipped; company backend 639 passed,
9 skipped; both frontends 25 tests, TypeScript and production build passed.
The existing large-bundle warning remains. Removed feature imports, feedback SQL,
config fields and labels are absent from active source. The original verifier
and citations remain. No remote database/model/gateway/browser acceptance run.

Prepared [R36 ZIP](../../transfers/company_evidence_v5_restore_r36_2026-11-06.zip) and
[individual files](../../transfers/company_evidence_v5_restore_r36_2026-11-06/).
33 members: 18 production/schema replacements, 14 docs and local README;
86874 bytes; SHA-256 `d5c5e92c6c40534f55210e137714130bb71c3eebc499030b4d1ab31de9efa342`.
Inventory/CRC/source equality passed. README lists 15 required V6 production
removals plus six V6 test paths if present in a full checkout. Tests are excluded
from the package. Existing source edits must be compared/merged in Coder.

R34 was explicitly cancelled by this decision and its matching ZIP/loose folder
retired after R36 verification. Original SHA-256
`4963e38b9c015b12e05736dac663089c6e04c87fd1d69865abba5df5418d750f`
and exact scope are retained in the single ledger. No other pending/sent archive
was deleted or silently replaced. Sending/live rollback unverified. Next evidence
R37; next handbook R6. The cancelled R3/R35 code handoff remains cancelled.

Remote source rollback requires shared backend and frontend rebuild/recreation.
No SQL rollback or feedback-data deletion: if the table exists it can remain
unused. No document refresh, embedding migration or index backfill. The obsolete
RAG_GROUNDING_MODE entry may be removed privately; other model/runtime settings
stay unchanged. Existing session JSON does not need to be rewritten.

## Later follow-up: refresh the Markdown-only handoff with rollback docs

The user asked whether the Markdown transfer also included the latest document
changes. Inspection confirmed R36 contained 14 current Markdown updates but R4
had 12 stale files and omitted the new V6 suggestion page. R4 was not modified
in place. Prepared handbook Markdown-only R6 using the same 104-file scope at
current company-source bytes plus the three related R36 Markdown additions.
All R36 Markdown and the R5 minimal-configuration explanations are included.

[ZIP](../../transfers/company_handover_md_r6_2026-11-06.zip) and
[individual files](../../transfers/company_handover_md_r6_2026-11-06/): 107 destination
Markdown files plus local transport README, 233879 bytes,
SHA-256 `633cb378eb0ba4d43882f65bbd1adbdf3ee64074627e9d022a3566a51c5e73f5`. CRC, inventory, Markdown-only scope,
source/staging/member equality and every R36 Markdown entry checked. No code,
SQL, CSV, .example files, private env, tests, interview or generated material.
No runtime/defaults or candidate documentation changed during packaging; current
snapshot/status/router/ledger reflect the new Markdown delivery. Application
checks were not rerun for packaging-only work. R4/R5/R36 artifacts retained.

R6 is cumulative for the Markdown handoff (R1/R2/R3 Markdown through R4, plus
current R5/R36 document updates), not for application code or environment files.
Copy individual Markdown into Coder after local extraction/comparison. No rebuild,
restart, data operation or backfill. It does not itself perform the V6 runtime
rollback; use evidence R36 for that if required. Sending/installation unconfirmed.
Next handbook R7; evidence remains next R37. No application revision created.

## Later request: align targeted answer layout and package R37

User rejected a universal answer-shape check and explicitly requested no tests.
Aligned agent/writer/verifier prompt instructions only, in both source trees.
Outage-impact: impact, supported cited historical context, final recovery/check
paragraph. Next-step/recovery: lead answer with requested actions; no routing of
those actions exclusively into aiExplanation. Ordinary lookup brevity preserved.
Missing historical evidence is disclosed, never invented. V6 remains withdrawn.

Two production files plus README in [R37 ZIP](../../transfers/company_evidence_answer_layout_r37_2026-11-06.zip)
and [loose files](../../transfers/company_evidence_answer_layout_r37_2026-11-06/),
14817 bytes, SHA-256 `399e4a3f7e0a0592de5d703e93a57c53a4cba4c2e4f7cdf68c4c192fb1b7e9ab`.
No tests added or run; AST, provider and ZIP/source equality checks passed.
No model/config/client/schema/tool-loop changes. V5 docs and candidate/context
synchronized. Sending and live quality/deployment unverified. Rebuild shared
backend and recreate consumers after individual-file copy/merge; no frontend,
migration, backfill or embedding action. Next evidence R38; handbook R7.

## Later request: AI explanation except simple lookups

Updated both writer/verifier prompts to request nonempty evidence-based rationale,
implications/context/limitations for non-simple investigation answers, while
keeping simple lookups empty and requested actions in answer. Changed the UI
heading to AI explanation. Generic chat is not redesigned; no V6/schema/validator
or new model call. Company-specific prompt adaptations are preserved, so full
local/company prompt files are intentionally not identical. UI components match.
No tests added/run per user instruction. Python AST/provider, local TypeScript
and ZIP CRC/inventory/source equality passed. Live compliance unverified.

[R38 ZIP](../../transfers/company_evidence_ai_explanation_r38_2026-11-06.zip) and
[individual files](../../transfers/company_evidence_ai_explanation_r38_2026-11-06/), 15325 bytes,
SHA-256 `de44ce8a24e27c947723d888bed60a1f41a0eb691e4c878c27f8cd4ca671303d`. Three production files + README.
R37 prompts incorporated; restore V5 via R36 first if V6 is still installed.
Rebuild backend and frontend after individual-file copy/merge; no env/data action.
Sources/docs/context synchronized. Prepared; sending/live installation unconfirmed.
Next evidence R39; handbook R7. Earlier packages retained unchanged.
