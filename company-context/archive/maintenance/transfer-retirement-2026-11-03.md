# Transfer retirement — November 3, 2026

User authorized replacing accumulated transfer code with a source snapshot and
version metadata. Checked all 152 refreshed paths against the reconciliation
manifest before removing redundant/superseded transport copies. Current
backend/app and frontend/src hashes were unchanged after retirement.

Removed 105 transport entries. Moved 11 exceptional diagnostic/tool/audit
entries out of temporary delivery space, verifying their hashes. No live
deployment, database action or Git commit was performed. Sending/deployment
status was not inferred from artifact retirement.

The single maintained ledger is [versions.md](../../transfers/versions.md).
The former ledger's detailed revision decisions are preserved as a
[frozen historical reference](transfer-history-before-retirement-2026-11-03.md).
Original package READMEs, file lists, hashes and former transfer-index text are
retained in [retirement metadata](transfer-retirement-2026-11-03.json).
No production code is preserved in that metadata; old exact source revisions
cannot be recovered from hashes or the latest snapshot alone.

[Unique diagnostic exceptions](../diagnostics/README.md) were retained, as were
the original cleanup audit files under `earlier-transfer-audits/`. Historical
documents can contain retired paths; maintained links now resolve to ledger
records. This cleanup does not alter earlier runtime evidence or mark issues
resolved. No pending delivery packages remain.
