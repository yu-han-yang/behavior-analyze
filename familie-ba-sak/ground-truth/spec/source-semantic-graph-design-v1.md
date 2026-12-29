# Source Semantic Graph V1 design

## Status and scope

Source Semantic Graph V1 is a source-fact layer. It is upstream of Source Fact Cards, Scenario paths, and Business Behavior. It does not import facts from those downstream artifacts. This pilot covers only the three operation roots declared in `source-oracle-v1-pilot/source-scope.yaml` and their effect-relevant synchronous callees.

The dependency direction is fixed:

```text
source + framework evidence
  -> extracted source candidates
  -> manual source adjudications
  -> one shared graph per operation root
  -> scenario paths that reference graph facts
  -> future Source Fact Cards / Business Behavior
```

The pilot lifecycle is `PENDING_INDEPENDENT_REVIEW`. Author validation may pass with a fully exposed review queue. Release validation requires `INDEPENDENTLY_VERIFIED` and an empty review queue, so release must reject this pilot.

## Authority and file roles

- `extracted-source-facts.yaml` is the reproducible candidate inventory. Extraction does not promote a candidate to a source fact.
- `manual-adjudications.yaml` records `INCLUDED`, `EXCLUDED_WITH_SOURCE_REASON`, or `UNRESOLVED_IN_REVIEW_QUEUE` for every candidate.
- `source-semantic-graph.yaml` is the authoritative merge of included facts and explicit unresolved references.
- `scenario-paths.yaml` owns only ordered `nodeRefs`, `edgeRefs`, conditions, outcomes, and normalized effect signatures. It cannot define nodes, interactions, writes, loops, transactions, or framework facts.
- `review-queue.yaml` is the complete structured list of facts that cannot be proved from allowed repository evidence.

The candidate key is stable source identity: normalized relative source path, enclosing symbol, source range, and semantic role. IDs are SHA-256-derived slugs of that identity and never contain Scenario IDs, Behavior IDs, list positions, or generation order.

## Shared execution graph

Each operation root owns exactly one graph. Nodes use the kinds `ENTRY`, `VALIDATE`, `READ`, `LOCAL_CALL`, `SERVICE_CALL`, `COMPUTE`, `WRITE`, `INTERACTION`, `EVENT_PUBLISH`, `EVENT_LISTENER`, `TASK_CREATE`, `TASK_DO`, `TASK_COMPLETION`, `CATCH`, `RETURN`, and `THROW`. Edges use `SEQUENTIAL`, `TRUE_BRANCH`, `FALSE_BRANCH`, `EXCEPTION`, `LOOP_ENTER`, `LOOP_NEXT`, `LOOP_EXIT`, `CALL`, `RETURN`, and `ASYNC_CONTINUATION`.

Every branch-shaped edge references a condition. Each condition records the source expression, exact location, value dependencies, all outgoing edges, and proof status. A synchronous call records a callee entry and return continuation when the repository proves them; otherwise the call is `UNRESOLVED` and linked to the review queue.

Spring application events are graph nodes plus framework causality, not remote interactions. Task creation is an asynchronous boundary; task execution and completion are separate framework stages. The repository proves task type production and handler annotation but does not contain the external task framework's commit/retry/callback contract, so those semantics remain unresolved.

## Aggregate facts and state proof

Aggregate identity comes from entity identifiers, repository predicates, business keys, or task payload correlations. Mutable state fields are forbidden in identity expressions. `instanceRole` distinguishes instances such as `newTreatment`, `previousActiveTreatment`, `newDecision`, `createdDbTask`, and `createdDistributionTask`.

Creation is modeled on the `presence` dimension as `NON_EXISTENT -> CREATED` or `NON_EXISTENT -> PERSISTED`. Other finite transitions use source-authentic enum/boolean values. Dynamic fields use `fromExpression` and `toExpression`; placeholders such as `CURRENT_*`, `REQUESTED_*`, `CONCRETE_*`, and `*_OR_*` are invalid.

Every write has one or more `preStateProofRefs`. Proof kinds are `QUERY_RESULT`, `GUARD`, `CONSTRUCTOR_DEFAULT`, `FINITE_DOMAIN`, `PREVIOUS_WRITE_IN_SAME_PATH`, and `FRAMEWORK_CONTRACT`. Reads list only writes they actually prove. Scenario transition chains are checked per `(aggregateRef, instanceRole, stateDimension)` and must begin at the proved initial state, remain continuous, and end at the declared final state.

## Transactions and durable external effects

A transaction region models a real boundary, not a node category. Regions declare propagation, entry, exits, all included nodes, rollback/no-rollback classes, commit/rollback evidence, source evidence, and proof status. `RETURN` and `THROW` are never transaction kinds. A one-node region is accepted only with an explicit source reason; an all-singleton graph is rejected.

