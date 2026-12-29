# Source-to-DSL Mapping Guide

Use this guide to recover semantics in a repeatable order. Adapt search patterns to the repository language and framework; preserve the concepts even when annotations or naming conventions differ.

## Contents

- Inventory repositories and boundaries.
- Map services, operations, contracts, aggregates, interactions, and behaviors.
- Preserve scenario graphs, bindings, and concrete failures.
- Use tests and coverage evidence correctly.
- Select and populate standard DSL 2.0 profiles.
- Handle disagreement, absence, and confidence.

## 1. Inventory Before Interpretation

Start with a map of `src/` only:

- application/bootstrap files below `src/`;
- inbound adapters;
- outbound clients and message producers;
- domain/application services;
- persistence adapters and migrations;
- tests and fixtures;
- contracts and generated clients;
- configuration below `src/` that changes business branches.

Set the analysis root to `src`. Do not inspect root build files, root documentation, previous DSL/behavior outputs, coverage artifacts outside `src`, or sibling repositories. Tests, fixtures, resources, migrations, and contracts are eligible only when they are descendants of `src/`.

Useful initial searches include:

```bash
rg --files src
rg -n "RestController|Controller|RequestMapping|GetMapping|PostMapping|PutMapping|PatchMapping|DeleteMapping" src
rg -n "KafkaListener|RabbitListener|EventListener|Scheduled|GrpcService|MutationMapping|QueryMapping" src
rg -n "Repository|Entity|Table|Document|Aggregate|State|Status" src
rg -n "WebClient|RestTemplate|FeignClient|HttpClient|KafkaTemplate|publish|send|enqueue|createTask" src
rg -n "throw |require\(|check\(|validate|forbidden|not found|conflict|invalid" src
```

Do not assume a keyword proves a semantic role. Confirm it by tracing the call and data flow.

## 2. Map Deployable Boundaries to `Service`

Create an owned `Service` only when files below `src/` expose an application/bootstrap or independently invocable runtime boundary. Do not read build modules or deployment descriptors outside `src/` to refine the boundary.

Create an external `Service` when owned source calls a named remote system. If the target implementation is in another analyzed repository, model both as owned and resolve the interaction. If only a generated client or URL/topic is known, keep the remote service external.

Do not equate every package, controller, library module, database, or cache with a `Service`.

## 3. Map Entrypoints to `Operation`

Map independently invocable boundaries:

| Source element | Operation kind | Required details |
|---|---|---|
| HTTP controller/action | `HTTP` | method, combined class+method route, handler symbol |
| GraphQL query/mutation/subscription | `GRAPHQL` | field name, resolver symbol |
| gRPC/service method | `RPC` | service and method signature |
| message listener/consumer | `EVENT_CONSUMER` | topic/queue, message contract, handler |
| explicit producer capability | `EVENT_PRODUCER` | topic/queue, event contract |
| cron/scheduled entry | `SCHEDULED_JOB` | schedule and job symbol |
| external task handler | `TASK_HANDLER` | task type/queue and handler |
| CLI/application command | `CLI` | command and handler |

For Java/Kotlin Spring projects:

- combine class-level and method-level mapping annotations;
- distinguish `@RequestBody`, `@PathVariable`, `@RequestParam`, headers, and caller/security context;
- treat `@KafkaListener`, `@Scheduled`, GraphQL annotations, and task workers as entrypoints too;
- resolve interface annotations and generated controller interfaces before concluding a route is absent;
- preserve the actual handler symbol even when the public operation receives a domain-friendly name.

Trace each handler to the first application/domain service and through enough calls to identify:

- required state;
- business validation and decisions;
- domain state changes;
- returned data or accepted asynchronous work;
- remote calls, events, and tasks;
- concrete business failure branches.

Do not model logging, metrics, mapping-only calls, framework filters, exception wrapping, or ordinary transaction plumbing as operations or flow nodes.

## 4. Build a Function Inventory Before Grouping Behaviors

When no reliable inventory exists, write `function-inventory.md` with one section per independently testable operation meaning:

