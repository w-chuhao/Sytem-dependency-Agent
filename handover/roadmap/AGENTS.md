# Roadmap chapter guidance

- `future-platform.md` owns platform phases, prerequisites, and completion criteria.
- `document-versioning.md` owns the planned whole-document replacement flow,
  automatic processing/search activation, citation safety, and version retention.
- These are future designs. Check current company source and the live checkout
  before implementation; documentation alone does not enable replacement or cleanup.
- Keep existing stored-document refresh/reindex operations distinct from uploading
  new content. Keep Postgres authoritative and OpenSearch rebuildable.
- Preserve one current plus two historical versions as the proposed default, with
  reference-protected exceptions. Do not enable destructive cleanup from this plan
  alone; implement and verify citation/reference guards first.
