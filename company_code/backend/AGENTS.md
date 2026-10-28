# Company backend reference map

`app/api/` contains routes, `app/services/` domain behavior,
`app/repositories/` persistence, `app/core/` settings and connections, and
`app/evaluation_test/` evaluator tooling. `migrations/README.md` routes SQL
and explicit data operations; `tests/` verifies the reference code.

This folder is a selected company source snapshot, not a complete live
checkout. Read `../README.md` and `../AGENTS.md`, then compare the matching
live file and relevant transfer revision before changing or deploying code.
Company provider-neutral clients and private configuration must be preserved.
