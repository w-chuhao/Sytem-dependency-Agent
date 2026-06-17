# Workflow Skill Guide

This document describes the repository-local Codex workflow skill. It is a
human-readable guide, not the runnable skill entrypoint.

The actual Codex skill lives here:

```text
.codex/skills/workflow
```

Invoke it explicitly with `$workflow`. The parent `SKILL.md` chooses the
smallest matching workflow and reads only the relevant reference file.

## Current Workflow Pool

```text
$workflow
├── explore-codebase-lite
├── debug-code-lite
├── code-review-lite
├── test-engineer-lite
└── code-simplifier-lite
```

## Workflow Routing

- Use `explore-codebase-lite` for unfamiliar code changes, implementation
  planning, refactors, or finding relevant files and patterns.
- Use `debug-code-lite` for errors, failing tests, broken behavior, runtime
  issues, API bugs, database bugs, frontend bugs, or agent/tool bugs.
- Use `code-review-lite` for solo pre-commit review, changed-file review,
  checking whether a change is safe to commit, or reviewing a finished
  implementation.
- Use `test-engineer-lite` for test planning, regression tests, coverage checks,
  validation strategy, or deciding what tests to add before submission.
- Use `code-simplifier-lite` for simplifying, cleaning up, removing duplication,
  improving naming, or lightly refactoring working code without behavior
  changes.

When `$workflow` is used for a code change, the runnable skill also reads
`code-simplifier-lite.md` before editing. Treat that file as a cleanup and
clarity constraint; it does not replace the primary debug, review, test, or
exploration workflow.

If multiple primary workflows apply, start with the closest user intent:

```text
debug failures first
-> test planning for validation-focused requests
-> review for review requests
-> simplification for cleanup-only requests
-> review finished changes before commit
-> explore only for missing context
```

Only when the user explicitly asks for a complete workflow should the skill run
the broader sequence: explore, debug, test plan, simplify, then review.

## Integration With Current Tool Pool

The workflow skill is intentionally repo-local and explicit:

```text
.codex/skills/workflow/SKILL.md
```

The reference files under `.codex/skills/workflow/references` are supporting
instructions, not standalone auto-triggering skills. They are loaded only when
the parent `$workflow` skill routes to them.

This keeps the active tool pool small:

- Use `AGENTS.md` for always-on repository rules, coding style, architecture
  boundaries, and verification expectations.
- Use `$workflow` for task-specific process guidance.
- Use normal shell, search, test, and edit tools for implementation.
- Use GitHub plugin skills only when working with GitHub PRs, issues, comments,
  CI, commits, pushes, or pull requests.
- Use document/spreadsheet/presentation/plugin skills only for those artifact
  types.

## Durable Repo Rules

Always-on engineering rules live in `AGENTS.md`, not in this file. Keep this
file as the workflow registry and integration guide so the same guidance is not
duplicated in multiple places.

Key durable rules include:

- Keep FastAPI routes thin and delegate behavior to services.
- Keep backend orchestration in service classes.
- Keep Neo4j access in repositories and query modules.
- Keep frontend API calls in `frontend/src/api`.
- Keep graph transformation and action logic in `frontend/src/graph`.
- Preserve CSV import as preview first, then explicit apply.
- Preserve stable graph IDs for selection, inspection, fit, and highlighting.
- Keep graph chat read-only unless a task explicitly adds a controlled write
  path with validation, authorization, tests, and frontend confirmation.
- Prefer simple, readable code and intuitive names.

## Validation

After editing the workflow skill, validate it with:

```powershell
python D:\Codex\.codex\skills\.system\skill-creator\scripts\quick_validate.py .codex\skills\workflow
```

Expected result:

```text
Skill is valid!
```
