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

The local `workflow` skill is a reusable development procedure. It does not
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
.codex/skills/workflow/
    SKILL.md
    references/
        explore-codebase-lite.md
        debug-code-lite.md
        code-review-lite.md
        test-engineer-lite.md
        code-simplifier-lite.md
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

## The five custom skills in this repository

### Workflow: choose a focused engineering procedure

The [workflow skill](../../.codex/skills/workflow/SKILL.md) is explicitly invoked
with `$workflow`. It selects the smallest applicable procedure:

| Procedure | Main purpose |
| --- | --- |
| Explore codebase | Understand how the relevant code works before changing it |
| Debug code | Investigate an observed failure, establish its cause, and fix it |
| Code review | Examine a change for possible defects and regressions |
| Test engineer | Design evidence of correct behaviour and protection against regressions |
| Code simplifier | Make working code clearer while preserving its behaviour |

These references are sub-workflows, not five independently launched agents.
By default, the skill chooses one matching procedure. Only an explicit request
for a full or complete workflow triggers the longer applicable sequence.
For code changes, it also requires the simplification reference as a clarity
constraint; that does not authorize unrelated refactoring.

#### Explore codebase: understand how the relevant code works before changing it

**Main question:** "Where does this behaviour live, and how do its parts fit together?"

The [exploration procedure](../../.codex/skills/workflow/references/explore-codebase-lite.md)
starts with a targeted, read-only investigation. The assistant locates the
entry point and follows callers, data contracts, service boundaries, and
related tests. It uses existing code patterns to determine where a change
belongs instead of creating a parallel implementation from assumptions.

It chooses an appropriate depth: a quick symbol lookup, a medium investigation
of one feature, or a thorough trace when a task crosses frontend/backend or
AI/database boundaries. Thorough exploration still follows the task; it does
not mean reading every document, generated file, or historical package.

**Example:** Before changing chat-driven highlighting, trace the chat response
through the frontend hook, graph action mapper, and graph state. Check which
stable node and edge IDs the backend must return. This reveals whether the
change belongs in response mapping, UI state, or graph rendering.

**Expected output:** A compact map of relevant files and existing patterns,
known gaps, the smallest safe implementation plan, and suggested checks. For
non-trivial tasks the reference supplies an `exploration_summary` format;
small, obvious tasks can use a short explanation.

**Interview explanation:** "I ask the assistant to trace the existing path
before editing, so proposed changes respect the application's boundaries and
contracts."

#### Debug code: investigate an observed failure and fix its cause

**Main question:** "Why is this failing, and how do we fix it?"

The [debugging procedure](../../.codex/skills/workflow/references/debug-code-lite.md)
captures the triggering action, expected and actual behaviour, and relevant
error details. It reproduces the failure where practical or traces the exact
failing path. For ambiguous symptoms, it forms two to four hypotheses and
identifies evidence that would support or disprove each one.

The assistant checks likely causes using focused tests, stack traces, actual
response shapes, and nearby error handling. Once the cause is established and
a fix is requested, it changes only the necessary files, preserves contracts,
and verifies the original failure and important regression risks. If the cause
remains uncertain, it reports that uncertainty rather than presenting a guess
as a confirmed diagnosis.

**Example:** If evidence search appears empty, distinguish a successful search
with no matches from an embedding error, unavailable search backend, or source
filtering. Inspect the relevant retrieval path and trace before changing
ranking thresholds or prompts. These are possible causes to investigate,
not a claim that a particular failure occurred.

**Expected output:** Symptom, supported cause or remaining hypotheses, focused
fix, commands and results, and unresolved limitations. Existing tests should
be extended with an appropriate regression case when needed.

**Interview explanation:** "I use AI to help test debugging hypotheses, but
the fix must be supported by observed behaviour or a focused test."

#### Code review: examine a change for possible defects

**Main question:** "What problems might this change introduce?"

The [review procedure](../../.codex/skills/workflow/references/code-review-lite.md)
starts with `git status` and `git diff`, then reads directly related callers
and tests. It prioritizes wrong behaviour, boundary conditions, regressions,
security issues, and meaningful coverage gaps before style preferences.
Reviewing a change does not itself authorize rewriting the implementation.

