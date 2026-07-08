-- SQL script for 006 long term memory evaluation statuses.
ALTER TABLE long_term_memories
    DROP CONSTRAINT IF EXISTS long_term_memories_status_check;

ALTER TABLE long_term_memories
    ADD CONSTRAINT long_term_memories_status_check
    CHECK (
        status IN (
            'active',
            'pending_evaluation',
            'pending_review',
            'rejected',
            'inactive',
            'deleted',
            'expired',
            'superseded'
        )
    );
