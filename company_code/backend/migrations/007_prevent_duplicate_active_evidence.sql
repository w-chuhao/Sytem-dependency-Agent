-- A source may be retried after failure, but only one active source per scope
-- may represent the same file content.

CREATE UNIQUE INDEX IF NOT EXISTS uq_evidence_sources_active_checksum
    ON evidence_sources (scope_id, checksum)
    WHERE status = 'active';
