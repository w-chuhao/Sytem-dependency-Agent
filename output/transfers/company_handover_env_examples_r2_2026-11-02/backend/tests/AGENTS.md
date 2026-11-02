# Backend test map

Tests are named for the route, service, repository or workflow they exercise.
Start with the changed module's name: graph changes use `test_graph_*` and
`test_neo4j_graph_repository.py`; evidence/Docling changes use
`test_evidence_*` and `test_docling_conversion.py`; AI/chat changes use
`test_graph_chat_*`, `test_ai_agent_pipeline.py` and tool tests; memory changes
use `test_memory_*`, `test_long_term_memory.py` and ingestion tests.

Run the smallest relevant test file first, then broader backend tests when the
change crosses domains. Keep external model/database calls stubbed in unit
tests unless the test explicitly checks an integration.
