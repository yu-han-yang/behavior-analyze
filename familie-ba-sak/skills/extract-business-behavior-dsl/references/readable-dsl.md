# State-Chain Readable DSL

Use this authoring format as the default human-facing DSL. Compile it to canonical DSL 2.0 for reference validation, profile checks, test generation, or tool integration. Do not ask readers to inspect the canonical file first.

## Contents

- Source boundary
- Bundle layout
- Behavior definition
- State-chain step syntax
- Alternatives and outcomes
- Read-only capabilities
- Naming and omission rules
- Compilation and rendering

## Source boundary

Analyze only files below `src/` in the target repository:

- production code below `src/main/...`;
- tests and fixtures below `src/test/...`;
- contracts, configuration, migrations, schemas, templates, and resources below `src/...`.

Do not read root-level build files, previous generated behavior documents, external reports, deployment repositories, or documentation outside `src/`. Record `sourceScope.root: src` and reject included paths outside that root.

Source precedence within `src/` is:

1. executable production state mutation and domain logic;
2. tests that confirm valid state and failure paths;
3. contracts/resources stored below `src/`;
4. comments and local documentation below `src/`.

## Bundle layout

Use a small single YAML file for up to ten behaviors. Split larger models:

```text
business-behavior/
├── index.yaml
├── behaviors/
│   ├── B01-create-case.yaml
│   └── B53-journal-incoming.yaml
├── evidence.yaml
├── profiles/                 # only enabled profiles
├── assessment.yaml           # audit detail, not the reading entrypoint
└── generated/
    ├── full.dsl.yaml
    └── business-behavior.md
```

`index.yaml` contains model metadata plus the Service, Operation, Contract, Aggregate, and Interaction catalogs. A behavior file contains one `behavior` mapping. Keep detailed evidence and profile coverage out of the behavior file.

## Index shape

```yaml
readableDslVersion: "1.0"
model:
  id: model.example
  name: example-service
  domain: example

sourceScope:
  root: src
  included:
    - src/main
    - src/test
  excluded: []
  entrypointKinds: [HTTP]
  assumptions: []

catalog:
  services: []
  contracts: []
  aggregates: []
  interactions: []
```

Catalog elements follow the canonical field names because they are referenced more often than read sequentially. Keep only business-relevant contracts and aggregate transitions.

## Behavior definition

A BusinessBehavior represents a source-backed state-transition chain that achieves or attempts one business goal. Require at least one aggregate transition in one path.

```yaml
behavior:
  id: B53
  name: Archive document and complete task
  goal: Associate an incoming document with a case and close its task.

  trigger: op.ba.journal-incoming
  services: [svc.ba-sak, svc.journalpost, svc.task]
  aggregates: [agg.case, agg.journal-post, agg.task]

  initialState:
    agg.case: OPEN
    agg.journal-post: RECEIVED
    agg.task: OPEN

  chain: []
  alternatives: []
  outcomes: []
  evidence: [ev.ba.service]
  confidence: HIGH
```

The primary reading order is:

1. `goal`
2. `initialState`
3. `chain`
4. `alternatives`
5. `outcomes`

Put preconditions, bindings, profile references, and evidence after these fields.

## State-chain step syntax

Write steps in execution order. List order implies a `SEQUENCE` edge in canonical DSL. Give a step an `id` only when a failure, branch, binding, compensation, or test references it.

### Observe

Use for a read that supplies context but does not change business state:

```yaml
- observe:
    operation: op.journalpost.get
    interaction: ix.ba-to-journalpost.get
    purpose: Load the journal post and verify its identity.
  evidence: [ev.ba.journal-client]
```

### Require

Use for a state-based business prerequisite or invariant:

```yaml
- require:
    condition: The target case exists and may receive the journal post.
    aggregate: agg.case
    invariant: inv.case.exists
  evidence: [ev.ba.service]
```

### Transition

Use for the central state-changing step:

```yaml
- id: update-journal
  transition:
    ref: tr.journal-post.update
    aggregate: agg.journal-post
    from: RECEIVED
    to: UPDATED
    interaction: ix.ba-to-journalpost.update
    effect: Persist the case association.
  evidence: [ev.ba.service, ev.ba.journal-client]
```

The `ref`, aggregate, source state, and target state must agree with the aggregate catalog. A remote call without an observable state change is `invoke`, not `transition`.

### Invoke

Use for a business-relevant call whose state effect is unknown or outside modeled scope:

