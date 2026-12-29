---
name: extract-business-behavior-dsl
description: Extract a readable, traceable Business Behavior DSL from only the target repository's src directory. Use when reverse-engineering API or microservice source into Operations, Aggregates, Interactions, and state-transition-chain-centered BusinessBehaviors; analyzing cross-service state changes and partial outcomes; generating a human-readable YAML/Markdown/Mermaid view; compiling to canonical DSL 2.0; or reporting src-backed semantics through optional standard profiles.
---

# Extract Business Behavior DSL

## Purpose

Recover source-backed business state changes and cross-service effects from `src/`. Make the readable state-transition chain the primary output and generate the verbose canonical DSL only as a machine/audit artifact.

Treat the DSL as a test-oriented semantic model, not as a call graph, an endpoint catalog, or a prose summary.

## Source Boundary

Analyze only descendants of `src/`:

- production source below `src/main/...`;
- tests, fixtures, and test resources below `src/test/...`;
- contracts, migrations, schemas, configuration, and other resources below `src/...`.

Do not inspect root build files, root documentation, previous behavior/DSL outputs, reports outside `src`, sibling repositories, or remote systems. Record `sourceScope.root: src`. Treat outside-src artifacts as intentionally excluded, not missing inputs.

## Authority and Evidence Rules

Use this precedence among files below `src/` when they disagree:

1. Executable source code and persistence/state logic.
2. Tests that exercise the current implementation.
3. API/message contracts and resources below `src/`.
4. Comments or local documentation below `src/`.

Never invent an endpoint, state, failure branch, remote service, field binding, or business rule. Attach at least one `evidenceRef` to each operation, interaction, aggregate transition, invariant, and business behavior. Mark interpretation as `EXTRACTED`, `INFERRED`, or `MANUAL`; use `INFERRED` only when the inference and its basis are explicit.

## Output Contract

Create a readable bundle in the user-selected output directory:

1. `index.yaml` — source scope plus Service, Operation, Contract, Aggregate, and Interaction catalogs.
2. `behaviors/<id>-<name>.yaml` — one compact, state-chain-centered readable behavior per file.
3. `evidence.yaml` — detailed `src/...` locations and source claims.
4. `profiles/<profile>.yaml` — create only for applicable standard profiles.
5. `assessment.yaml` — full profile coverage, residual gaps, and unresolved questions.
6. `generated/business-behavior.md` — readable summary and Mermaid state-transition diagrams.
7. `generated/full.dsl.yaml` — compiled canonical DSL 2.0 for validation and downstream tools.
8. `generated/business-behavior-validation.md` — errors, warnings, confidence, and limitations.

For ten or fewer behaviors, a single `business-behavior.readable.yaml` may contain `index`, evidence, and behavior lists. Prefer the split bundle beyond ten behaviors.

Keep stable IDs across reruns. Prefer semantic IDs such as `ba.journal-incoming`, `op.journalpost.get`, and `ix.ba-to-journalpost.get`; do not renumber unchanged elements because source order changed.

## Extraction Workflow

### 1. Establish scope

Verify that `src/` exists. Inventory only `src/` and record included descendants under `sourceScope`. Do not silently limit analysis to REST controllers when `src/` also contains consumers, schedulers, jobs, GraphQL resolvers, RPC handlers, CLI commands, or database-triggered work.

### 2. Build the operation inventory

Inspect entrypoints below `src/` and trace each through application/domain services far enough to identify its business outcome. Model one `Operation` per independently invocable capability. Preserve the exact route, method, RPC name, topic, schedule, or command signature visible in `src/`.

Separate setup operations from the operation whose outcome defines a behavior. A setup call belongs in `Scenario.preconditions` or an earlier flow node; do not relabel it as the core operation.

Read [references/source-mapping.md](references/source-mapping.md) for framework-neutral rules and Java/Spring/Kotlin examples.

### 3. Recover aggregate state machines

