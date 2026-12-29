# Source Semantic Graph V2 — construction and trust design

## Status and scope

This document defines the three-flow pilot construction contract. The only permitted
lifecycle state for pilot artifacts is \`PENDING_INDEPENDENT_REVIEW\`. The pilot is not
a calibration-v3 or V8 generation step and it cannot publish a release verdict.

The construction boundary is source code plus the explicit source-scope contract.
Annotations, calibration outputs, V1 graph artifacts, expected decisions, and human
review conclusions are prohibited inputs. They may be hashed before and after the run
to demonstrate non-interference, but they must not be read as semantic evidence.

## Independence boundary

The bundle is construction evidence, not its own review authority. Its authors may:

- define the scope;
- extract syntax candidates;
- over-approximate an independent audit surface;
- record source-traced adjudications;
- assemble a graph and scenario references;
- validate structural and semantic invariants.

They may not assert that review occurred, name themselves as an independent reviewer,
clear unresolved questions by default, or promote the bundle to a releasable state.
Release requires an external attestation conforming to
\`source-semantic-review-attestation-v1.yaml\`. The attestation is bound to a canonical
bundle hash, schema version, validation-report hash, reviewer identity, timestamp, and
verdict. Its trust comes from an independent human/code-ownership boundary, not from
cryptographic unforgeability.

## V1 P0 closure requirements

V2 is designed to prevent recurrence of six P0 defects:

1. Candidate discovery must be source-driven; no fixed candidate registry or validator
   reuse of frontend discovery code is allowed.
2. State reuse must distinguish active-null, active-closed, and reusable prior
   treatment. A closed prior treatment is not reusable.
3. Post-transaction controller access and rendering failures are explicit exits and
   cannot be merged into the transaction success path.
4. Journal-task processing must represent unfinished responses and must not invent
   local prefix commits after a rethrow.
5. Organization and PDL interactions, including their value flows and failures, are
   part of the graph.
6. The schema is executed before semantic validation, semantic references are checked,
   and release cannot be self-signed.

## Four decoupled components

### 1. Source frontend

Inputs are limited to the project root and \`source-scope.yaml\`. The frontend discovers
Kotlin and Java declarations and emits syntax candidates with stable source identity:
path, enclosing symbol, exact range, normalized snippet hash, raw dependencies,
provenance, and resolution status. It follows reachable calls up to the configured
depth/package boundary. Unknown or ambiguous calls remain explicit candidates.

The frontend does not emit outcomes, transaction dispositions, reviewer judgments, or
business semantics. Comments are excluded from normalized snippet hashes so
comment-only changes do not create semantic candidate changes.

### 2. Independent audit scanner

The audit scanner consumes the same source boundary but has its own declaration and
surface scan. It does not import frontend or assembler candidate logic. It deliberately
over-approximates branches, exits, exceptions, loops, calls, unresolved receivers,
repositories, clients, producers, tasks/events, writes, and annotations.

Every audit candidate is reconciled to exactly one of:
\`FRONTEND_MATCH\`, \`MANUAL_INCLUDED\`, \`MANUAL_EXCLUDED\`, or
\`REVIEW_QUEUE\`. An audit-only unresolved semantic surface blocks an author-pass.

### 3. Manual source adjudication

An adjudication is a source-reading decision, not an automatic promotion. Each
frontend candidate is included, excluded with a source reason, or placed in the Review
Queue. Included semantic facts carry source identities and may contribute graph facts.
Claims that depend on framework runtime behavior, remote durability, proxy boundaries,
retry behavior, or evidence not visible in the allowed source must stay unresolved.

The adjudication file may contain a source-traced assembly blueprint. It is an input
record; \`source-semantic-graph.yaml\` and \`scenario-paths.yaml\` are deterministic
assembled views. The assembler cannot scan source files and cannot invent missing
values.

### 4. Assembler and independent validator

The assembler accepts only scope, frontend candidates, audit candidates,
reconciliation, manual adjudications, and Review Queue. It verifies references and
copies adjudicated facts into deterministic, sorted output. It has no source scanner.

The validator first executes the V2 schema registry against every YAML artifact, then
runs independent semantic invariants. It does not import frontend functions. A schema
error prevents semantic success. Validation output is evidence, not review attestation.

## Artifact authority and lifecycle

| Artifact | Role | Authority |
| --- | --- | --- |
| \`source-scope.yaml\` | source roots and construction boundary | author input |
| \`extracted-source-candidates.yaml\` | source syntax inventory | frontend output |
| \`audit-surface-candidates.yaml\` | independent over-approximation | audit output |
| \`candidate-reconciliation.yaml\` | total audit reconciliation | author record |
| \`manual-adjudications.yaml\` | source-reading decisions and blueprint | author input |
| \`source-semantic-graph.yaml\` | shared operation graph | assembled output |
| \`scenario-paths.yaml\` | references into the shared graph | assembled output |
| \`review-queue.yaml\` | unresolved proof obligations | author input/output |
| \`validation-report.md\` | reproducible validator evidence | validator output |
| external attestation | independent release decision | external reviewer only |

Scenario paths never define nodes, writes, interactions, values, conditions, or facts.
They reference shared graph identifiers and bind condition values, loops, exit,
effects, and transaction disposition.

## Source identity and stable IDs

All semantic facts require a source identity:

\`\`\`yaml
sourceIdentity:
  sourcePath: relative/path.kt
  sourceRange:
    start: {line: 1, column: 1}
    end: {line: 1, column: 10}
  enclosingSymbol: package.Type.method
  snippetHash: <sha256>
\`\`\`

Candidate stable IDs hash the tuple
\`sourcePath + enclosingSymbol + sourceRange + syntacticRole\`. Graph IDs are stable
human-readable identifiers supplied by adjudication and checked for uniqueness.

## Graph model

Each of the three operations owns one connected shared graph. Operations use one of:
\`HTTP\`, \`TASK_DO\`, \`TASK_COMPLETION\`, \`SCHEDULED\`, \`MESSAGE_CONSUMER\`,
\`EVENT_LISTENER\`, or \`COMMAND\`.

Nodes cover declarations, guards, reads, writes, calls, interactions, loop boundaries,
transaction boundaries, returns, throws, catches, rethrows, and post-commit work.
Edges cover control, data, exceptions, and calls. Every \`CALL\` edge has:

- structured caller callsite and callee declaration identities;
- dispatch status \`EXACT\`, \`POSSIBLE_TARGETS\`, or \`UNRESOLVED\`;
- a return-continuation reference;
- a Review Queue reference if dispatch is not exact.

Conditions name their source expression, input values, parent conditions, proof status,
and Review Queue references. Path assignments cannot contradict one another, must
satisfy parent dependencies, and must connect read/value evidence to the affected
branch. Unprovable satisfiability is queued rather than assumed.

Reads identify the instance role, identity expression, nullability, cardinality, and
the pre-state proofs they support. Writes identify the aggregate instance, state
dimension, from/to values, visibility, and rollback scope. A pre-state may only come
from a read, guard, source default, or a previous write on the same path.

Exits distinguish normal return, business rejection, technical failure, caught
failure, rethrow, in-transaction failure, post-commit failure, and remote-effect/local
failure. A path that rethrows from a transaction cannot claim a committed local prefix
unless source evidence proves \`REQUIRES_NEW\` or an explicit independent commit.

## Transaction proof

Transaction evidence levels are:

- \`SOURCE_ANNOTATION_PROVEN\`;
- \`SOURCE_CALL_BOUNDARY_PROVEN\`;
- \`FRAMEWORK_CONTRACT_PROVEN\`;
- \`UNRESOLVED\`.

The graph never expands a proxy boundary beyond what source or a cited framework
contract proves. Transaction dispositions are \`COMMITTED\`, \`ROLLED_BACK\`,
\`PARTIAL_COMMIT\`, \`NO_LOCAL_CHANGE\`, or \`UNKNOWN\`. Unknown framework propagation,
retry, completion, and persistence semantics are Review Queue obligations.

## Interactions and correlation proof

Interactions state transport, method, endpoint/target, purpose, request/response value
flows, correlation flows, and proof status. A correlation proof has:

\`\`\`yaml
sourceValueRef: value.source
transformSteps:
  - nodeRef: node.transform
    expression: source-visible transformation
sinkValueRef: value.sink
evidenceRefs: [node.source, node.sink]
proofStatus: SOURCE_PROVEN
\`\`\`

The validator checks that values exist, steps and evidence are on the graph and on any
claiming path, evidence contains both source and sink, and direction is source-to-sink.
Invented sink values or missing transformations fail.

## Required pilot semantics

The pilot must explicitly cover:

- HTTP treatment creation: active-null versus active-closed versus reusable prior
  treatment, the second active-treatment read, old treatment and decision transitions,
  new treatment defaults, task/feed effects, all three personal-data registration
  services and their downstream writes, step guards/exceptions, and post-transaction
  access/render failures.
- Journal decision letter task: journal creation, 409 recovery, organization lookup,
  PDL lookup, attachment preparation, all-recipient journal loop, complete correlation
  map, subsequent task loop, empty/first/middle/last iterations, normal/special/mixed
  recipients, unfinished responses, single-result zero/multiple failures, journal
  failure preventing task creation, and task failure preserving remote journal effects
  while local prefix disposition remains source-bounded.
- Create-task task: request construction, owner/enhetsnummer/application-owner/
  description/category/theme/assignee value flow, remote create-task call, and
  in-memory metadata map write. Persistence of metadata and task framework transaction,
  retry, and completion behavior remain unresolved without framework evidence.

## Review Queue policy

Review Queue entries are mandatory for claims not provable from allowed source. The
pilot includes, at minimum, Spring proxy/commit boundaries, post-transaction access and
render behavior, Joark durability/consistency, task framework transaction/retry/
completion, \`TaskService.save\` propagation, task metadata persistence, Oppgave
retry/idempotency/compensation, organization/PDL retry and failure semantics, and
journal call-ID stability across retry.

Queue items are never auto-closed. A validator may report complete reference coverage
while the lifecycle remains pending.

## Validation and release gates

Author validation passes only if all of the following hold:

1. all artifacts pass the executable schema with undeclared fields rejected;
2. roots, candidates, audit reconciliation, source identities, references, and hashes
   are total and internally consistent;
3. each operation graph is connected and paths reference only graph facts;
4. condition, state, write, rollback, exit, loop, interaction, and correlation
   invariants pass;
5. audit-only unresolved surfaces are queued;
6. required P0 regressions pass;
7. protected baseline hashes remain unchanged;
8. two clean builds are byte-identical;
9. generic tools contain no pilot business names or fixed expected candidate counts.

Release validation additionally requires a valid external attestation bound to the
canonical bundle and validation report. Missing attestation, self-filled reviewer
fields in the bundle, a cleared queue claimed by the author, or a non-approval verdict
fails closed. Passing author validation never changes
\`PENDING_INDEPENDENT_REVIEW\`.