`@Transactional` on repository-reachable Spring service calls proves a `REQUIRED` source boundary and joining behavior only to the degree visible in this repository. Proxy invocation, task-framework transaction ownership, retry scheduling, and completion callback timing remain framework questions when no allowed source proves them.

HTTP effects are outside local database rollback. The Oppgave path therefore distinguishes remote creation success from local `DbOppgave` save. The latter failure is a partial-success path with a durable remote effect and retry duplication risk unless idempotency is independently proved.

## Atomic interactions

An interaction represents one semantic transport callsite. Its identity combines caller callsite, local client component, transport, target service/topic, real endpoint/operation, and purpose. Wrapper and client/transport evidence are attached to one record. Same-endpoint calls with different purposes remain distinguishable by purpose and request/value-flow; fictitious endpoints are prohibited.

The journal pilot has two real interactions: `POST /arkiv/v4` for archive creation and `POST /journalpost` for conflict recovery lookup. The second keeps its real endpoint and is linked as recovery; `/journalpost-query` is not a source fact. Correlation follows `eksternReferanseId` from generated request value to the selected existing journal post. The Oppgave interaction follows `OpprettOppgaveRequest` to `OppgaveResponse.oppgaveId` and then to `DbOppgave.gsakId`.

## Loops

Loop records identify the iterable, item identity, header, enter/next/exit edges, item branches, zero-item path, completed-item effects, and meaningful failure positions. The journal flow has two sequential loops: all recipients are journaled into a map first; only after that map is complete are distribution tasks created. A journal failure therefore prevents the task phase, while a task-phase failure can leave all remote journal effects plus a prefix of locally persisted tasks.

Zero, first, middle, and last positions are separate paths only when their prefix effects or outcome differ. Completed effects are semantic facts, not generated record IDs in the effect signature.

## Scenario paths and signatures

Scenario paths reference shared nodes and edges. Their normalized effect signature contains the operation root, satisfied condition expressions, aggregate instance/dimension transitions or value-flows, semantic interaction identities and result categories, task/event effects, commit/rollback/partial-success outcome, and loop prefix/failure position. Record IDs are excluded before hashing. Equal semantic signatures merge; differences in instance, durable remote effect, local commit, or loop prefix force a split.

## Bidirectional closure

Graph-to-source validation checks that every source location exists, line ranges are valid, symbols are present, source-derived IDs match, referenced values occur in evidence, adjacent path nodes have a shared edge, and interaction/condition/write claims are anchored to the callsite.

Source-to-graph validation compares the extractor's complete in-scope candidate inventory with manual adjudications. Every method call, branch/catch/throw/early return, repository read/write, visible dirty-check assignment, persistent collection mutation, outbound client call, task/event creation, transaction annotation, and loop candidate must have exactly one disposition. Missing, duplicate, or unadjudicated candidates are errors. `UNRESOLVED_IN_REVIEW_QUEUE` must reciprocally reference one review item.

## Pilot-specific semantic boundaries

### HTTP treatment creation

The graph includes request guards, access validations, `StegService` and `BehandlingService` calls, fagsak/active/previous reads, new-versus-reuse/reject branches, new `Behandling` and `Vedtak` persistence, optional old-instance deactivation, optional application-info and task creation, required person-basis continuation, step update, optional Infotrygd feed, post-access validation, response construction, and exception rollback exits. Deep DTO rendering and technical metrics/logging are source-adjudicated exclusions unless they change a modeled business effect.

### Journal decision letter task

The graph includes payload conversion, Vedtak/Behandling and supporting reads, recipient construction branches, recipient journal loop, archive and 409 recovery calls, the later distribution-task loop, per-item task subtype branch, step update, and doTask return/throw. External journal effects are not rolled back with the local transaction.

### Oppgave creation task

The graph includes payload parsing, Behandling and existing open-task reads, reuse guard, work-allocation read, request construction branches, remote creation, response correlation, local `DbOppgave` creation/save, metadata update, and all failure exits. The task framework retry/commit boundary and remote idempotency remain unresolved unless an allowed repository source proves them.

## Validation modes

- `--mode author`: accepts only `AUTHOR_SOURCE_TRACED` or `PENDING_INDEPENDENT_REVIEW`; unresolved facts are allowed only when fully exposed and reciprocal.
- `--mode release`: accepts only `INDEPENDENTLY_VERIFIED`, rejects every review item and unresolved reference, and requires explicit independent-review metadata.
- Both modes enforce all structural, source, state, transaction, interaction, loop, path, and census rules.

Passing author mode means the pilot is ready to submit for independent source review. It does not authorize calibration-v3 or V8.
