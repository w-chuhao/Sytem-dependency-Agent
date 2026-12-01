# AI-assisted development: Codex, reusable skills, and project context

[Interview index](README.md)

This guide explains the development workflow behind the resume claim about
AI-assisted engineering: using Codex to explore, implement, debug, review, and
document this repository, supported by reusable skills and maintained context.
Examples describe the checked-in guidance and the collaboration demonstrated
in this project. A written workflow is evidence of an intended process, not
proof that every past change followed it or produced a measured improvement.

## The interview story

> I use Codex as a development collaborator. I define the problem and constraints,
> ask it to inspect the relevant code, and iterate on implementation and
> explanations. I maintain repository instructions, architecture indexes, and
> reusable skills so the assistant can follow our project conventions. I remain
> responsible for understanding the changes, reviewing the diff, and checking
> the behaviour. The aim is to make AI-assisted work more repeatable and easier
> to hand over, rather than relying on a long conversation alone.

Use this wording only to the extent it reflects your own practice. Be ready
to demonstrate one actual change, including the decisions you made, assistance
you received, checks you ran, and anything you corrected.

## Development assistant versus the application's investigation agent

There are two different AI workflows in this project:

| Area | Development workflow | Application investigation workflow |
| --- | --- | --- |
| User | Developer working on the repository | User asking an operational question |
| Coordinator | Codex with project instructions and selected skills | Backend LangGraph workflow |
| Actions | Read source, propose and edit files, run permitted commands, explain changes | Select approved tools, retrieve evidence, write and verify an answer |
| Context | Instructions, source, docs, task details, command output | Question, session context, tool results, evidence and references |
| Controls | Tool permissions, scoped tasks, review, tests and human judgment | Tool schemas, backend guards, allowed transitions and execution budgets |

Development skills provide reusable engineering procedures. They do not
create or execute the application's LangGraph nodes and edges. See
[agent design](agent-design.md) for that runtime architecture.


## Context files: what each layer contributes

The repository deliberately separates short navigation and rules from detailed
technical chapters. The intended reading path is to load the branch needed
for the current task, rather than every document and historical record which will waste a lot of tokens.

| File or folder | Purpose | Example of how it guides an assistant |
| --- | --- | --- |
| [Root AGENTS.md](../../AGENTS.md) | Project rules, folder map, architecture boundaries and verification expectations | Keep routes thin, queries in repositories, and CSV import preview before apply |
| [README.md](../../README.md) | Current product, source layout and local setup | Establish which features and components currently exist |
| [structure.md](../../structure.md) | Router to current request-flow explanations | Find the backend, frontend, chat, import or memory flow |
| [docs/index.md](../index.md) | Documentation entry point | Select the appropriate implementation or architecture chapter |
| Scoped AGENTS.md files | Folder-specific instructions and navigation | Follow [backend](../../backend/AGENTS.md), [services](../../backend/app/services/AGENTS.md), or [frontend](../../frontend/AGENTS.md) guidance when entering that area |
| [AI architecture index](../ai-agent-architecture.md) and `docs/ai/` | Tool safety, chat, retrieval and memory contracts | Preserve backend-owned queries and distinguish historical memory from current evidence |
| [Future architecture index](../future-architecture.md) and `docs/architecture/` | Product direction and planned platform capabilities | Avoid presenting telemetry/discovery plans as delivered features |
| [.codex/skills/](../../.codex/skills/) | Reusable task-specific development procedures | Load debugging, review, cleanup or documentation steps when applicable |
| [handover/](../../handover/README.md) | Colleague-facing setup, operation, recovery and development guides | Help another engineer understand and operate the application |
| [company-context/](../../company-context/README.md) | Separate company environment, source provenance, transfer ledger and historical evidence | Distinguish local code, a company snapshot, prepared files and verified live behaviour |