```yaml
- id: complete-task-attempt
  invoke:
    operation: op.task.complete
    interaction: ix.ba-to-task.complete
    purpose: Ask the task service to complete the related task.
  evidence: [ev.ba.task-client]
```

If source proves the target aggregate transition, prefer `transition`.

### Action

Use for a domain calculation or transformation with no lifecycle-state change:

```yaml
- action:
    description: Calculate the payable amount from approved periods.
  evidence: [ev.payment.service]
```

### Publish, consume, task, wait, rule, human task, behavior call, compensation

Use the same compact shape:

```yaml
- publish:
    operation: op.case.event-produced
    interaction: ix.case-event
    event: ct.case.updated
- consume:
    operation: op.case.event-consumed
    interaction: ix.case-event
- createTask:
    operation: op.task.create
    interaction: ix.task-create
- wait:
    condition: Approval result or deadline is reached.
- applyRule:
    rule: rule.payment.eligibility
- humanTask:
    task: human-task.manual-approval
- callBehavior:
    behavior: B12-approve-case
- compensate:
    forStep: reserve-payment
    interaction: ix.payment.release
```

Add `evidence` to every material step. Use profile references only when the profile is enabled.

### Return

End each path with its outcome:

```yaml
- return: outcome.journal-incoming.success
```

## Alternatives and outcomes

An alternative contains a complete readable path from the trigger to its terminal result. Duplicating two or three context steps is preferable to hiding path order behind graph references.

```yaml
alternatives:
  - id: task-completion-fails
    name: Journal update succeeds but task completion fails
    when: Task completion fails after the journal-post update.
    chain:
      - observe: {operation: op.journalpost.get, interaction: ix.ba-to-journalpost.get}
      - transition:
          ref: tr.journal-post.update
          aggregate: agg.journal-post
          from: RECEIVED
          to: UPDATED
      - id: complete-task-attempt
        invoke: {operation: op.task.complete, interaction: ix.ba-to-task.complete}
      - return: outcome.journal-incoming.partial
```

Declare final states once on the outcome:

```yaml
outcomes:
  - id: outcome.journal-incoming.partial
    kind: PARTIAL_FAILURE
    paths: [task-completion-fails]
    result: The document is associated, but the task remains open.
    observable: The caller receives the mapped task-completion failure.
    finalState:
      agg.journal-post: UPDATED
      agg.task: OPEN
    failure:
      failingStep: complete-task-attempt
      discriminator: JournalService task-client failure after document update
      condition: The task service fails after the document update commits.
      violatedRule: Full success requires both state changes.
    evidence: [ev.ba.service, ev.ba.task-client]
```

Allowed outcome kinds remain `SUCCESS`, `ACCEPTED`, `PARTIAL_FAILURE`, `BUSINESS_FAILURE`, and `COMPENSATED`.

## Preconditions and bindings

Keep these after the state chain:

```yaml
preconditions:
  - id: pre.case.exists
    statement: A matching case exists.
    directFixtureAllowed: true
    evidence: [ev.ba.service]

bindings:
  - id: binding.case-id
    from: trigger.request.caseId
    to: update-journal.request.caseId
    meaning: Preserve the case identity across the remote update.
    evidence: [ev.ba.service]
```

## Read-only capabilities

Do not create a BusinessBehavior for a route that only reads data and has no role in a state-changing chain. Keep it in the Operation catalog and optionally list it in a generated “Read capabilities” section.

A read may belong to a BusinessBehavior when it:

- loads state required by a later transition;
- verifies the transition outcome;
- selects a state-changing branch;
- exposes asynchronous completion state.

Do not invent artificial states such as `READ` or `FETCHED` to turn reads into transitions.

## Naming and omission rules

- Use short behavior-local step IDs; generate qualified canonical IDs during compilation.
- Omit empty optional fields.
- Omit explicit flow edges for linear chains.
- Put detailed source paths in `evidence.yaml`; use short evidence IDs in behaviors.
- Put all 21 profile-coverage decisions in `assessment.yaml`, not in behavior files.
- Create files only for enabled profiles.
- Use full graph syntax only for genuine loops, forks, joins, or non-structured control flow.

## Compilation and rendering

Compile a readable bundle to canonical DSL:

```bash
python3 scripts/compile_readable_dsl.py /path/to/business-behavior --output -
```

Render the reading view:

```bash
python3 scripts/render_readable_dsl.py /path/to/business-behavior --output -
```

Validate the compiled output with `validate_dsl.py`. Treat canonical output as generated data; do not manually maintain both forms.
