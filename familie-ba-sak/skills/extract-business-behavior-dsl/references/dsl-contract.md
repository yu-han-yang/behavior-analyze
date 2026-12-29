# Business Behavior DSL Contract

Use this document as the canonical generated contract for DSL version `2.0`. Author the human-facing model with [readable-dsl.md](readable-dsl.md), then compile it. The validator enforces the structural subset that can be checked deterministically; these semantic rules remain mandatory even when they are not machine-checkable. Read [profile-contracts.md](profile-contracts.md) for standard optional profiles.

## Contents

- Conceptual model and top-level shape
- Profiles, scope, services, operations, and contracts
- Aggregates, interactions, and business behaviors
- Scenario graphs, outcomes, and evidence
- Profile coverage, residual gaps, and cross-element invariants

## Conceptual Model

The model has six connected views:

1. **Service and contract view** — `Service` provides `Operation`; `Operation` consumes or produces `ContractType`.
2. **Domain state view** — `Aggregate` owns business identity, lifecycle states, `Invariant`, and `StateTransition`.
3. **Behavior view** — `BusinessBehavior` defines a goal, scopes services/aggregates, contains `Scenario` flow graphs, and declares `Outcome`.
4. **Interaction view** — `Interaction` connects a caller service to a callee service/operation and describes observable cross-boundary semantics.
5. **Evidence and assessment view** — every material claim cites `Evidence`; `modelAssessment` states what the core DSL preserves or loses.
6. **Profile view** — enabled profiles add actors, policies, contract evolution, transactions, sagas, time, messaging, resilience, deployment, configuration, human work, governance, observability, testing, rules, composition, batch, errors, projections, evolution, quality, and custom entrypoints.

The central distinction is:

- `Operation`: an independently invocable technical capability.
- `BusinessBehavior`: a domain goal defined primarily by one or more aggregate state-transition chains; it may use several operations and services.
- `Scenario`: one main, alternative, failure, or recovery path through a behavior.
- `FlowNode`/`FlowEdge`: executable ordering and branching inside a scenario.
- `Outcome`: the externally meaningful terminal result, including residual domain state.

## Top-Level Shape

Emit keys in this order for readability:

```yaml
dslVersion: "2.0"
profiles: [core]
model: {}
analysisScope: {}
services: []
contracts: []
aggregates: []
interactions: []
behaviors: []
evidence: []
aspects: {}
modelAssessment: {}
```

All IDs are case-sensitive and stable. IDs declared by standard profiles must be globally unique and must not collide with core IDs. Use lowercase dot-separated IDs where practical. References must use IDs, never display names.

## `profiles` and `aspects`

Always include `core`. Add a standard profile only when its source-backed semantics occur in the analyzed scope. Every enabled profile requires its mapped `aspects` section; every aspect section requires its profile declaration. Follow the fixed names, collections, required fields, and cross-profile invariants in [profile-contracts.md](profile-contracts.md).

Do not enable all profiles mechanically. Record every standard profile under `modelAssessment.profileCoverage` as `ENABLED`, `NOT_APPLICABLE`, `UNKNOWN`, or `DEFERRED`. Use `DEFERRED` only when a source-backed fact is also preserved under `unmodeledContent`.

## `model`

Required fields:

- `id`: stable model ID.
- `name`: human-readable project/system name.

Optional fields: `description`, `domain`, `language`.

## `analysisScope`

Required fields:

- `repositories`: analyzed repository names or absolute/remote identifiers.
- `includedPaths`: roots included in analysis.
- `excludedPaths`: explicit exclusions; use `[]` if none.
- `entrypointKinds`: discovered kinds such as `HTTP`, `GRAPHQL`, `RPC`, `EVENT_CONSUMER`, `SCHEDULED_JOB`, or `CLI`.
- `inputs`: artifacts actually examined.
- `missingInputs`: expected but unavailable artifacts.

Recommended fields: `revision`, `generatedAt`, `languages`, `frameworks`, `assumptions`.

Do not put a changing timestamp in a model that is expected to produce stable diffs unless requested.

