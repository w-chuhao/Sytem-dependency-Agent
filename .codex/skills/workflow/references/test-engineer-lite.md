# Test Engineer Lite

Use this workflow for test planning, writing focused tests, improving coverage, validating bug fixes, or deciding what checks to run before committing.

## Core Rule

Do not add random tests. Identify the critical behavior, highest-risk paths, and smallest set of tests that provide useful evidence.

For bug fixes, prefer a regression test for the fixed behavior before adding broader coverage.

## Testing Flow

### 1. Identify The Behavior

Determine:

- Behavior or change that needs evidence.
- Files, modules, routes, components, services, repositories, queries, or agent tools involved.
- Expected behavior.
- What could break.
- Whether the change is frontend, backend, database, agent, integration, config, or environment logic.

### 2. Trace The Critical Path

For a feature, trace the smallest important path:

- User action or API request.
- Validation.
- Service or business logic.
- Repository/database query or external call.
- Response shape or UI update.
- Error handling.

For a bug fix, trace:

- Failing condition.
- Root cause.
- Fixed branch.
- Regression risk.

### 3. Check Existing Tests

Before writing tests:

- Inspect nearby tests under `backend/tests` or the relevant frontend area.
- Follow existing naming, style, fixtures, and helpers.
- Reuse existing mocks.
- Avoid introducing a new test framework.
- Avoid duplicating coverage that already exists.

Do not test implementation details unless existing tests in that area already do.

### 4. Choose Highest-Value Tests

Prioritize:

1. Regression test for the bug or changed behavior.
2. Critical success path.
3. Important failure path.
4. Boundary conditions.
5. Integration points.
6. Frontend loading, empty, and error states when UI behavior changed.

Aim for maximum confidence with the minimum useful test count.

## Project-Specific Testing Notes

### Backend / FastAPI

Prefer focused pytest coverage under `backend/tests`.

Prioritize:

- Correct route and method.
- Request validation and expected status codes.
- Response shape expected by the frontend.
- Service called with correct semantics.
- Domain errors translated into HTTP responses.
- Routes staying thin while services own orchestration.

### Services And Repositories

Prioritize:

- Service validation of payload semantics.
- Repository result mapping.
- Missing properties and empty result behavior.
- Stable `systemId` handling.
- Protocol naming.
- `propagate` handling.

### Neo4j / Graph Logic

Prioritize:

- Traversal direction.
- Directed `AFFECTS` relationship behavior.
- Blast radius following outgoing relationships.
- Root-cause style queries following incoming relationships when relevant.
- `propagate=false` stopping propagation when required.
- Duplicate paths not duplicating frontend results.
- Unknown system IDs returning safe responses.
- Parameterized Cypher rather than string-built queries.

### Frontend / React

Use existing frontend test conventions if present. If no relevant frontend test harness exists, manual verification plus `npm run build` from `frontend` is acceptable.

Prioritize:

- User action triggers the expected backend API call.
- Request payload and response handling match backend contracts.
- Loading, empty, and error states.
- Graph selection, inspection, fit, and highlighting behavior.
- CSV import preview-first/apply-second flow.
- Stable node and edge IDs used by graph actions.

### AI Agent / Tooling

Prioritize:

- Routing and tool selection.
- Tool argument schema validation.
- Unsupported/write requests blocked safely.
- Tool traces exposed in frontend-facing response shape when expected.
- Verifier behavior.
- LLM/API failure fallback behavior.
- Model-generated database queries excluded from execution.

## Write Tests Safely

When implementation is requested:

- Modify only relevant test files.
- Keep tests deterministic.
- Avoid real network calls.
- Avoid destructive database operations.
- Avoid new dependencies unless necessary.
- Keep each test focused on one behavior.

## Verify Evidence

After adding or recommending tests, explain:

- What risk each test covers.
- How to run the tests.
- What passing results prove.
- What is still not covered.

## Output Before Writing Tests

For non-trivial test work, respond briefly with:

```yaml
test_plan:
  behavior_under_test: string
  risk_level: low | medium | high
  existing_tests_found:
    - path: string
      relevance: string
  highest_value_tests:
    - name: string
      type: unit | integration | manual
      risk_covered: string
      why_it_matters: string
  suggested_commands:
    - string
  manual_checks:
    - string
  coverage_gaps:
    - string
```

For small obvious test additions, use concise prose instead of the full YAML block.
