# Company context

Start here for the separate company/Linux Coder environment. Choose a folder
by purpose; dated notes and packages do not establish what is deployed live.

| Folder | What belongs here | Start with |
| --- | --- | --- |
| `environment/` | Company host, containers, TLS, storage, providers and model configuration | [Environment guide](environment/README.md) |
| `references/` | Snapshot provenance, retrieval/evaluation guidance and transfer dependencies | [Reference guide](references/README.md) |
| `transfers/` | Version ledger and temporary delivery packages | [Transfer index](transfers/README.md) |
| `company_code/` | Company source candidate reconciled through the available November 3 transfers | [Snapshot status](company_code/README.md) |
| `archive/` | Dated sessions, original evidence, earlier plans, legacy artifacts and cleanup records | [Archive guide](archive/README.md) |

For setup and recovery commands, use the [handover handbook](../handover/README.md)
and its [setup instructions](../handover/setup-instructions/README.md).
The source snapshot remains in [company_code/](company_code/README.md).
For a code update, compare that snapshot with the full relevant revision family
in the [ledger](transfers/versions.md), then check the live checkout.

Agents follow [AGENTS.md](AGENTS.md) and the
[company-code-context skill](../.codex/skills/company-code-context/SKILL.md).
Start with the relevant environment/reference guide; open history when it helps
explain an incident, decision, prerequisite or unverified rollout.

For the portable OpenCode workflow, see the
[export guide](../.codex/skills/company-code-context/references/workflow-export.md).
The current ZIP contains only `.opencode/skills/company-code-context/` and local
installation notes. Extract locally, then copy/paste the skill files into the
remote NGINe Coder project; ZIP upload into Coder is unavailable. Context and
source snapshots are not bundled. Installing the workflow deploys no app code.

## Finding older paths

| Former location | Current location |
| --- | --- |
| `docs/company-context/`, later `notes/` | Environment guides in `environment/`; snapshot/RAG in `references/`; ledger in `transfers/versions.md`; dated sessions in `archive/sessions/` |
| `notes/raw/` | `archive/raw/` |
| The two dated Docling/OpenSearch plan notes under `notes/` | `archive/plans/` |
| `output/transfers/` | `transfers/` |
| `output/other_machine_context_2026-08-21/`, later `legacy/` | `archive/legacy/`; duplicate original text notes are preserved under `archive/raw/` |
| `maintenance/` | `archive/maintenance/` |

Raw evidence and audit inventories retain historical paths. Old transfer code
copies were retired after source reconciliation; links now lead to version
records rather than downloadable archives. The [version ledger](transfers/versions.md)
and [retirement audit](archive/maintenance/transfer-retirement-2026-11-03.md)
explain the policy and retained diagnostic exceptions. New ZIPs are temporary
delivery artifacts, and sending is separate from confirmed deployment.