For this Skill, every included path must be `src` or a descendant of `src/`. Files outside `src/` are intentionally out of analysis scope and are not listed as missing inputs.

## `services`

Each service requires:

```yaml
- id: svc.ba-sak
  name: familie-ba-sak
  kind: OWNED                 # OWNED | EXTERNAL
  domain: child-benefit
  operations: []
  evidenceRefs: [ev.module.ba-sak]
```

Use `EXTERNAL` for an observed remote boundary whose implementation is not part of the analyzed source. Do not invent its internal aggregates or behavior.

### `Operation`

Each operation requires `id`, `name`, `kind`, and `evidenceRefs`.

Allowed `kind` values:

- `HTTP`
- `GRAPHQL`
- `RPC`
- `EVENT_CONSUMER`
- `EVENT_PRODUCER`
- `SCHEDULED_JOB`
- `TASK_HANDLER`
- `CLI`
- `INTERNAL`
- `CUSTOM`

Use `INTERNAL` only for an explicitly requested, independently invocable application capability. Do not enumerate ordinary private methods.
Use `CUSTOM` only with `customOperationKindRef` pointing to the `custom-entrypoints` profile.

Describe the boundary under `entrypoint` using only applicable fields:

```yaml
entrypoint:
  protocol: HTTP
  method: POST
  path: /api/journalposter/{journalpostId}
  signature: JournalpostController.journalfør(...)
  channel: optional-topic-or-queue
  schedule: optional-cron-or-description
```

Optional operation fields:

- `requestContractRef`
- `responseContractRefs`
- `errorContractRefs`
- `idempotency`
- `authorization`
- `summary`
- `actorRefs`, `policyRefs`, `tenantRefs`
- `configurationKeyRefs`, `featureFlagRefs`
- `transactionScopeRef`, `resiliencePolicyRefs`
- `qualityRequirementRefs`, `errorRefs`, `projectionRefs`

When authorization semantics are important, enable the `security` profile and use structured actor/policy references. Keep `authorization` only as a short display summary.

## `contracts`

Each contract requires `id`, `name`, `kind`, and `evidenceRefs`.

Allowed `kind` values: `REQUEST`, `RESPONSE`, `EVENT`, `COMMAND`, `ERROR`, `SCALAR`, `FILE`, `STREAM`.

Optional fields:

- `mediaType`
- `schemaRef`: source schema/type name.
- `fields`: only business-relevant fields and constraints.
- `variants`: discriminator-backed alternatives.
- `compatibility`: short observed compatibility summary.

The core DSL is not a replacement for OpenAPI, JSON Schema, protobuf, or AsyncAPI. Reference the authoritative schema rather than copying every field. Put field-level semantics needed for bindings, invariants, failure discrimination, or test setup into `fields`. Enable `contract-evolution` for versions, serialization rules, compatibility policy, pagination, streaming, multipart, or binary semantics.

## `aggregates`

Each aggregate requires `id`, `name`, `identityFields`, `states`, `invariants`, `transitions`, and `evidenceRefs`.

```yaml
- id: agg.journal-post
  name: JournalPost
  identityFields: [journalpostId]
  states: [RECEIVED, JOURNALED, UPDATED]
  invariants:
    - id: inv.journal-post.valid-target
      statement: A journal post must resolve to a valid case or treatment context.
      evidenceRefs: [ev.service.journal]
  transitions:
    - id: tr.journal-post.update
      from: RECEIVED
      to: UPDATED
      triggerOperationRef: op.ba.journal-incoming
      effect: Persist the resolved linkage and journal metadata.
      evidenceRefs: [ev.service.journal]
  evidenceRefs: [ev.entity.journal]
```

Rules:

- Use a business aggregate, not every entity/table.
- Use `ANY` only when the implementation truly accepts several source states and evidence cannot refine them.
- Use `SAME` for a self-transition with a business-visible side effect.
- Use `from: null` only for creation and `to: null` only for deletion/terminal removal.
- State names must be meaningful to the domain; do not use method names.
- An invariant must be stable across operations. Put one-off branch conditions on a scenario edge or failure outcome.

## `interactions`