```markdown
### Function: <domain-oriented name>

Core operation(s):
- `<exact method/route/topic/signature>`

Preconditions:
- <realizable state and identity relationships>

Successful execution:
- Invocation: <exact request/event/task>
- Result: <business outcome>
- Bindings: <returned or supplied value reused later>

Concrete business failures:
- Condition: <specific state/input>
- Source discriminator: <symbol + branch/exception/result>
- Observable result: <response/event/residual state>

Evidence:
- `<path> — <symbol/test>`
```

Use exact function names consistently when an existing inventory is authoritative. If one endpoint has two independent meanings (for example create-or-return-existing), use separate function meanings but one `Operation`, and distinguish outcomes/conditions in behaviors.

## 5. Map Contracts Without Duplicating Schema Systems

Create `ContractType` entries from API/message definitions or source request/response types. Preserve:

- the authoritative schema/type reference;
- discriminator-backed variants;
- fields that carry identities between nodes;
- fields that select a business branch;
- fields constrained by an invariant;
- fields needed for an observable outcome or failure.

Do not copy all DTO fields merely because they exist. Enable `contract-evolution` for wire-format validation, compatibility, serialization, pagination, streaming, multipart, or binary semantics. Keep the authoritative schema external and report only unresolved drift or semantics that remain outside that profile.

## 6. Map Persistence and Domain Logic to `Aggregate`

Use these signals together:

- stable IDs reused across operations;
- lifecycle/status enums;
- transactions that update a coherent consistency boundary;
- invariants enforced by a domain/application service;
- child entities that cannot be meaningfully changed outside a parent;
- tests organized around a domain root.

Map repository/entity calls as evidence, not automatically as aggregates. A table may be a projection, audit row, join table, outbox record, or infrastructure detail.

Extract a state transition only when source reveals a meaningful before/after relation. For each transition capture:

- source state and destination state;
- triggering operation or event;
- guard/invariant;
- business effect;
- side effects and relevant residual state;
- evidence.

If state is implicit in combinations of fields, describe the derived state and cite the predicate. Mark confidence lower than for an explicit enum/state machine unless tests confirm it.

## 7. Map Validation and Decisions

Classify a guard by its semantic effect:

- Stable cross-operation rule → `Invariant`.
- Scenario-specific choice → `DECISION` node and conditional edges.
- Business prerequisite check → `VALIDATE` node or precondition.
- Request syntax/type validation → contract detail or gap; normally not a business failure.
- Access/policy check → short operation fact plus security gap unless a security extension is in use.

A `VALIDATE` node must state what domain condition is tested. Do not emit generic nodes named “validate request.” Merge repeated low-level checks only when the merged condition retains every distinct business failure discriminator.

## 8. Map Calls, Events, and Tasks to `Interaction`

Recognize outbound boundaries through clients, SDKs, message templates, event buses, task services, workflow engines, callbacks, and webhooks.

For every interaction determine:

1. caller service;
2. known or external callee service;
3. target operation or target hint;
4. sync/event/task/callback mode;
5. transport and contracts;
6. correlation/identity propagation;
7. success and remote-business-failure mapping;
8. evidenced retry, timeout, idempotency, ordering, delivery, and consistency semantics.

The presence of a retry library is not evidence that a specific call retries. The presence of a Kafka topic is not evidence of exactly-once processing. Record only configuration and code paths that apply to the interaction.

When a remote response changes a local decision, model both the `Interaction` and the downstream `DECISION` or `STATE_CHANGE`; the interaction alone does not describe the business effect.

## 9. Synthesize `BusinessBehavior`

Use a domain goal plus its aggregate state-transition chain as the grouping criterion. A useful behavior answers:

- What business result is the actor/system trying to achieve?
- Which operation/event starts it?
- Which services participate?
- Which aggregate identities must remain bound?
- What main path is required?
- Which alternative/failure/recovery paths are business-relevant?
- What observable terminal outcomes and residual states exist?

Require at least one source-backed transition in one path. Build the chain before the supporting call flow:

1. identify aggregate states before the trigger;
2. order completed transitions for the main path;
3. order completed transitions separately for alternative/failure/recovery paths;
4. bind each path to a terminal outcome and final aggregate states;
5. add reads, validations, decisions, and interactions as supporting scenario steps.