Project-specific checks include traversal direction and propagation rules,
stable system IDs, frontend/backend response compatibility, loading/error
states, CSV preview before apply, and approved AI tools rather than executable
model-generated database queries.

**Example:** A change that replaces returned `systemId` values with display
names may produce readable JSON while breaking graph highlighting. Review
should follow the response into its frontend consumer and identify that
contract break, rather than judging the backend function alone.

**Expected output:** Findings ordered by severity, with file/line references,
the triggering condition, impact, and a focused recommendation. If no
actionable findings are found, say so and identify verification gaps. AI
self-review is another inspection pass, not independent human assurance.

**Interview explanation:** "I use AI review to look for concrete failures
across the changed path, then assess the findings and remaining risks myself."

#### Test engineer: design evidence of correct behaviour

**Main question:** "What checks would demonstrate that this behaves correctly?"

The [test procedure](../../.codex/skills/workflow/references/test-engineer-lite.md)
first defines what must remain true and what could break. It traces the
critical path and inspects existing coverage before proposing new tests.
It reuses local frameworks, fixtures, and mocks, and prioritizes regression
cases, critical success/failure paths, boundaries, and integration contracts.

For this project, that can mean pytest checks of service semantics and result
mapping, scripted-model tests of agent routing and verifier recovery, or
frontend tests of graph state and import interactions. Each proposed test
should name the risk it covers. Deterministic unit tests avoid real model
calls and destructive database operations; live integration or model-quality
claims require separate evidence.

**Example:** To validate verifier-driven recovery, script a verifier response
requesting more evidence and check that the workflow performs the additional
lookup and reviews the answer again. Also check that budget exhaustion stops
the loop. A test that only checks that a helper was called would provide less
evidence about the required behaviour.

**Expected output:** A focused test plan or implemented tests when requested,
commands to run, actual results when executed, and an explanation of what
passing checks do and do not establish. A recommended command is not a passed
check. Avoid adding tests that merely mirror the implementation.

**Interview explanation:** "I ask what risk each test covers, reuse existing
coverage, and separate deterministic workflow tests from live model evaluation."

#### Code simplifier: make working code clearer while preserving behaviour

**Main question:** "How can this be easier to understand and maintain without changing what it does?"

The [simplification procedure](../../.codex/skills/workflow/references/code-simplifier-lite.md)
first identifies inputs, outputs, side effects, public contracts, error
behaviour, and relevant checks. It then looks for unclear names, repeated
logic, unnecessary branching, stale comments, confirmed dead paths, or files
mixing unrelated responsibilities. A useful helper or domain package should
make the code easier to understand, not merely shorten it.

It preserves routes, response shapes, tool names and schemas, graph semantics,
stable IDs, worker behaviour, and preview/apply boundaries unless a change is
explicitly requested. Dead code is removed only with usage evidence. Similar
code is combined only when its behaviour and constraints are actually shared.

**Example:** If a chat coordinator mixes orchestration with substantial parsing
and formatting logic, move cohesive helpers into focused modules while keeping
the coordinator entry point and public imports stable. Verify callers and
focused behaviour checks. This is an illustrative refactor, not a record of a
completed change.

**Expected output:** A reviewable diff, the reason it is clearer, the contracts
preserved, and checks supporting unchanged behaviour. Broad cleanup and
unrelated architectural redesign remain outside a focused simplification task.

**Interview explanation:** "I use AI to reduce maintenance complexity, while
requiring evidence that external behaviour and integration contracts remain
unchanged."

#### How the procedures fit together

For an explicitly requested full workflow, the applicable sequence is
exploration, debugging, test planning, simplification, and final review. Steps
depend on the task: a feature may have no failure to debug, while a narrow
review request should produce findings rather than silently implement fixes.
For ordinary requests, the skill selects the closest procedure and reads only
the supporting references needed. The common principle is evidence before
change, a bounded scope, and checks matched to the actual risk.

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
| Explore | `$workflow Trace how a chat result highlights graph nodes. Explain the contracts before editing.` | Relevant API client, hook, graph action helper and stable IDs |
| Debug | `$workflow Investigate why this query returns no evidence. Separate empty results from backend failure.` | Observed symptom, tested hypothesis, focused fix and regression check |
| Review | `$workflow Review this diff for regressions in CSV preview and apply.` | Findings tied to actual changed behaviour, or an explicit no-findings result with limits |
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