Each interaction requires:

- `id`, `name`
- `callerServiceRef`, `calleeServiceRef`
- `mode`: `SYNC`, `EVENT`, `TASK`, or `CALLBACK`
- `transport`
- `evidenceRefs`

Use `targetOperationRef` when the target operation is known. Otherwise provide `targetHint` and create an `UNKNOWN` or `NOT_REPRESENTED` assessment item.

Optional fields:

```yaml
requestContractRef: contract.journal.get.request
responseContractRefs: [contract.journal.get.response]
correlation:
  key: journalpostId
  propagation: request path to remote lookup
reliability:
  timeoutMs: 2000
  retries: 2
  idempotencyKey: journalpostId
  delivery: AT_LEAST_ONCE
  ordering: PER_KEY
  fallback: NONE
consistency:
  kind: EVENTUAL
  completionSignal: task completed event
failureMapping:
  remoteNotFound: BUSINESS_FAILURE
```

Omit unknown fields instead of guessing defaults. Reliability and consistency details are source claims and need evidence.

## `behaviors`

Each behavior requires:

- `id`, `name`, `goal`
- `trigger`
- `serviceScope`
- `aggregateScope`
- `stateChain`
- `scenarios`
- `outcomes`
- `evidenceRefs`
- `confidence`: `HIGH`, `MEDIUM`, or `LOW`

Optional fields: `preconditions`, `bindings`, `invariantRefs`, `tags`, `notes`, `actorRefs`, `policyRefs`, `tenantRefs`, `configurationVariantRefs`, `transactionScopeRefs`, `sagaRefs`, `temporalRuleRefs`, `qualityRequirementRefs`, and `testCaseRefs`.

A BusinessBehavior requires at least one source-backed aggregate transition in one state path. Keep operations that only read or format data in the Operation catalog unless they observe, select, or verify a state-changing path. Never invent `READ`, `FETCHED`, or similar pseudo-states.

### Trigger

Use one trigger kind: `OPERATION`, `EVENT`, `SCHEDULE`, `MANUAL`, or `STATE_CHANGE`.

```yaml
trigger:
  kind: OPERATION
  operationRef: op.ba.journal-incoming
```

The referenced trigger must be the externally meaningful start, not merely the first internal method traced.

### Scope

`serviceScope` names all services that participate directly in the modeled behavior. `aggregateScope` names every aggregate whose state is read as a prerequisite, mutated, or returned as a business outcome. Do not add every aggregate reached by incidental logging or metrics.

### State-transition chain

Make `stateChain` the primary behavior structure:

```yaml
stateChain:
  initial:
    agg.journal-post: RECEIVED
    agg.task: OPEN
  paths:
    - scenarioRef: main
      transitionRefs:
        - tr.journal-post.update
        - tr.task.complete
      outcomeRef: outcome.journal-incoming.success
    - scenarioRef: task-completion-fails
      transitionRefs:
        - tr.journal-post.update
      outcomeRef: outcome.journal-incoming.partial
```

Rules:

- `initial` maps aggregate references to declared states before the trigger.
- Every aggregate in `initial` belongs to `aggregateScope`.
- Each path references exactly one scenario and one outcome.
- `transitionRefs` follow execution order and must match the scenario's `STATE_CHANGE` nodes.
- At least one path contains at least one transition.
- The referenced outcome declares the path's final aggregate states.
- A partial-failure path lists only transitions that actually completed.

Read the behavior in this order: goal, initial state, transition paths, outcomes, and then supporting scenario details.

### Preconditions

Write test-realizable domain state:

```yaml
preconditions:
  - id: pre.case.exists
    statement: A case exists and the journal post can be associated with it.
    setupOperationRefs: [op.ba.case.find]
    directFixtureAllowed: true
    evidenceRefs: [ev.service.journal]
```

If direct fixture setup is allowed, state the identity relationships and statuses that must be preserved. Never replace a business action with fixture setup when that action is the behavior under test.

### Bindings

Bindings make values and identities flow across operations/services:

