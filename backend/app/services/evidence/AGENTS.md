# Evidence service map

`service.py` coordinates uploaded evidence; `document_processor.py` handles
processing; `conversion/` groups converter paths; `retrieval.py` and
`opensearch_trial.py` search; `opensearch_backfill.py` rebuilds the search
projection. Start at `../../api/evidence_routes.py` for user requests or
`../../evidence_worker.py` for asynchronous processing.

Postgres owns source/chunk state and OpenSearch indexes a searchable copy.
Read `../../../../docs/app/opensearch-trial.md` for search flow and
`../../../../docs/app/docling-trial.md` for conversion behavior.
