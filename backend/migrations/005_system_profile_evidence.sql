-- Cited system-purpose documents.  The content remains in evidence_sources/
-- evidence_chunks; this migration deliberately does not make an AI-generated
-- description authoritative on the Neo4j System node.

INSERT INTO evidence_categories (id, slug, display_name, parent_id) VALUES
    ('00000000-0000-0000-0000-000000000406', 'system_profile', 'System profile', '00000000-0000-0000-0000-000000000401')
ON CONFLICT (slug) DO NOTHING;