```yaml
bindings:
  - id: binding.journal-incoming.journalpost-id
    from: trigger.request.journalpostId
    to: node.fetch.request.journalpostId
    meaning: The same journal post identity is used for lookup and update.
    evidenceRefs: [ev.controller.journal]
```

Every binding requires a globally stable `id`, `from`, `to`, `meaning`, and `evidenceRefs`. Use exact parameter/field names where they are stable. A later node must not consume a generated ID without an explicit binding from its source. Composition-profile links may reference binding IDs.

### Scenario and flow graph

Each scenario requires `id`, `name`, `type`, `entryNode`, `nodes`, and `edges`.

Scenarios explain the calls, observations, validations, decisions, and error routing that support a state path. They are secondary to `stateChain`, not the primary business definition. Generate explicit edges in canonical DSL, but omit them from readable linear chains.

Allowed scenario types: `MAIN`, `ALTERNATIVE`, `FAILURE`, `RECOVERY`.

Allowed node kinds:

- `INVOKE`
- `ACTION`
- `VALIDATE`
- `DECISION`
- `STATE_CHANGE`
- `ASSERT`
- `PUBLISH_EVENT`
- `CONSUME_EVENT`
- `CREATE_TASK`
- `WAIT`
- `LOOP`
- `FORK`
- `JOIN`
- `CALL_BEHAVIOR`
- `HUMAN_TASK`
- `APPLY_RULE`
- `CHECKPOINT`
- `COMPENSATE`
- `RETURN`

Every node requires `id`, `kind`, and `evidenceRefs`. Add only the fields appropriate to its semantics:

- `operationRef` for a provided operation.
- `interactionRef` for a cross-service boundary.
- `aggregateRef` for a state-bearing action.
- `transitionRef` for a declared aggregate transition.
- `behaviorRef` for a `CALL_BEHAVIOR` reusable behavior invocation.
- `humanTaskRef` for a `HUMAN_TASK` definition.
- `ruleRef` or `decisionTableRef` for `APPLY_RULE`.
- `checkpointRef` for a durable saga or batch checkpoint.
- `compensationForNodeRef` and an action/interaction reference for `COMPENSATE`.
- `condition` for a decision or validation.
- `action` for a domain calculation/transformation that does not fit another typed node.
- `effects` for visible state/output effects.
- `assertions` for observable expectations.
- `semanticRole` for an open domain tag; never use it to evade a missing core concept.

Each edge requires `from` and `to`. Optional fields are `kind` (`SEQUENCE`, `BRANCH`, `ERROR`, `LOOP`, `FORK`, `JOIN`) and `when`. Edges may reference nodes only in their own scenario.

The `entryNode` must reach every required node. Isolated nodes are invalid. A decision with multiple outgoing edges should give each branch a `when` condition. A scenario may end at more than one terminal node when outcomes distinguish the terminals.

Use qualified references from profiles when targeting local flow elements: `<behaviorId>/<scenarioId>` for a scenario and `<behaviorId>/<scenarioId>/<nodeId>` for a node. Keep short node IDs only inside their owning scenario and its edges.

### Outcomes

Each outcome requires `id`, `kind`, `scenarioRefs`, `result`, `observable`, and `evidenceRefs`.

Allowed kinds:

- `SUCCESS`: synchronous business goal achieved.
- `ACCEPTED`: work durably accepted for later processing; not equivalent to completion.
- `PARTIAL_FAILURE`: part of a multi-effect goal succeeded and part failed.
- `BUSINESS_FAILURE`: a source-backed domain rejection or negative result.
- `COMPENSATED`: failure occurred and an explicit compensation restored or changed state.

Recommended fields:

- `httpStatus`, `eventRef`, or returned contract reference;
- `aggregateStates` as `aggregateRef: STATE` entries;
- `residualState` for partial/failure outcomes;
- `failure` with `failingNodeRef`, `sourceDiscriminator`, `violatedRule`, and `condition`.

Do not use `SUCCESS` for a queued task unless the stated goal is only “queue the work.” Use `ACCEPTED` when completion is external or delayed.

## `evidence`

Each evidence item requires:

