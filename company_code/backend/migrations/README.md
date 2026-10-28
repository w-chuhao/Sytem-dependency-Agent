# Company candidate schema and migration files

This is a reference snapshot, not proof of the live company checkout. Compare
the live source and dated transfer overlays before applying any file.

`company_setup_migrations.py` holds the ordered backend, evidence and Docling
SQL plan used by `scripts/company/fresh-setup.sh`. The SQL filenames remain
stable for that procedure. Frontend has no SQL migration.

The two `company_*_schema_2560.sql` files are fresh-database inputs.
`20261008_docling_preparation.sql` is a conditional existing-database upgrade.
The parent-passage SQL belongs to the later R20/R22 overlay and is absent from
this snapshot. Graph normalization, Qwen3 re-embedding and Postgres clearing
are separate explicit data operations in this folder; none runs automatically
on a routine code rebuild. See the [initial setup](../../../handover/initial-setup.md)
and [future changes](../../../handover/future-changes.md) guides.
