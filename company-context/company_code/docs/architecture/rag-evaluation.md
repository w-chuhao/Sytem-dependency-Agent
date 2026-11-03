# RAG Evaluation


RAG quality should be measured before relying on it for incident or dependency
answers. Evaluation should compare retrieval pipelines, chunk sizes, overlap,
embedding providers, and metadata filters using small labeled datasets before
changing defaults.

Minimum useful metrics:

- coverage: what fraction of known answer spans are fully present in at least
  one indexed or retrieved chunk
- precision/noise: how much unrelated text surrounds each answer span in its
  chunk
- retrieval hit rate: whether the expected source appears in the top results
- citation usefulness: whether returned references are specific enough for a
  user to inspect the underlying evidence

Short chunks generally improve precision and citations. Long chunks generally
improve coverage and context. The default should be chosen from measured
project data, not from generic RAG advice.
