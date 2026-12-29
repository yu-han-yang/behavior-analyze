# DSL Profile Coverage and Residual Gaps

This report is generated from `modelAssessment` in `business-behavior.dsl.yaml`. Standard-profile concerns are not mislabeled as core DSL gaps.

## Profile coverage

| Profile | Status | Reason | Evidence |
|---|---|---|---|
| `security` | ENABLED | Role hierarchy, person sensitivity checks, service context and audit affect outcomes. | `ev.source.security`, `ev.source.security-context` |
| `contract-evolution` | ENABLED | OpenAPI/Jackson/Kafka JSON mappings define wire serialization and a generated v0 contract. | `ev.contract.openapi`, `ev.source.kafka-config` |
| `consistency` | ENABLED | Transactional services, optimistic entity versions, unique keys and non-atomic remote effects are source-backed. | `ev.source.optimistic-lock`, `ev.source.fagsak`, `ev.source.wait` |
| `saga` | ENABLED | Decision/implementation is a durable, multi-step orchestration spanning human approval, tasks and external systems. | `ev.source.steps`, `ev.source.decision`, `ev.source.tasks` |
| `temporal` | ENABLED | Wait deadlines, monthly/daily schedules and expiry tasks use explicit date/time rules. | `ev.source.wait`, `ev.source.wait-rules` |
| `messaging` | ENABLED | One Kafka consumer and six producer capabilities have explicit topics, keys and acknowledgement configuration. | `ev.source.kafka-config`, `ev.source.kafka-consumer`, `ev.source.kafka-producer` |
| `resilience` | ENABLED | Selected external calls and durable task handlers have explicit retry/maximum-error semantics. | `ev.source.retries`, `ev.source.tasks` |
| `deployment` | ENABLED | Environment YAML defines local, preproduction and production resources and endpoints. | `ev.config.application`, `ev.config.environments` |
| `configuration` | ENABLED | Typed flags and environment overrides materially select behavior branches. | `ev.source.feature-flags`, `ev.config.environments` |
| `human-workflow` | ENABLED | Caseworker, decision-maker and external task assignment/approval are business-significant. | `ev.source.security-context`, `ev.source.decision`, `ev.source.tasks` |
| `data-governance` | ENABLED | Person identifiers and protected-address categories have explicit access and audit controls. | `ev.source.security`, `ev.config.application` |
| `observability` | ENABLED | Micrometer metrics, health endpoints and audit events are source/configured signals. | `ev.source.metrics`, `ev.config.application`, `ev.source.security` |
| `test-coverage` | ENABLED | Generated tests and JaCoCo XML/CSV reports are in scope. | `ev.test.evomaster`, `ev.coverage.jacoco` |
| `rules` | ENABLED | Reusable case, treatment, wait, eligibility and decision guards determine business outcomes. | `ev.source.fagsak`, `ev.source.behandling`, `ev.source.wait-rules`, `ev.source.decision` |
| `behavior-composition` | ENABLED | Case creation, treatment creation, wait and decision workflows share identities and ordering. | `ev.doc.behavior-inventory`, `ev.source.steps` |
| `batch` | ENABLED | Administrative endpoints process lists with explicit per-item partial success. | `ev.doc.behavior-inventory` |
| `errors` | ENABLED | Functional, access, not-found and conflict errors have source-backed discriminators and boundary mappings. | `ev.source.errors`, `ev.source.security` |
| `projections` | ENABLED | REST views and asynchronously published DVH records derive from case/treatment state. | `ev.source.projections`, `ev.source.kafka-producer` |
| `evolution` | ENABLED | Existing prose inventories are explicitly migrated while retaining their behavior numbering. | `ev.doc.behavior-inventory`, `ev.doc.function-inventory` |
| `quality` | UNKNOWN | No SLO, performance-test, availability target, accessibility, cost, energy or compliance-control artifact exists in this snapshot. | missing input |
| `custom-entrypoints` | NOT_APPLICABLE | All discovered invocation boundaries map to HTTP, Kafka event, scheduled job or task-handler core kinds; no non-standard entrypoint was found. | `ev.contract.openapi`, `ev.source.tasks` |

## Implemented project semantics not fully represented by standard DSL 2.0

### `gap.timeline-algebra`

- Category: `timeline-algebra`
- Observed fact: Business calculations use a project-specific period timeline algebra that splits, combines, compresses and compares effective-dated segments with domain-specific precedence.
- Why standard profiles are insufficient: Rules and temporal profiles can name individual rules and boundaries but cannot preserve the reusable algebra/operator semantics and segment provenance without loss.
- Test/analysis impact: Generated tests can assert selected calculated periods but cannot derive complete metamorphic or equivalence tests for every timeline operator.
- Recommended action: Add a bounded x-timeline-algebra extension with operator definitions, boundary conventions, normalization and provenance, linked to rule invocation nodes.
- Proposed bounded extension: `x-timeline-algebra`
- Priority: HIGH
- Evidence: `ev.source.timeline`

### `gap.document-composition`

- Category: `document-composition`
- Observed fact: Decision letters combine period segmentation, standard/free-text legal reasons, locale, template data, recipient type and external document rendering.
- Why standard profiles are insufficient: Contract-evolution and rules preserve inputs/selection but no standard profile models localized legal-document composition and rendered-content equivalence.
- Test/analysis impact: DSL-derived tests cannot fully assert semantic equivalence of generated letters across reason, language and recipient variants.
- Recommended action: Add a bounded x-document-composition extension that references authoritative templates/reason catalogs and defines semantic content assertions rather than layout duplication.
- Proposed bounded extension: `x-document-composition`
- Priority: HIGH
- Evidence: `ev.source.letters`

