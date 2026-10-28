"""Ordered SQL inputs for the retained-store company setup.

Frontend has no SQL migration. Keep these paths stable: transfer overlays and
the existing setup procedure address them by name.
"""

from pathlib import Path


SCHEMA_GROUPS = {
    'backend': ('company_backend_memory_schema_2560.sql',),
    'evidence': ('company_frontend_evidence_schema_2560.sql',),
    'docling': ('20261008_docling_preparation.sql',),
}
SCHEMAS = tuple(name for group in SCHEMA_GROUPS.values() for name in group)


def apply_schemas(repo: Path, run) -> None:
    """Apply setup's reviewed SQL in dependency order to its retained Postgres."""
    for name in SCHEMAS:
        with (repo / 'backend/migrations' / name).open('rb') as stream:
            run(['podman', 'exec', '-i', 'postgres', 'psql', '-p', '5434', '-U', 'postgres', '-d', 'postgres',
                 '-v', 'ON_ERROR_STOP=1'], stdin=stream)