Keep a pure read, lookup, preview, formatting operation, or diagnostic endpoint in the Operation inventory. Do not create a BusinessBehavior unless the read participates in a state-changing chain by loading prerequisites, selecting a branch, verifying completion, or exposing asynchronous state.

### Keep atomic when

- one state-changing operation has an independent business result;
- the operation can be tested without completing another operation;
- composing it would hide separate outcomes or failure denominators;
- later steps are optional verification only.

### Compose when

- one indivisible business result requires several operations;
- a result from one operation is an essential input to another;
- the workflow is a source-backed state machine progression;
- a cross-service handoff is part of the same business commitment;
- partial success or compensation is meaningful only across the combined effects.

Do not group by controller class, URL prefix, package, or CRUD noun alone.

## 10. Build Scenarios as Graphs

Create a `MAIN` scenario for the normal required path. Add:

- `ALTERNATIVE` for another valid business path;
- `FAILURE` for a concrete business rejection/degraded result;
- `RECOVERY` for retry, resume, or compensation that is itself business-significant.

Use a node for a semantic step, not every call. Recommended mapping:

| Source meaning | Node kind |
|---|---|
| Invoke another owned operation | `INVOKE` |
| Call a remote service | `INVOKE` + `interactionRef` |
| Check a business prerequisite | `VALIDATE` |
| Branch on business data/state | `DECISION` |
| Perform domain calculation | `ACTION` |
| Persist a business state change | `STATE_CHANGE` |
| Produce an event | `PUBLISH_EVENT` |
| Receive/process an event | `CONSUME_EVENT` |
| Create durable deferred work | `CREATE_TASK` |
| Wait for time/external signal | `WAIT` |
| Business loop/batch over items | `LOOP` |
| Parallel business branches | `FORK` / `JOIN` |
| State a business-observable oracle | `ASSERT` |
| Return/terminate | `RETURN` |

Connect all required ordering and branches with edges. Do not rely on YAML list order. Use `when` for a condition and `ERROR` for exception/failure routing.

## 11. Preserve Data and Identity Bindings

Trace values that connect setup, core invocation, service calls, and outcomes:

- aggregate IDs returned by creation;
- person/customer/case identities;
- idempotency and correlation keys;
- version numbers or optimistic-lock tokens;
- event keys and task IDs;
- branch-selecting enum/value;
- request values asserted in an external stub;
- remote response fields used in local updates.

Write a behavior-level binding when values cross nodes or services. Keep purely local transformation details in node `action` or contract references.

## 12. Extract Concrete Business Failures

A failure is in scope when it is deliberately implemented and changes the business result. Require all of:

- failing operation or node;
- precise input/state condition;
- source-level discriminator (guard, exception type/message site, result branch, state predicate, or remote response mapping);
- violated prerequisite/invariant;
- observable result;
- residual/partial state when any effect already occurred;
- source evidence.

Examples usually in scope:

- aggregate does not exist when required;
- aggregate state blocks transition;
- domain uniqueness or overlap rule is violated;
- requested amount/date/relationship is invalid by business rule;
- downstream domain result causes a defined local rejection;
- a bulk operation records item-level successes and failures.

Examples normally out of scope:

- malformed JSON or generic type conversion;
- generic 401/403 unrelated to the behavior's domain meaning;
- database/network outage;
- framework-generated 404 with no domain semantics;
- generic exception propagation without a defined business outcome.

Do not create one failure per endpoint when several endpoints reach the same source discriminator under the same condition. Conversely, do not merge distinct discriminators merely because they share an HTTP status.

## 13. Use Tests as Evidence, Not as the Definition of Behavior

Tests can confirm:

- caller/role and context;
- fixture state and identity relationships;
- exact request values and bindings;
- client stubs and remote responses;
- business assertions and residual state;
- concrete failure branches.

Existing test coverage does not determine whether a behavior exists. Uncovered source-backed behavior remains in the DSL. A passing request does not prove the whole scenario unless required nodes and outcomes are asserted.

When coverage artifacts exist, distinguish:

- operation attempted;
- application logic reached;
- context-valid successful execution;
- required business path completed;
- outcome asserted;
- concrete failure discriminator exercised.