### `gap.prosesstask-engine`

- Category: `prosesstask-engine`
- Observed fact: Durable Prosesstask handlers use taskStepType, property maps, payloads, call/sequence semantics, trigger time, maxAntallFeil and completion callbacks.
- Why standard profiles are insufficient: Saga, resilience, messaging and batch profiles cover business-level flow/retry but not the exact vendor engine state/property contract.
- Test/analysis impact: The DSL identifies accepted work and handler retries but cannot reproduce engine-compatible task fixtures or every resume/query invariant.
- Recommended action: Add a bounded x-prosesstask extension for engine-owned task type, property schema, sequence slot, status and callback semantics while keeping business outcomes in core/saga.
- Proposed bounded extension: `x-prosesstask`
- Priority: MEDIUM
- Evidence: `ev.source.tasks`, `ev.migration.schema`

## Unknown because evidence is missing

- `question.external-contracts` — What are the authoritative versions, business errors and idempotency semantics of each external HTTP/Kafka counterpart? Affected decision: Resolve targetOperationRef, interaction failureMapping, exact contracts and cross-service completion guarantees. Needed evidence: External service source or versioned OpenAPI/AsyncAPI/protobuf artifacts.
- `question.message-deduplication` — Are repayment lookup requests/responses and statistics publications deduplicated outside this service? Affected decision: Whether AT_LEAST_ONCE redelivery can repeat externally visible effects and whether a deduplicationPolicy is required. Needed evidence: Consumer-side idempotency implementation, broker topology or operational replay policy.
- `question.runtime-flags` — Which feature flags and targeting rules are currently active in each deployed environment? Affected decision: Select concrete configurationVariants and expected branch outcomes. Needed evidence: Unleash export/runtime configuration snapshot.
- `question.retention-residency` — What legal retention, deletion, residency and legal-hold policies apply to person/case/treatment data? Affected decision: Populate data-governance retentionPolicies and residencyPolicies. Needed evidence: Authoritative privacy/legal/data-catalog policy.
- `question.runtime-topology` — What replicas, regions, gateways, routes and failover policies apply in runtime? Affected decision: Complete deployment units, network zones and routes. Needed evidence: NAIS/Kubernetes/Helm/Terraform or runtime inventory absent from this snapshot.

## Expected but not implemented

### `unsupported.synchronous-post-decision-closure`

- Expectation: Public API drives an approved treatment through payment, economy status, journal, distribution and final closure with an observable workflow handle.
- Expectation source: business-behavior.md — Missing Behavior 1
- Search performed: Inspected treatment step controller, decision step and task handlers for public post-decision operations.
- Conclusion: Decision queues internal continuation; no complete synchronous public lifecycle exists.

### `unsupported.create-eea-amount-rate`

- Expectation: API can create foreign-period amount and currency-rate rows before update/delete.
- Expectation source: business-behavior.md — Missing Behavior 2
- Search performed: Inspected differential-calculation controllers/services and OpenAPI paths.
- Conclusion: Only update/delete of existing rows is independently exposed.

### `unsupported.child-resource-ownership`

- Expectation: Child-resource update/delete verifies that child id belongs to path treatment id.
- Expectation source: business-behavior.md — Missing Behavior 3
- Search performed: Traced refund, overpaid-currency and letter-recipient mutation services.
- Conclusion: Several services mutate by child id after validating only the path treatment context.

### `unsupported.correction-query`

- Expectation: Dedicated query/history APIs expose corrected-decision and small-child-supplement correction records.
- Expectation source: business-behavior.md — Missing Behavior 4
- Search performed: Searched controllers/OpenAPI for correction list/retrieve operations.
- Conclusion: Mutation exists, but dedicated narrow query/history capability is absent.

### `unsupported.async-correlation`

- Expectation: Queued domain APIs return task/call identity and a project-owned result/status query.
- Expectation source: business-behavior.md — Missing Behavior 5
- Search performed: Inspected queued endpoints, Prosesstask creation and auxiliary OpenAPI task routes.
- Conclusion: Many endpoints return generic success; auxiliary task controller source is not present in this snapshot.

### `unsupported.atomic-admin-bulk`

- Expectation: Administrative bulk repair offers atomic mode or durable typed per-item result/audit state.
- Expectation source: business-behavior.md — Missing Behavior 6
- Search performed: Traced Forvalter bulk loops and exception accumulation.
- Conclusion: Bulk operations intentionally permit partial success and no all-or-nothing mode was found.

### `unsupported.case-close-reopen`

- Expectation: Authorized caller closes or reopens one case with reason and audit.
- Expectation source: business-behavior.md — Missing Behavior 7
- Search performed: Searched FagsakController/OpenAPI and administrative status services.
- Conclusion: Only indirect/bulk status recomputation exists; no case-scoped close/reopen API was found.

### `unsupported.recipient-history-ownership`

- Expectation: Letter-recipient delete enforces treatment ownership and exposes recipient-specific typed history.
- Expectation source: business-behavior.md — Missing Behavior 8
- Search performed: Traced recipient controller/service and treatment log APIs.
- Conclusion: Delete is child-id based and history is only broad log/context, not a dedicated typed resource.

## Important distinction

The three `gap.*` entries describe semantics that are implemented but not losslessly expressible by the standard DSL profiles. The eight `unsupported.*` entries describe expected capabilities that were searched for but are not implemented; they are not DSL coverage defects.
