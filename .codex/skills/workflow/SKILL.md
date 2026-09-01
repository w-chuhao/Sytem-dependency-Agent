---
name: workflow
description: Use when the user explicitly invokes $workflow for this repository to choose and follow a focused code workflow before editing, debugging, reviewing, testing, simplifying, or planning implementation. Provides repo-scoped sub-workflows for targeted codebase exploration, evidence-based debugging, solo pre-commit code review, focused test planning, and behavior-preserving simplification without making those sub-workflows independently triggerable.
---

# Workflow

Use this skill only when the user explicitly asks for `$workflow`.

When code changes will be made, always read `references/code-simplifier-lite.md`
before editing, even if the user does not explicitly ask for simplification.
Use it as a cleanup and clarity constraint; it does not replace the primary
debug, review, test, or exploration workflow.

By default, choose the smallest matching workflow:

- For errors, failing tests, broken behavior, API bugs, frontend bugs, backend bugs, database bugs, agent/tool bugs, or runtime issues, read `references/debug-code-lite.md`.
- For local solo code review, pre-commit review, changed-file review, "is this safe to commit", or review before submission, read `references/code-review-lite.md`.
- For test planning, regression tests, coverage checks, validation strategy, or deciding what tests to add before submission, read `references/test-engineer-lite.md`.
- For simplifying, cleaning up, removing duplication, improving naming, or lightly refactoring working code without behavior changes, read `references/code-simplifier-lite.md`.
- For unfamiliar code changes, feature work, refactors, or implementation planning, read `references/explore-codebase-lite.md`.

If multiple workflows apply in the default mode, start with the one closest to
the user request: debug failures first, test planning for validation-focused
requests, review for review requests, simplification for cleanup-only requests,
and exploration when the main need is understanding code before implementation.
Remember to remove unused code, comments, and dead paths when simplifying or refactoring. Avoid making changes that are not directly related to the user request unless they are necessary for safety, clarity, or correctness.

Only when the user explicitly asks for a "complete workflow" or "full workflow", follow this
sequence as applicable:

1. Explore relevant code and existing patterns with `references/explore-codebase-lite.md`.
2. Debug failures or root causes with `references/debug-code-lite.md`.
3. Plan tests or validation with `references/test-engineer-lite.md`.
4. Simplify the intended change with `references/code-simplifier-lite.md`.
5. Review the final diff with `references/code-review-lite.md`.

## Shared Rules

1. Keep exploration targeted to the current task.
2. Prefer `rg` and `rg --files` for searches.
3. Avoid secrets, `.env` files, credential files, generated outputs, dependency folders, caches, and unrelated large artifacts.
4. Respect this repository's `AGENTS.md` boundaries.
5. Keep summaries concise unless the user asks for a broader architecture view.
6. If the user asks to implement or fix, investigate first, then make the smallest safe change once the relevant pattern or root cause is clear.
7. Prefer readability-oriented structure when editing:
   - When a file mixes multiple responsibilities or grows into a catch-all module, prefer splitting it into focused files or a small package with a clear entrypoint.
   - Keep external behavior and public imports stable unless the user explicitly asks to change them.
   - Prefer a main coordinator file that calls smaller domain-specific helpers when that makes the code easier to read and maintain.