Identify aggregate roots and stable business identifiers before grouping workflows. Extract lifecycle states, source-backed transitions, invariants, uniqueness rules, and externally visible effects. Record each transition as `from → to`, its trigger, guard, effect, and evidence.

Do not turn every repository call into a state transition. Keep only state changes that matter to business outcomes or test setup/assertions.

### 4. Recover interactions and service topology

Model every business-relevant cross-boundary call as an `Interaction`, including synchronous calls, produced/consumed events, queued tasks, callbacks, and scheduled handoffs. Resolve `caller`, `callee`, and `targetOperationRef` when the target source is available; otherwise use an external service stub plus an `UNKNOWN` gap.

Capture observable reliability semantics only when evidenced: timeout, retry, idempotency key, correlation key, delivery guarantee, ordering, fallback, and consistency expectation. Do not infer these from a client library's default behavior.

### 5. Build state-transition chains

Define a BusinessBehavior only when at least one path contains a source-backed aggregate transition. Build it in this order:

1. business goal and trigger;
2. aggregate states before the trigger;
3. ordered completed transitions for the main path;
4. ordered completed transitions for alternative, failure, and recovery paths;
5. terminal outcome and final aggregate states for every path;
6. supporting reads, validations, decisions, interactions, events, and tasks.

Keep pure reads, previews, searches, formatting endpoints, and diagnostics in the Operation catalog. Include a read in a behavior only when it loads transition prerequisites, chooses a state-changing branch, verifies a transition, or exposes asynchronous completion. Never invent read states.

Author behaviors with [references/readable-dsl.md](references/readable-dsl.md). Use list order for linear chains; use explicit graph detail only for loops, forks, joins, or irreducible control flow.

### 6. Select and populate standard profiles

Assess every profile in [references/profile-contracts.md](references/profile-contracts.md). Enable only applicable profiles and extract their elements from source, contracts, tests, configuration, deployment descriptors, and operational artifacts. Keep authoritative external specifications referenced instead of copying them wholesale.

Populate `modelAssessment.profileCoverage` for every standard profile. Use `UNKNOWN` when evidence is missing, `NOT_APPLICABLE` when the concern truly does not occur, and `DEFERRED` only with a matching source-backed `unmodeledContent` item.

### 7. Add supporting behavior flow

Group operations only when they participate in the same state-transition goal or preserve an essential state/data binding. A `BusinessBehavior` may:

- start from one trigger operation but span multiple operations;
- cross multiple services through referenced interactions;
- affect one or more aggregates;
- contain main, alternative, failure, and recovery scenarios;
- end in success, accepted/asynchronous, partial-failure, business-failure, or compensated outcomes.

For every behavior, state the goal, trigger, initial aggregate states, ordered transition paths, terminal outcomes, evidence, and confidence. Add preconditions, bindings, and scenario detail after the state chain.

### 8. Extract concrete business failures

Include only source-backed, business-specific rejection or degraded outcomes. Record the failing operation/node, concrete source discriminator, violated prerequisite/invariant, externally observable result, residual state, and evidence.

Exclude generic authentication failures, request deserialization/binding errors, network outages, framework exceptions, and vague “invalid input” branches unless the project gives them explicit domain meaning. Deduplicate failures by source discriminator plus business condition, not by HTTP status.

### 9. Audit DSL coverage

Compare source facts against every profile and residual concern in [references/current-dsl-gaps.md](references/current-dsl-gaps.md). Assign every standard profile exactly one coverage status:

- `ENABLED` — applicable facts are modeled in the standard profile;
- `NOT_APPLICABLE` — the concern does not occur in scope;
- `UNKNOWN` — available evidence cannot decide applicability or semantics;
- `DEFERRED` — facts exist but were not modeled in this run and are preserved as gaps.

