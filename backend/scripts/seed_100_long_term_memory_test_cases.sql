-- Seed 100 active long-term memory test cases for retrieval testing.
-- The script is rerunnable: each generated row uses a deterministic UUID and
-- ON CONFLICT refreshes the seeded content.
--
-- Run from the repository root, adjusting the container/user/db names if your
-- Postgres service uses different values:
--   docker cp backend/scripts/seed_100_long_term_memory_test_cases.sql <postgres-container>:/tmp/seed_100_long_term_memory_test_cases.sql
--   docker exec -it <postgres-container> psql -U <postgres-user> -d <postgres-db> -f /tmp/seed_100_long_term_memory_test_cases.sql

WITH base_cases AS (
    SELECT *
    FROM (
        VALUES
            (1, 'reporting app', 'billing db', 'report generation slowdown', 'billing db read latency spikes', 'check billing db latency before scaling reporting app workers'),
            (2, 'search app', 'catalog app', 'empty search results', 'catalog app refresh lag after catalog db updates', 'compare catalog app refresh lag against search app query errors'),
            (3, 'notification app', 'notification db', 'delayed outbound notifications', 'notification db replication recovery', 'restart notification app workers after confirming notification db replication'),
            (4, 'fraud app', 'payment gateway', 'false declines', 'payment gateway latency above two seconds', 'check payment gateway latency before tuning fraud app rules'),
            (5, 'shipping app', 'shipping db', 'label generation failures', 'shipping db connection pool saturation', 'check shipping db pool exhaustion before restarting shipping app'),
            (6, 'pricing web', 'pricing app', 'stale pricing pages', 'pricing app cache staleness', 'restart pricing app and verify healthy reads from pricing db'),
            (7, 'customer app', 'auth db', 'session validation failures', 'auth db replication lag', 'verify auth db lag before debugging customer app tokens'),
            (8, 'inventory app', 'notification app', 'stock update delays', 'notification app retry backlog', 'check notification app backlog before blaming inventory db'),
            (9, 'catalog app', 'catalog db', 'product detail errors', 'catalog db failover and catalog app cache warmup', 'wait for catalog db failover and catalog app warmup before retesting'),
            (10, 'payment app', 'payment gateway', 'transaction retries', 'payment gateway timeout increases', 'inspect payment gateway timeouts before retry tuning payment app'),
            (11, 'billing app', 'payment app', 'invoice status lag', 'payment app delayed status propagation', 'check payment app status updates before changing billing app polling'),
            (12, 'order web', 'inventory app', 'checkout stock mismatch', 'inventory app stock reservation delay', 'verify inventory app reservation health before changing order web behavior'),
            (13, 'auth web', 'auth app', 'login redirect loops', 'auth app token refresh errors', 'check auth app token refresh before editing auth web routing'),
            (14, 'billing web', 'billing app', 'slow invoice dashboard', 'billing app worker backlog', 'check billing app queue depth before scaling billing web'),
            (15, 'payment web', 'payment app', 'payment confirmation delays', 'payment app retry queue buildup', 'inspect payment app retry queue before debugging payment web'),
            (16, 'fraud web', 'fraud app', 'manual review page stale data', 'fraud app rule refresh lag', 'refresh fraud app rules before troubleshooting fraud web'),
            (17, 'inventory web', 'inventory db', 'stock page stale counts', 'inventory db replica lag', 'verify inventory db replica lag before debugging inventory web'),
            (18, 'customer web', 'customer app', 'profile updates not visible', 'customer app cache invalidation lag', 'clear customer app cache before retesting customer web'),
            (19, 'search web', 'search app', 'search page timeout bursts', 'search app query worker saturation', 'check search app worker saturation before changing search web'),
            (20, 'reporting web', 'reporting app', 'dashboard export delay', 'reporting app export worker backlog', 'inspect reporting app export backlog before scaling reporting web'),
            (21, 'shipping app', 'payment gateway', 'shipment release delays', 'payment gateway settlement confirmation lag', 'check payment gateway settlement status before rerunning shipping app jobs'),
            (22, 'pricing app', 'catalog db', 'price recomputation failures', 'catalog db read replica lag', 'check catalog db replica lag before restarting pricing app'),
            (23, 'customer app', 'billing db', 'account balance mismatch', 'billing db read lag', 'verify billing db reads before changing customer app balance logic'),
            (24, 'notification app', 'customer db', 'customer notification targeting errors', 'customer db lookup latency', 'check customer db lookup latency before changing notification app targeting'),
            (25, 'reporting app', 'payment db', 'delayed payment status reporting', 'payment db status replication lag', 'verify payment db replication before changing reporting app jobs')
    ) AS cases(case_no, primary_system, dependency_system, symptom, cause, next_step)
),
expanded AS (
    SELECT
        generated.case_number,
        base_cases.case_no,
        base_cases.primary_system,
        base_cases.dependency_system,
        base_cases.symptom,
        base_cases.cause,
        base_cases.next_step,
        CASE (generated.case_number - 1) % 4
            WHEN 0 THEN 'failure_pattern'
            WHEN 1 THEN 'investigation_summary'
            WHEN 2 THEN 'resolution_note'
            ELSE 'failure_pattern'
        END AS memory_type
    FROM generate_series(1, 100) AS generated(case_number)
    JOIN base_cases
        ON base_cases.case_no = ((generated.case_number - 1) % 25) + 1
),
prepared AS (
    SELECT
        (
            substring(md5('long-term-memory-test-case-' || case_number::text), 1, 8) || '-' ||
            substring(md5('long-term-memory-test-case-' || case_number::text), 9, 4) || '-' ||
            substring(md5('long-term-memory-test-case-' || case_number::text), 13, 4) || '-' ||
            substring(md5('long-term-memory-test-case-' || case_number::text), 17, 4) || '-' ||
            substring(md5('long-term-memory-test-case-' || case_number::text), 21, 12)
        )::uuid AS id,
        'retrieval-test-seed' AS user_id,
        'default-team' AS scope_id,
        memory_type,
        CASE memory_type
            WHEN 'investigation_summary' THEN primary_system || ' investigation: ' || symptom
            WHEN 'resolution_note' THEN primary_system || ' resolution: ' || symptom
            ELSE primary_system || ' failure pattern: ' || symptom
        END AS title,
        CASE memory_type
            WHEN 'investigation_summary' THEN
                primary_system || ' ' || symptom || ' incidents were traced to ' ||
                cause || '. Future checks should ' || next_step || '.'
            WHEN 'resolution_note' THEN
                primary_system || ' ' || symptom || ' cleared after addressing ' ||
                cause || '. This restored the dependent workflow; next time ' || next_step || '.'
            ELSE
                primary_system || ' ' || symptom || ' increases when ' ||
                cause || '. Next time ' || next_step || '.'
        END AS summary,
        jsonb_build_object(
            'seedBatch', '2026-07-10-retrieval-test',
            'seedCaseNumber', case_number,
            'primarySystem', primary_system,
            'dependencySystem', dependency_system,
            'symptom', symptom,
            'likelyCause', cause,
            'recommendedNextStep', next_step,
            'source', 'backend/scripts/seed_100_long_term_memory_test_cases.sql'
        ) AS details,
        ARRAY[primary_system, dependency_system]::text[] AS system_ids,
        jsonb_build_array(
            jsonb_build_object(
                'type', 'seed_script',
                'source', 'backend/scripts/seed_100_long_term_memory_test_cases.sql',
                'caseNumber', case_number,
                'baseCaseNumber', case_no,
                'systems', ARRAY[primary_system, dependency_system]
            )
        ) AS evidence_references,
        0.86::numeric(3,2) AS confidence,
        'active' AS status,
        (
            'type: ' || memory_type || E'\n' ||
            'title: ' ||
            CASE memory_type
                WHEN 'investigation_summary' THEN primary_system || ' investigation: ' || symptom
                WHEN 'resolution_note' THEN primary_system || ' resolution: ' || symptom
                ELSE primary_system || ' failure pattern: ' || symptom
            END || E'\n' ||
            'summary: ' ||
            CASE memory_type
                WHEN 'investigation_summary' THEN
                    primary_system || ' ' || symptom || ' incidents were traced to ' ||
                    cause || '. Future checks should ' || next_step || '.'
                WHEN 'resolution_note' THEN
                    primary_system || ' ' || symptom || ' cleared after addressing ' ||
                    cause || '. This restored the dependent workflow; next time ' || next_step || '.'
                ELSE
                    primary_system || ' ' || symptom || ' increases when ' ||
                    cause || '. Next time ' || next_step || '.'
            END || E'\n' ||
            'systems: ' || primary_system || ', ' || dependency_system || E'\n' ||
            'likelyCause: ' || cause || E'\n' ||
            'nextStep: ' || next_step
        ) AS embedding_text,
        now() - ((100 - case_number) * interval '1 minute') AS created_at
    FROM expanded
)
INSERT INTO long_term_memories (
    id,
    user_id,
    scope_id,
    memory_type,
    title,
    summary,
    details,
    system_ids,
    evidence_references,
    confidence,
    status,
    embedding_text,
    embedding_provider,
    embedding_model,
    embedding,
    embedding_updated_at,
    created_at,
    updated_at,
    expires_at
)
SELECT
    id,
    user_id,
    scope_id,
    memory_type,
    title,
    summary,
    details,
    system_ids,
    evidence_references,
    confidence,
    status,
    embedding_text,
    'gemini',
    'text-embedding-004',
    NULL::vector,
    NULL,
    created_at,
    created_at,
    NULL
FROM prepared
ON CONFLICT (id) DO UPDATE
SET
    user_id = EXCLUDED.user_id,
    scope_id = EXCLUDED.scope_id,
    memory_type = EXCLUDED.memory_type,
    title = EXCLUDED.title,
    summary = EXCLUDED.summary,
    details = EXCLUDED.details,
    system_ids = EXCLUDED.system_ids,
    evidence_references = EXCLUDED.evidence_references,
    confidence = EXCLUDED.confidence,
    status = EXCLUDED.status,
    embedding_text = EXCLUDED.embedding_text,
    embedding_provider = EXCLUDED.embedding_provider,
    embedding_model = EXCLUDED.embedding_model,
    updated_at = now(),
    expires_at = NULL;

SELECT
    count(*) AS seeded_retrieval_test_memories
FROM long_term_memories
WHERE user_id = 'retrieval-test-seed'
  AND scope_id = 'default-team'
  AND details ->> 'seedBatch' = '2026-07-10-retrieval-test';