An `AGENTS.md` file gives guidance; a source module implements behaviour; a
test checks selected behaviour; a historical note records an observation.
They are different forms of evidence. If a document conflicts with current
source or a live observation, investigate and correct the mismatch.

These files preserve explicit project knowledge across sessions, but they do
not retrain the model or guarantee that every instruction will be followed.
They must be available, relevant, and kept current. Product context loading
also depends on the tool environment; this guide describes the repository's
intended reading path rather than assuming every file is automatically loaded.

## What a skill is

A skill packages instructions for a repeatable task, with optional references,
scripts, or other resources. In this repository, custom skills live under
`.codex/skills/<name>/SKILL.md`.

```text
.codex/skills/cleanup/
    SKILL.md
    references/
        cleanup-rules.md
        audit-checklist.md
```

The skill's `name` and `description` identify its purpose and usage conditions.
Its body defines the steps, boundaries, and expected output. Supporting
references keep the entry point focused and let the assistant read the
particular procedure needed. This is instruction-based customization, not
model fine-tuning. See the [official skills overview](https://developers.openai.com/plugins/concepts/skills)
and [customization overview](https://learn.chatgpt.com/docs/customization/overview).

Skills guide how an assistant uses tools; they are not themselves the shell,
file editor, test runner, or database connection. Those capabilities come from
the environment and remain subject to its actual permissions. Written rules
help guide behaviour but do not replace technical access controls.

## Engineering skills and personal preferences

Installed Agent-Skills supplies the general engineering procedures:

| Task | Relevant Agent-Skills guidance |
| --- | --- |
| Understand unfamiliar code | `context-engineering` |
| Diagnose a failure | `debugging-and-error-recovery` |
| Prove changed behavior | `test-driven-development` |
| Improve readability without changing behavior | `code-simplification` |
| Review a diff | `code-review-and-quality` |

The former local workflow skill has been retired. Personal coding-style
preferences live in the user's global `~/.codex/AGENTS.md`. They apply during
editing as well as simplification. Project contracts and graph-testing checks
remain in the repository's `AGENTS.md` files. These preferences complement the
applicable skills; they do not automatically run every engineering process.

Four custom repository skills remain for documentation, cleanup, structural
refactoring, and company context. The following sections describe them.

### Update-doc: turn decisions into maintained project knowledge

The [update-doc skill](../../.codex/skills/update-doc/SKILL.md) converts clarified
decisions and explanations into the appropriate documentation. It reads the
documentation map, distinguishes implementation from plans, edits the owning
chapter, and checks the diff and references. It avoids saving chat transcripts
as architecture documentation. Existing docs are preferred unless a new file
is appropriate or explicitly requested, as with this guide.

### Cleanup: require evidence before removing clutter

The [cleanup skill](../../.codex/skills/cleanup/SKILL.md) audits suspected unused
code or stale files before removal. It searches callers, imports, exports,
configuration, docs and external contracts, and classifies candidates by
evidence and risk. A file with no obvious import may still be a worker entry
point, migration, dynamically loaded resource, or operational artifact.

### Structure-refactor: reorganize code without changing its contracts

The [structure-refactor skill](../../.codex/skills/structure-refactor/SKILL.md)
guides domain/package moves, import updates, and public exports. It preserves
routes, tool names, worker behaviour, graph semantics and frontend response
shapes unless a task explicitly requests a change. It differs from cleanup:
the main objective is a clearer structure, not proving something removable.

### Company-code-context: preserve environment and source provenance

The [company-code-context skill](../../.codex/skills/company-code-context/SKILL.md)
captures a recurring problem in my development process: when porting changes
from my local environment to the company environment, I repeatedly had to
explain the same environment differences, determine the right source baseline,
prepare the correct files, and preserve the context needed for the next update.
I created a reusable skill to make those steps explicit and repeatable.

#### The recurring porting problem

The local Windows application and remote Linux NGINe Coder checkout are
different environments. Company model clients, TLS/certificate requirements,
container setup, storage paths, and previously applied changes must be
preserved. Copying a working local file over a company file can reintroduce an
incompatible provider client or overwrite a company-specific fix.

For example, the frontend runs on port **8080** and FastAPI on **8000**.
Browser-side `localhost` refers to the computer running the browser, not the
remote Coder host. API requests therefore need the correct forwarded URL or
frontend proxy. In one documented issue, `../8000/api` was treated as a path
on the frontend rather than a different port, so the browser received HTML
instead of API JSON. Vite also builds API settings into its JavaScript, so
changing those settings requires rebuilding the frontend.

Transfers also have practical constraints. ZIPs are extracted locally, then
individual files are copied/pasted into remote Coder. Packages need the correct
destination paths, clear prerequisites, and any filename-conversion instructions,
such as restoring transported `.json.txt` files to their final `.json` names.

I kept encountering these same porting issues, so I created the company skill
to preserve the environment knowledge and make transfers repeatable. It guides
the assistant to use the correct company source, prepare a focused ZIP with
proper file paths and prerequisites, and update the context and revision
ledger. This preserves what changed, why it changed, which earlier revisions
it depends on, and what was actually sent or verified. The next session can
continue without rediscovering the same constraints or confusing prepared
files with changes actually deployed; a ZIP filename or latest source folder
alone cannot provide that history.

#### How the skill prepares a transfer properly

The skill guides the assistant through a controlled preparation process:

1. **Establish the baseline.** Read the company context hub, relevant environment
   rules, source snapshot, and revision ledger. Compare with the live checkout
   when available; if it is unavailable, state that verification limit.
2. **Preserve company behaviour.** Adapt the requested change to company source
   and retain its existing provider, certificate, storage, and integration
   requirements. Do not assume top-level local code is deployable company code.
3. **Check revision dependencies.** Find the change family and next revision
   number. Determine whether the new update is additive or cumulative and name
   the earlier revisions it requires.
4. **Prepare and check the files.** Synchronize the intended company snapshot
   changes, run appropriate local checks, and inspect paths and package contents.
   Record what was checked and what still needs remote acceptance.
5. **Build a focused ZIP.** Include the requested production files at their exact
   relative paths. Add a concise README when setup, prerequisites, filename
   conversions, or commands need explanation. Avoid unrelated source, context
   archives, generated helpers, and test files unless their inclusion is requested
   or otherwise required by the skill's specific packaging rules.
6. **Record the handoff.** Update the single revision ledger with scope,
   prerequisites, package identity, source provenance, verification, and delivery
   status. Explain which steps run locally and which run inside remote Coder.

The skill is an instruction-driven process the assistant follows, not a
general-purpose automatic deployment system. Its
[OpenCode export reference](../../.codex/skills/company-code-context/references/workflow-export.md)
also documents an optional packaging helper for exporting a named skill.
That helper does not replace application compatibility checks.

#### How context survives the next session

The [company context hub](../../company-context/README.md) routes the assistant
to separate kinds of information:

| Context location | What it preserves |
| --- | --- |
| `company-context/environment/` | Company environment and provider constraints |
| `company-context/references/` | Maintained implementation guidance and source provenance |
| `company-context/company_code/` | A company source reference snapshot with a documented baseline |
| `company-context/transfers/versions.md` | Revision families, dependencies, scope, checks, and delivery evidence |
| `company-context/archive/` | Dated sessions and original evidence for historical questions |
| `handover/` | Maintained setup, update, recovery, and verification procedures |

This gives the next session an explicit starting point rather than requiring
the entire transfer history to be reconstructed from chat. Current guidance
and original evidence have different roles: preserve historical observations,
and record corrections in the maintained guidance. Context preservation does
not mean putting all these folders inside every ZIP; the package stays focused
on the requested delivery while the local context records the reasoning.

The ledger distinguishes **prepared**, **confirmed sent**, and **confirmed
deployed**. Preparing or sending files is not proof they are running remotely.
Unknown status stays unknown until there is confirmation or other evidence.
A latest-only snapshot is also not a complete history or a guaranteed rollback
source; preserve revision metadata and verified history where available.

#### Example: a later change depends on an earlier update

Suppose a new retrieval fix assumes a schema helper introduced in an earlier
revision. The assistant should inspect the ledger and company snapshot, identify
that prerequisite, and prepare the new files with an explicit dependency. It
should not silently label the ZIP standalone or copy an entire local application
into it. If the live checkout has conflicting edits, those files need comparison
and merging rather than blind replacement. This is an illustrative scenario,
not a claim about a particular deployed revision.

For a skill-only OpenCode transfer, the destination is
`.opencode/skills/<name>/` with the selected skill and its required resources.
Invocation wording is adapted for OpenCode and Codex-only metadata is omitted.
Installing that skill requires no application rebuild; deploying backend code
has different verification and rebuild requirements.

**Interview explanation:** "When porting changes to the company environment,
I kept encountering the same packaging and context problems. I turned those
lessons into a reusable skill that checks the company baseline, preserves
environment-specific changes, prepares a focused ZIP with the right paths and
prerequisites, and updates a revision ledger and context files. That lets the
next session pick up the work with a clearer history. I still compare the
target files and verify the remote result; creating the package is only the
preparation step."

## Example task prompts and expected outcomes

These are reusable examples, not a record of completed fixes:

| Task | Example prompt | Expected evidence |
| --- | --- | --- |
| Explore | `Trace how a chat result highlights graph nodes. Explain the contracts before editing.` | Relevant API client, hook, graph action helper and stable IDs |
| Debug | `Investigate why this query returns no evidence. Separate empty results from backend failure.` | Observed symptom, tested hypothesis, focused fix and regression check |
| Review | `Review this diff for regressions in CSV preview and apply.` | Findings tied to actual changed behaviour, or an explicit no-findings result with limits |
| Refactor | `Use structure-refactor to group these related service modules while preserving public imports.` | Updated imports/exports, stale-reference search and focused tests |
| Document | `$update-doc Record the implemented behaviour and remaining limitations in the owning chapter.` | A source-backed documentation diff and repaired navigation where needed |

## Responsibility, verification, and honest impact claims

For interview purposes, separate what the developer owns from what AI assists:

| Developer responsibility | AI assistance |
| --- | --- |
| Define user needs, constraints and acceptance criteria | Find relevant code and explain alternatives |
| Decide architecture and trade-offs | Propose implementations and identify possible risks |
| Understand and review the final diff | Edit scoped files and inspect callers |
| Choose suitable checks and interpret their limits | Run permitted checks and summarize their output |
| Decide whether the result is ready to use or deploy | Produce reviewable code, documentation and handover material |

Check observable behaviour rather than accepting the assistant's confidence.
For code changes, use focused pytest coverage, frontend typecheck/build/tests,
or a representative manual flow as appropriate. Inspect both success and
important failure paths. Mocked tests do not prove live model quality or
deployment readiness. For documentation-only changes, inspect wording,
relative links, navigation and the diff; application tests are usually unnecessary.

Keep private configuration and credentials out of prompts and documentation.
Use only data and tools permitted by the target environment. An instruction to
avoid secrets is useful guidance, but actual permissions and data-handling
arrangements remain necessary.

The expected benefits are less repeated explanation, more consistent changes,
easier codebase navigation, and clearer handover. Quantify them only with
evidence. A possible measurement plan is to compare similar tasks by completion
time, review rework, escaped defects and onboarding effort while accounting for
task complexity. Do not invent a productivity percentage or imply that AI
self-review is independent human review.

## Reviewing and accepting AI-generated backend code

Code that compiles, runs locally, or looks polished is not automatically ready
to accept. Review seven areas: requirements, boundary conditions, security,
performance, maintainability, tests, and monitoring/recovery. These are general
engineering checks for human-written code as well. This section is an interview
framework, not evidence that every control below is implemented or deployed in
this repository.

### 1. Align the implementation with requirements

Establish the required outcome before judging code style. A syntax error is
visible; a misunderstood requirement can hide behind a successful response.
Check endpoints, methods, parameters, return values, business rules, and state
changes individually against observable acceptance criteria.

For example, if placing an order must deduct stock, an implementation that only
sends a notification is incomplete. Define the trigger, required inputs,
inventory rule, resulting order state, response, and failure outcome. Distinguish
"request accepted", "work queued", and "operation committed"; they are different
contracts. Messaging can implement an asynchronous workflow, but the complete
workflow must still deliver the required outcome and handle failures.

Correct requirement mismatches before acceptance. Beautiful code implementing
the wrong behaviour does not solve the business problem.

### 2. Check boundaries, failures, and consistency

Use a checklist rather than assuming the happy path proves reliability. For
each applicable item, define the expected behaviour and verify its handling:

| Check | What to inspect |
| --- | --- |
| Null/empty values | Missing fields, explicit nulls, empty strings, whitespace, and empty collections may have different meanings. Zero and false may be valid inputs. |
| Bounds and arithmetic | Handle absent results, invalid array indexes, minimum/maximum values, and division by zero deliberately. |
| Exceptions | Cover error paths and third-party connection errors, malformed responses, rate limits, and service failures. Do not swallow errors or report failed writes as successful. |
| Timeouts | Bound dependency waiting and release resources appropriately. A timeout means no timely result; the remote operation may still have completed. |
| Retries | Retry suitable transient failures with bounded attempts, delays, and a total time budget. Avoid retry storms and duplicated side effects. |
| Concurrency | Preserve rules when operations overlap. Two requests must not both purchase the final item after separately reading the same stock value. |
| Idempotency | Repeating the same logical request should not create unintended extra effects. Enforce operation identifiers or idempotency keys durably, including concurrent duplicates. Separate legitimate operations remain possible. |
| Transaction rollback | Related database changes should commit or roll back together where atomicity is required. Check for invalid partial state after failure. |

Retries, idempotency, and transactions address different problems. A payment
request can time out after being processed; retrying it requires duplicate
protection. A database rollback cannot undo an externally processed payment,
published message, or delivered email; those effects need coordination or
compensating recovery. Assess every checklist item, but do not add mechanisms
that have no purpose for the operation.

### 3. Review security independently of functionality

Working functionality is only a baseline. Do not treat AI confidence as security
expertise. Review these five areas explicitly, especially in user-data and
permission modules:

1. **SQL injection:** avoid inserting raw user input into query text. Use
   parameterized queries for values and allowlisted choices for dynamic query
   structure such as column names or sort directions. Validation alone does
   not replace parameterization.
2. **Input validation and encoding:** validate types, lengths, ranges, formats,
   and domain rules on the backend. Apply destination-specific protection;
   HTML encoding does not make data safe for SQL or shell execution.
3. **Hardcoded secrets:** keep passwords, API keys, tokens, private keys, and
   signing secrets out of source and committed configuration. Supply them
   through appropriate runtime configuration or secret management.
4. **Sensitive logs:** inspect normal and error paths for passwords, tokens,
   cookies, authorization headers, and sensitive request bodies. Redact or
   omit them while retaining useful diagnostic context.
5. **Tokens and permissions:** authentication establishes identity;
   authorization determines permitted actions and resources. Check token
   validity/expiry and applicable issuer/audience, ownership, role, and tenant
   rules. A valid token or hidden frontend button is insufficient access control.

For example, returning an order correctly is still unsafe if any authenticated
user can retrieve another user's order. These five checks are a starting point,
not an exhaustive security assessment.

### 4. Evaluate performance and resources at production scale

Local speed with a small dataset is insufficient. Assess representative data
volumes and concurrency against latency, throughput, error-rate, and resource
expectations. Imagine 100 times the data to expose assumptions; this is a
thought experiment, not a universal benchmark.

| Risk | Meaning and review direction |
| --- | --- |
| N+1 queries | One list query followed by one query per item; 100 items can cause 101 queries. Consider joins, batch retrieval, or suitable preloading. |
| Whole-table loading | Avoid transferring and retaining all rows when filtering, aggregation, streaming, or bounded batches can do the work. Streaming does not help if later code accumulates everything. |
| No pagination | Bound page sizes and define stable ordering to control query cost, response size, network traffic, and client work. |
| Missing caching | Consider reuse of expensive repeated work where justified. Caching is not always necessary; assess freshness, invalidation, memory bounds, and permission-safe keys. |
| Broad locks | Avoid serializing unrelated operations. Lock enough to preserve the rule without blocking unnecessary work. |
| Poor thread-pool settings | Too few workers cause waiting; too many can overwhelm memory, databases, or dependencies. Bound queues as well as worker counts. |
| Slow queries | Inspect query plans, data scanned, filtering, ordering, and time holding scarce resources. One slow query can delay the endpoint and exhaust shared capacity under load. |
| Memory growth | A leak retains unneeded objects; excessive legitimate allocation can also cause an out-of-memory failure without a leak. Check both release and bounded working-set size. |
| Resource contention | Look for deadlocks, blocked workers, and exhausted pools. A slow dependency can fill queues, trigger retries, and spread a cascading failure. |

Verify stability under realistic load and failure conditions, not only whether
one request completes quickly.

### 5. Assess maintainability

The team owns the code after generation. Ask whether someone six months later
can understand and safely change it:

- **Names and control flow:** make domain intent, decisions, side effects, and
  failure paths clear. A method named `validate_order` should not unexpectedly
  change inventory. Shorter code is not necessarily clearer code.
- **Single responsibility:** keep coherent responsibilities together and
  separate unrelated concerns. An orchestration method may coordinate a
  workflow while delegating focused work; every function need not be tiny.
- **Duplication:** consolidate genuinely shared business rules to prevent drift,
  without forcing unrelated concepts into the same abstraction.
- **Comments:** explain constraints and reasoning, such as why a payment retry
  must reuse its identifier. Avoid comments that merely repeat obvious code.
- **Overengineering:** require a concrete purpose for extra inheritance,
  factories, interfaces, and configuration layers. Prefer the simplest design
  that supports the actual requirements.

AI can assist future maintenance; responsibility for understanding and
maintaining the delivered implementation remains with the team.

### 6. Complete tests and challenge generated test cases

Untested generated code is unfinished. Cover the relevant testing perspectives
and run the applicable checks before release:

| Perspective | What it establishes |
| --- | --- |
| Unit tests | Focused behaviour, such as quantity validation, pricing, or result mapping |
| Boundary cases | Empty inputs, out-of-bounds access, exact limits, zero stock, and maximum sizes |
| Exception cases | Error paths, dependency failures, and correct state after failure |
| Integration tests | Connected API/service/repository/database behaviour, contracts, and transactions |
| Regression tests | Existing behaviour survives changes and fixed defects remain fixed |

These perspectives overlap: one test can be a unit, boundary, and regression
test. Generated tests may be numerous, fast, and show high coverage while
omitting the most important scenario. Coverage measures execution, not the
correctness of expectations or the completeness of business scenarios.

Derive expected results from requirements. If implementation and tests share
the same misunderstanding, both can agree and still be wrong. Inspect
assertions, state changes, and mocks; do not mock away the integration being
claimed. Human review should confirm critical scenarios independently of the
assistant's confidence. Ask: "Would a plausible defect make this test fail?"

For the order example, verify exact stock deduction, rejection of insufficient
stock, no invalid completed order after failure, duplicate-request protection,
and no overselling under concurrency. Passing tests provide evidence, not proof
that all defects or production risks are absent.

### 7. Prepare monitoring, rollback, and data recovery

Deployment begins the operational responsibility. Design detection and recovery
before release rather than assuming the assistant will supply them automatically:

- **Logs:** record actionable events, errors, and correlation identifiers so a
  request can be traced without exposing secrets or unnecessary personal data.
- **Metrics:** observe request/error rates, latency, CPU/memory, connection use,
  queue depth, and business outcomes. A running process can still fail its users.
- **Alerts:** define meaningful conditions, recipients, and investigation
  context. Unowned or noisy alerts provide weak protection.
- **Rapid rollback:** retain a usable previous version and a verified procedure.
  Check compatibility with the current configuration, database schema, and
  data; having an old build alone does not establish rollback readiness.
- **Data recovery:** identify affected records and prepare suitable backups,
  corrective operations, or reconciliation. Rolling back code does not repair
  stock deducted twice or reverse external payments/messages.

Define acceptable recovery time and data loss, and how restored behaviour and
data will be checked. Application rollback and data recovery are separate parts
of the safety net.

### Concise interview answer

> I review AI-generated backend code against seven areas. First I trace the
> implementation to the business requirements, including inputs, state changes,
> and response semantics. Then I check edge cases, exceptions, timeouts, retries,
> concurrency, idempotency, and transactions. I review injection, validation,
> secrets, logs, and authorization, and assess performance at realistic scale.
> I check maintainability and run meaningful unit, boundary, failure, integration,
> and regression tests. I review generated tests against the requirements because
> high coverage can miss critical scenarios. Before release, I also check
> monitoring, rollback compatibility, and data recovery. AI helps produce and
> inspect the work; I remain responsible for acceptance and the limits of the
> evidence. I would demonstrate this with an actual change and its checks.

## Interview questions and suggested answers

### What did you build beyond asking an AI to write code?

> I organized the surrounding development process: project rules, folder maps,
> architecture context, and reusable task-specific skills. They tell the
> assistant where to look, which contracts to preserve, and what evidence to
> provide. I can demonstrate that structure through the checked-in files.

### What is the difference between AGENTS.md and SKILL.md?

> AGENTS.md describes how to work in this project or folder. SKILL.md describes
> how to perform a particular repeatable task. The documentation supplies the
> deeper technical context, and source and tests establish actual behaviour.

### Why not put everything in one large prompt?

> I keep general rules short and route to focused references. That reduces
> repeated context and makes the instructions easier to maintain. I still
> check that the assistant has loaded the relevant branch and understood it.

### How do you avoid blindly accepting generated code?

> I ask for the reasoning behind a change, trace its callers and data contracts,
> inspect the diff, and run suitable checks. If the explanation conflicts with
> source or observed behaviour, I investigate before accepting the result.

### What if the skill instructions are wrong?

> Skills are maintained project artifacts and can become stale. I review them
> alongside the implementation, correct misleading instructions, and rely on
> source inspection, tests and real observations to validate the outcome.

### How is this relevant to a Legal and Compliance transformation role?

> It shows how I approach AI adoption as an engineering and communication
> problem: define a workflow, provide relevant context, preserve boundaries,
> validate outputs, and make the process understandable to others. I would
> adapt that approach to the team's approved tools, data rules and review
> requirements, then measure whether it improves the business task.

## Evidence to bring to the interview

Prepare one non-sensitive example with a clear user problem, your initial
instructions, the selected skill, a small before/after diff, and validation
results. Explain one assumption or suggestion you corrected, your personal
contribution, and an unresolved limitation. Use approved or synthetic material
when demonstrating company-related work.

The repository files establish the workflow's structure. Your own concrete
example establishes how you used it and what value it delivered.