Use `REPRESENTED`, `PARTIAL`, `NOT_REPRESENTED`, `NOT_APPLICABLE`, and `UNKNOWN` for individual concerns. Never report a concept as unmodeled when a standard profile can represent it. Never hide residual facts in `note`, overloaded node kinds, or invented aggregates; put them in `modelAssessment.unmodeledContent` and propose a bounded extension or evidence action.

### 10. Compile, render, validate, and report

Compile and render without manually duplicating the two forms:

```bash
python3 scripts/compile_readable_dsl.py /path/to/business-behavior --output /path/to/generated/full.dsl.yaml
python3 scripts/render_readable_dsl.py /path/to/business-behavior --output /path/to/generated/business-behavior.md
python3 scripts/validate_dsl.py /path/to/generated/full.dsl.yaml
```

Fix all errors. Preserve warnings that reflect genuine uncertainty and copy them into `business-behavior-validation.md`. Manually verify that:

- references resolve and IDs are unique;
- every analyzed/evidence path is `src` or a descendant of `src/`;
- every BusinessBehavior contains at least one completed aggregate transition;
- every state-chain path matches the order of its scenario `STATE_CHANGE` nodes;
- every state-chain path references one terminal outcome;
- every flow edge points to nodes in the same scenario;
- required nodes are reachable from the scenario entry;
- cross-service calls reference declared interactions;
- state changes reference declared aggregates and states;
- outputs used later have explicit bindings;
- every behavior has a concrete outcome and evidence;
- every enabled profile has its aspect section and `ENABLED` assessment;
- every profile reference resolves to a core or profile element;
- deferred profiles have concrete `unmodeledContent` items;
- `modelAssessment` exists even when no gaps were found;
- unsupported expected capabilities are listed, not fabricated.

## Granularity Rules

- Prefer domain state-change goals over controller or class boundaries.
- Keep a behavior atomic when one state-changing operation has its own independently testable result.
- Compose operations only when the business result requires the sequence or a shared identity/state binding makes the steps inseparable.
- Keep optional read-back and diagnostics outside the required path.
- Allow an existing-state shortcut only when it preserves the same IDs, relationships, status, and invariants.
- Filter logging, temporary assignments, mapping boilerplate, framework interception, and exception wrapping.
- Preserve validation, decisions, domain calculations, state mutation, event/task creation, remote business calls, compensation, and externally visible transformations.

## Coverage-Ready Modeling

Make the model usable by later test-generation and coverage-evaluation work:

- distinguish “operation attempted” from “required workflow completed”;
- distinguish application logic reached from context-valid success;
- identify fixtures, caller/actor assumptions, exact request values, returned-ID reuse, stubs, and business assertions;
- preserve concrete failure discriminators and residual state;
- do not claim coverage merely because a route was invoked or a line executed.

The core behavior model does not itself prove test coverage. Enable `test-coverage` and create explicit fixtures, stubs, test cases, coverage claims, and report references whenever coverage artifacts are in scope.

## Reference Loading Guide

- Always read [references/readable-dsl.md](references/readable-dsl.md) before authoring output.
- Always read [references/dsl-contract.md](references/dsl-contract.md) before emitting DSL.
- Always read [references/profile-contracts.md](references/profile-contracts.md) before selecting profiles or emitting `aspects`.
- Always read [references/current-dsl-gaps.md](references/current-dsl-gaps.md) before finalizing `modelAssessment`.
- Read [references/source-mapping.md](references/source-mapping.md) while tracing source elements.
- Read [references/readable-example/behaviors/B53-journal-incoming.yaml](references/readable-example/behaviors/B53-journal-incoming.yaml) for the preferred human-facing form.
- Read [references/example.dsl.yaml](references/example.dsl.yaml) only when compiled canonical field usage is unclear.

## Completion Standard

Finish only when the readable bundle is the primary handoff, the rendered report is understandable without opening canonical YAML, the compiled DSL validates, every BusinessBehavior is anchored by a state-transition chain, every source/evidence path stays below `src/`, and unresolved source ambiguities remain visible.
