---
name: workflow
description: Use when the user explicitly invokes $workflow for this repository to choose and follow a focused code workflow before editing, debugging, reviewing, testing, simplifying, or planning implementation. Provides repo-scoped sub-workflows for targeted codebase exploration, evidence-based debugging, solo pre-commit code review, focused test planning, and behavior-preserving simplification without making those sub-workflows independently triggerable.
---

# Workflow

Use this skill only when the user explicitly asks for `$workflow`.

Choose the smallest matching workflow:

- For unfamiliar code changes, feature work, refactors, reviews, or implementation planning, read `references/explore-codebase-lite.md`.
- For errors, failing tests, broken behavior, API bugs, frontend bugs, backend bugs, database bugs, agent/tool bugs, or runtime issues, read `references/debug-code-lite.md`.
- For local solo code review, pre-commit review, changed-file review, "is this safe to commit", or review before submission, read `references/code-review-lite.md`.
- For test planning, regression tests, coverage checks, validation strategy, or deciding what tests to add before submission, read `references/test-engineer-lite.md`.
- For simplifying, cleaning up, removing duplication, improving naming, or lightly refactoring working code without behavior changes, read `references/code-simplifier-lite.md`.

If multiple workflows apply, start with the one closest to the user request: debug failures first, plan regression tests for fixes, simplify only after current behavior is clear, review finished changes before commit, and use exploration only for missing code context.

## Shared Rules

1. Keep exploration targeted to the current task.
2. Prefer `rg` and `rg --files` for searches.
3. Avoid secrets, `.env` files, credential files, generated outputs, dependency folders, caches, and unrelated large artifacts.
4. Respect this repository's `AGENTS.md` boundaries.
5. Keep summaries concise unless the user asks for a broader architecture view.
6. If the user asks to implement or fix, investigate first, then make the smallest safe change once the relevant pattern or root cause is clear.
