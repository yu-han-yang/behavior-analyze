# Source Fact Card V2 design

## Status and boundary

Source Fact Card V2 is a typed calibration model between source analysis and Ground Truth 2.4 assembly. It replaces the V1 card's prose-heavy `callPaths`, `effects`, and assembly hints with an execution graph plus referentially checked state, boundary, transaction, loop, and scenario records.

Passing V2 validation proves that the submitted calibration model is internally coherent and source-locatable. It does **not** prove census closure, does not create a Ground Truth batch, and does not authorize V8 generation. The next possible artifact is `calibration-v2`, which must receive a new independent source review.

V1 format, validator, and calibration remain an immutable failure baseline.

## Core model

`operationRoots` contains only independently triggered framework entries: HTTP, event consumer, task `doTask`, task `onCompletion`, or scheduler. A task completion is a separate operation with an explicit predecessor, activation condition, successful-commit requirement, and retry relationship. It is never silently folded into `doTask` or assumed to share its transaction.

`executionNodes` and `executionEdges` form the source-backed control/data-flow graph. A normal service or Step call has `callKind: SERVICE_CALL` and cannot terminate a Scenario. A path closes only at persisted state, a real remote boundary, an asynchronous Task/Event boundary, an operation-level business return, or an exception terminal. If an active synchronous edge leaves the last Scenario node, validation reports a truncated path.

`branchConditions` owns typed alternatives under exactly one operation root. Alternatives cover if/else, when, nullability, collection cardinality, try/catch, early return, feature flags, and zero/one/many loop cardinality. Every alternative is reciprocally linked to one or more Scenarios or has a source-backed exclusion decision. The same branch evidence cannot be reused under another operation.

`aggregateCatalog` separates Aggregate type from instance identity. Finite dimensions and their domains are distinct from dynamic dimensions such as dates, identifiers, free text, and reasons. `aggregateReads` supplies structured pre-state. `aggregateWrites` binds one Aggregate, instance, dimension, persistence mechanism, execution node, condition, and transaction segment. Dynamic writes use expression-to-expression `valueFlow`; relational placeholders such as `CURRENT_*` and `REQUESTED_*` are invalid.

`interactions` models one real boundary call per record. The caller, local client, target service, transport, typed operation, request/response values, correlation flow, observations, failure modes, recovery, transaction segment, and source location are explicit. Wrapper and transport evidence may describe the same call, but POST and conflict-recovery GET, different endpoints/topics/task types/event types, and calls with different correlation semantics remain separate Interaction records. Recovery links those records without merging them.

`transactionSegments` groups execution nodes into database, no-transaction, remote, or asynchronous transactions. Each Mutation and Interaction node is covered by its declared segment. Commit points, rollback scope, and non-rollbackable effects make remote-success/local-rollback and earlier-loop-item success explicit. Task `doTask` and `onCompletion` must use different segments.

`loops` records the collection, item identity, zero-item path, per-item entry/exit, item branches, completed-item effects, continuation, and supported failure positions. Scenario `loopBindings` adds the concrete failure position and completed count/effects. A single "loop failed" label cannot replace first-item and mid-loop semantics.

`behaviorTargets` defines the observation and exclusion boundary for independently invokable business goals. `synchronousContinuationRefs` prevents a card from stopping at a wrapper or Step method before its business effect.

`scenarioPartitions` owns one Behavior and one operation root. It combines path alternatives with an ordered graph path, typed state bindings, an initial/transition/final state chain, Interactions, transaction segments, loop progress, outcome, commit disposition, and partial effects.

## State-chain invariant

Each `stateBindings` entry fixes one `(aggregateRef, instanceRef, stateDimension)` tuple. Every transition referencing that state must point to an `aggregateWrite` with the same tuple. For each state:

1. `initialState[stateRef]` equals the first transition's `from` value.
2. Each transition's `to` equals the next transition's `from`.
3. The last transition's `to` equals `finalState[stateRef]`.
4. Transition endpoints equal the referenced write endpoints and finite values belong to the catalog domain.

This prevents state evidence for a previous record, a newly created record, or another dimension from being combined into one transition chain.

## Scenario equivalence and explosion control

V2 does not generate the Cartesian product of every syntactic branch. A producer first traces source paths, then groups paths only when their computed effect signatures are equal. The signature includes:

- Aggregate write set and Aggregate instance identities;
- Interaction set and recovery links;
- ordered execution nodes;
- transaction segments and commit disposition;
- outcome and partial effects;
- Task creation nodes;
- returned business values;
- loop failure position, completed count, and completed effects.

`mergedPathVariants` is optional. When present, every variant carries an `effectSignature`, and validation compares it to the Scenario's computed signature. A difference forces a split. This catches optional Task true/false, remote/no-remote, recovered/unrecovered, first/middle loop failure, different Aggregate instance, different commit result, or different business response without imposing an arbitrary Scenario-count limit.

Equivalent syntax branches may still be represented once. Logging, metrics, audit DTO fields, and exception-message construction do not by themselves create Aggregate transitions or Scenario splits. Exception locations are split only when they change outcome, partial effects, recovery, commit semantics, completed loop progress, or business return.

## Validator modes and evidence

Normal mode reports unresolved work and partially verified sets as warnings. `--fail-on-warnings` makes warnings block automation. `--strict` rejects unresolved items. `SOURCE_VERIFIED` additionally requires:

- `verification.method: SOURCE_TRACE_REVIEW`;
- non-empty reviewed source evidence;
- exact closure of every typed branch alternative;
- `reviewerConclusion: SOURCE_PATHS_CLOSED`;
- no unresolved facts.

This proof object prevents `SOURCE_VERIFIED` from being inferred merely because required fields exist.

## Current-source regression conclusions

The V2 regression suite re-resolves these relations against the current `src` tree through the typed source model:

- create-treatment continues from the controller through `StegService` into `BehandlingService`, with reachable optional application information, Task creation, and Persongrunnlag work;
- complaint reassessment reaches its private try/catch creation path and then the same treatment-creation continuation;
- Journal POST and conflict-recovery GET resolve to separate `IntegrasjonClient` operations;
- `FerdigstillBehandling` continues synchronously to `SnikeIKøenService.reaktiverBehandlingPåMaskinellVent`;
- Henlegg reaches both letter generation and Oppgave completion calls before its Step return;
- `also { patchOppgave(it) }` remains a typed call edge;
- corrected-record save and deactivate methods remain distinct operation declarations.

These checks are regression evidence for the model and analyzer. They are not a `calibration-v2` dataset and do not claim that every listed business path has already been exhaustively partitioned.

## Modeling review checklist

Before accepting a future `calibration-v2`:

- confirm each Behavior stops at a real observation boundary and includes all synchronous continuation;
- keep wrapper and transport as one semantic call, while keeping genuinely separate calls separate;
- include only business Aggregates, not every log/audit/DTO object;
- split failures only when their effect signatures differ;
- model retry evidence per Task/transport instead of assuming every remote call is or is not retriable;
- keep `doTask` and `onCompletion` causally linked but transactionally separate;
- inspect `mergedPathVariants` for accidental duplicated business effects and for missing splits;
- run V2, V1, and generation-infrastructure regression suites before independent source review.
