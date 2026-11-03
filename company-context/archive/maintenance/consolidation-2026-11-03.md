# Company context consolidation — November 3, 2026

candidate | reason | evidence checked | proposed action | risk | verification
--- | --- | --- | --- | --- | ---
Three context roots | scattered navigation | inventory and references | rename-only: move under company-context | link drift | rewrite links and hashes
Six raw text copies | exact duplicate Markdown bytes | SHA256 | safe-remove: retain canonical raw Markdown | low | compare bytes again before unlink
Seven extracted transfer folders | same paths and bytes as ZIP | every member SHA256 | safe-remove: retain immutable ZIP | low | compare again before removal
R11 and R30 loose folders | differ from ZIP | member comparison | keep | loss of distinct edits | preserve bytes
Repeated R32 index section | exact repeated paragraph | full section text | safe-remove: one copy | low | compare text

## Relocations

| Previous root | Current root |
| --- | --- |
| `docs/company-context/` | `company-context/notes/` |
| `output/transfers/` | `company-context/transfers/` |
| `output/other_machine_context_2026-08-21/` | `company-context/legacy/` |

`company_code/` stays separate as the source reference. The company skill now starts at the root hub; revision review, narrow packaging, provider neutrality, deployment handoff and refresh rules remain in effect.

## Removed exact raw duplicates

The retained Markdown files have the same SHA256 as the original text files.

| Removed original | Retained copy |
| --- | --- |
| `output/other_machine_context_2026-08-21/context.txt` | `company-context/notes/raw/context.md` |
| `output/other_machine_context_2026-08-21/other_machine_environment.txt` | `company-context/notes/raw/other_machine_environment.md` |
| `output/other_machine_context_2026-08-21/README.txt` | `company-context/notes/raw/README.md` |
| `output/other_machine_context_2026-08-21/system_dependency_consolidated_context_2026-08-19.txt` | `company-context/notes/raw/system_dependency_consolidated_context_2026-08-19.md` |
| `output/other_machine_context_2026-08-21/system_dependency_next_chat_context_2026-08-18.txt` | `company-context/notes/raw/system_dependency_next_chat_context_2026-08-18.md` |
| `output/other_machine_context_2026-08-21/system_dependency_session_context_2026-08-19.txt` | `company-context/notes/raw/system_dependency_session_context_2026-08-19.md` |

## Removed exact extracted transfer copies

All member paths and bytes matched; ZIPs are unchanged.

| Removed folder | Retained ZIP | Files |
| --- | --- | --- |
| `company_chat_continuity_r2_2026-11-02/` | [`company_chat_continuity_r2_2026-11-02.zip`](../../transfers/company_chat_continuity_r2_2026-11-02.zip) | 10 |
| `company_chat_continuity_r3_2026-11-02/` | [`company_chat_continuity_r3_2026-11-02.zip`](../../transfers/company_chat_continuity_r3_2026-11-02.zip) | 11 |
| `company_evidence_document_review_r31_2026-10-29/` | [`company_evidence_document_review_r31_2026-10-29.zip`](../../transfers/company_evidence_document_review_r31_2026-10-29.zip) | 14 |
| `company_graph_chat_workspace_r3_2026-11-02/` | [`company_graph_chat_workspace_r3_2026-11-02.zip`](../../transfers/company_graph_chat_workspace_r3_2026-11-02.zip) | 6 |
| `company_graph_chat_workspace_r4_2026-11-02/` | [`company_graph_chat_workspace_r4_2026-11-02.zip`](../../transfers/company_graph_chat_workspace_r4_2026-11-02.zip) | 7 |
| `company_graph_reachability_r1_2026-10-28/` | [`company_graph_reachability_r1_2026-10-28.zip`](../../transfers/company_graph_reachability_r1_2026-10-28.zip) | 8 |
| `company_handover_env_examples_r2_2026-11-02/` | [`company_handover_env_examples_r2_2026-11-02.zip`](../../transfers/company_handover_env_examples_r2_2026-11-02.zip) | 95 |

## Preserved distinct material

- `company_docling_operator_migrations_r11_2026-10-28/`: 5 members differ from its ZIP; both versions retained.
- `company_evidence_rag_refresh_r30_2026-10-27/`: 12 members differ from its ZIP; both versions retained.

Other production files, tests and historical packages remain intact. Similar code in different revisions is not treated as disposable duplication. Raw notes and historical package contents retain their original bytes and embedded paths; the hub README supplies the relocation map.

## Navigation and verification

Maintained links and skill paths were updated, including archive-only targets. The transfer index now contains one copy of the repeated R32 entry. Two pre-existing broken Postgres fallback links now point to the existing design overview.

The integrity check covered 1,175 retained files and 157 removed duplicate files. All raw-copy and retained ZIP hashes matched. Maintained navigation passed with no missing relative-link targets; whitespace checks passed. The company skill validator passed using Python UTF-8 mode. No application behavior, deployment or live data changed.

[Machine-readable inventory and member hashes](consolidation-2026-11-03.json) record the evidence for this move.