- `id`
- `kind`: `SOURCE`, `CONTRACT`, `TEST`, `MIGRATION`, `CONFIG`, `DOC`, or `COVERAGE`
- `location`
- `origin`: `EXTRACTED`, `INFERRED`, or `MANUAL`
- `claim`
- `confidence`: `HIGH`, `MEDIUM`, or `LOW`
- `reviewStatus`: `UNREVIEWED`, `CONFIRMED`, or `REJECTED`

`location` requires `path` and may include `symbol`, `line`, `testName`, `contractPointer`, or `revision`. Prefer symbol/test names over fragile line ranges.

One evidence item should make one coherent claim. Reuse it wherever that claim supports the model; do not create duplicate evidence records for every reference.

## `modelAssessment`

Always include:

```yaml
modelAssessment:
  profileCoverage: []
  concerns: []
  unmodeledContent: []
  unsupportedExpectedCapabilities: []
  unresolvedQuestions: []
```

### Profile coverage

Create one entry for every standard profile from [profile-contracts.md](profile-contracts.md):

```yaml
- profile: security
  status: ENABLED
  reason: Operations enforce role- and tenant-dependent access rules.
  evidenceRefs: [ev.access.service]
```

Allowed statuses are `ENABLED`, `NOT_APPLICABLE`, `UNKNOWN`, and `DEFERRED`. An `ENABLED` entry must appear in top-level `profiles`; a top-level enabled profile must have a matching `ENABLED` entry. `NOT_APPLICABLE` may use an empty evidence list; `UNKNOWN` must name the missing evidence in its reason.

### Concerns

Every applicable concern from the gap catalog requires:

- `id`
- `category`
- `status`: `REPRESENTED`, `PARTIAL`, `NOT_REPRESENTED`, `NOT_APPLICABLE`, or `UNKNOWN`
- `summary`
- `evidenceRefs` (may be empty only for `NOT_APPLICABLE` or missing-input uncertainty)

### Unmodeled content

Create one item for every source-backed `PARTIAL` or `NOT_REPRESENTED` fact:

```yaml
- id: gap.vendor-risk-explanation
  category: custom-risk-semantics
  observedFact: A vendor engine returns a proprietary confidence distribution and explanation graph.
  reason: No standard profile preserves the vendor-specific graph semantics without loss.
  impact: Generated tests can assert the decision but not explanation-graph equivalence.
  recommendedAction: Add a bounded x-vendor-risk extension linked to the APPLY_RULE node.
  proposedExtension: x-vendor-risk
  priority: HIGH
  evidenceRefs: [ev.risk.client]
```

Allowed priorities: `HIGH`, `MEDIUM`, `LOW`.

### Unsupported expected capabilities

Use this list for behavior requested by contracts/docs/users but not found in implementation. It is different from unmodeled content: the former may not exist; the latter exists but the DSL cannot preserve it.

Each item should state `id`, `expectation`, `expectationSource`, `searchPerformed`, and `conclusion`.

### Unresolved questions

Record ambiguities that materially affect modeling and cannot be resolved from available artifacts. Include the decision that would change and the evidence needed.

## Cross-Element Invariants

Apply all of these rules:

1. A referenced element must exist or the containing fact must be recorded as unresolved.
2. An owned operation belongs to exactly one service.
3. A cross-service flow node references an `Interaction`, not only a target operation.
4. A state-change node references an aggregate and preferably a declared transition.
5. Every behavior outcome references at least one scenario.
6. Every business failure has a concrete discriminator and condition.
7. Every material claim has evidence.
8. Confidence reflects the weakest evidence needed for the claim, not the average evidence quality.
9. `note`, `summary`, and `semanticRole` cannot replace structured fields already defined here.
10. Facts that do not fit are reported under `modelAssessment`, never silently discarded.
11. A standard-profile concept is modeled in its profile, not reported as an unmodeled core gap.
12. Every enabled profile has an aspect section and an `ENABLED` profile-coverage entry.
13. Profile references resolve to core or standard-profile IDs and preserve evidence.
14. Security/test actor context, messaging/idempotency, saga/compensation, and deployment/configuration relationships remain consistent across profiles.