Put this evidence in a companion coverage report or extension; the core DSL currently lacks a complete test-coverage model.

## 14. Select and Populate Standard Profiles

Read [profile-contracts.md](profile-contracts.md) and inspect only source signals found below `src/` before declaring a profile `NOT_APPLICABLE`:

| Profile | Typical evidence sources |
|---|---|
| `security` | security annotations/configuration, filters, access services, caller context, role/tenant tests |
| `contract-evolution` | versioned schemas, generated clients, media types, compatibility tests, deprecation annotations |
| `consistency` | transaction annotations, unit-of-work code, version fields, locks, unique constraints, conflict tests |
| `saga` | workflow definitions, outbox/inbox state, compensating methods/events, durable checkpoints |
| `temporal` | injected clocks, schedules, expiry fields, deadline calculations, business-calendar services |
| `messaging` | listener/producer configuration, topic definitions, consumer groups, ack/replay/dead-letter logic |
| `resilience` | client configuration, retry/circuit/rate-limit libraries, fallback handlers, degraded-mode tests |
| `deployment` | deployment/runtime resources only when stored below `src/`; otherwise leave unassessed |
| `configuration` | application configuration, typed config classes, dynamic config clients, feature flags, variant tests |
| `human-workflow` | task/assignment/approval services, role queues, escalation schedules, audit requirements |
| `data-governance` | data annotations/catalogs, retention jobs, masking/encryption, privacy policy, data transfers |
| `observability` | metric definitions, tracing setup, structured audit events, SLO/alert configuration |
| `test-coverage` | tests, fixtures, stubs, reports, JaCoCo, explicit test-to-requirement mappings |
| `rules` | rule engines, decision tables, version/effective-date fields, reusable validators/calculators |
| `behavior-composition` | shared workflow functions, orchestration calls, behavior dependencies, pre/postcondition reuse |
| `batch` | chunk/item readers, checkpoints, per-item results, backfill/admin jobs, partial-success tests |
| `errors` | domain error classes/codes, exception mapping, problem details, RPC/event error translation |
| `projections` | read-model builders, event projectors, caches, refresh/reconciliation jobs, lag tests |
| `evolution` | previous DSL, aliases, migrations, deprecated routes/events, review/approval records |
| `quality` | performance tests, SLOs, compliance controls, availability/cost/accessibility requirements |
| `custom-entrypoints` | database triggers, serverless triggers, filesystem/device/email/SMS/library entrypoints |

For each applicable profile:

1. Declare the profile and mapped `aspects` section.
2. Extract only source-backed elements and use stable IDs.
3. Link profile elements to the same core services, operations, interactions, behaviors, nodes, outcomes, aggregates, contracts, and evidence.
4. Reconcile cross-profile semantics, especially actor context in tests, retry with idempotency, replay with deduplication, saga compensation with residual state, and deployment environments with configuration variants.
5. Add an `ENABLED` profile-coverage entry.

Use `UNKNOWN`, not `NOT_APPLICABLE`, when relevant artifacts were unavailable. Use `DEFERRED` only when source facts were observed but the extraction scope excluded them, and create matching `unmodeledContent` items.

## 15. Handle Disagreement and Absence

When contracts/resources below `src/` disagree with executable source, model executable source behavior and record the drift as a gap. Do not use documentation outside `src/` to create expected capabilities. When an expectation inside `src/` is not implemented after searching relevant entrypoints and services, add `unsupportedExpectedCapabilities`; do not fabricate it as an operation or behavior.

When source contains an important concept that cannot be represented without overloading an existing field, add `unmodeledContent`. Do not solve a schema limitation with vague prose inside `note`.

## 16. Confidence Calibration

- `HIGH`: direct source plus compatible contract/test evidence, with flow and state unambiguous.
- `MEDIUM`: direct source supports the claim but target boundary, state meaning, or branch intent needs interpretation.
- `LOW`: the claim depends materially on naming/docs/incomplete source or unresolved cross-service behavior.

Assign behavior confidence from the weakest essential part of the behavior. A well-known trigger does not make an unknown remote outcome high-confidence.
