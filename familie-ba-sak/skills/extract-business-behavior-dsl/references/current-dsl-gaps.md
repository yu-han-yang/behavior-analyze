# DSL 2.0 Profile Coverage and Residual Gaps

Use this catalog after applying the core contract and [profile-contracts.md](profile-contracts.md). The concerns previously missing from DSL 1.0 now have standardized profile elements. The gap audit must determine whether each profile is enabled, not applicable, unknown, or deliberately deferred for the analyzed project.

Base every decision on evidence below `src/` only. If a profile normally depends on deployment, policy, coverage, or documentation artifacts outside `src/`, mark it `UNKNOWN` unless equivalent evidence exists below `src/`; do not inspect outside files to complete the assessment.

## Contents

- [Status semantics](#status-semantics)
- [Known gap closure matrix](#known-gap-closure-matrix)
- [What still counts as unmodeled](#what-still-counts-as-unmodeled)
- [Required assessment](#required-assessment)
- [Required gap report](#required-gap-report)
- [Anti-patterns](#anti-patterns)

## Status semantics

Use `modelAssessment.profileCoverage` for standard profiles:

- `ENABLED`: applicable source-backed facts are represented by the profile.
- `NOT_APPLICABLE`: the concern does not occur in analyzed scope.
- `UNKNOWN`: inputs are insufficient to decide applicability or semantics.
- `DEFERRED`: applicable facts exist but were not modeled in this run; create matching `unmodeledContent` items.

Use `modelAssessment.concerns` for individual modeling concerns:

- `REPRESENTED`: relevant meaning fits the core or an enabled profile without material loss.
- `PARTIAL`: some source-backed detail remains flattened or unresolved.
- `NOT_REPRESENTED`: no standard profile or honest core element can preserve the fact.
- `NOT_APPLICABLE`: the concern does not occur.
- `UNKNOWN`: evidence is insufficient.

Do not report a standard-profile concern as a core limitation after enabling that profile. Report only the project-specific residual fact that remains outside the profile.

## Known gap closure matrix

| Former DSL 1.0 gap | DSL 2.0 profile | Primary structured elements | Remaining boundary |
|---|---|---|---|
| Actor, Role, permissions, tenant, data-access boundary | `security` | actors, roles, permissions, tenants, policies, trust/data-access boundaries | Cryptographic protocol and full threat modeling remain external unless represented as quality/security controls. |
| Complete contract types and compatibility | `contract-evolution` | contractVersions, compatibilityPolicies, serializationProfiles, protocolMappings | Authoritative wire schemas stay in OpenAPI/JSON Schema/protobuf/AsyncAPI. |
| Transactions, concurrency, locks, cross-aggregate atomicity | `consistency` | transactionScopes, concurrencyControls, atomicityGroups, idempotencyPolicies | Database-engine internals are referenced rather than duplicated. |
| Saga, compensation pairing, checkpoints | `saga` | sagaDefinitions, checkpoints, compensationPolicies; `COMPENSATE` nodes | Vendor workflow-engine internals may need a bounded extension. |
| Clocks, deadlines, business calendars, TTL | `temporal` | clocks, calendars, temporalRules, timers, deadlines | Complex temporal logic can reference an external rule/calendar asset. |
| Partitions, offsets, replay, dead letter, deduplication | `messaging` | channels, consumerGroups, deliveryPolicies, deduplication, deadLetter/replay policies, streamWindows | Broker-native topology/config remains authoritative deployment evidence. |
| Circuit breaker, retry/backoff, rate limit, degradation | `resilience` | retryPolicies, circuitBreakers, rateLimits, bulkheads, backpressure, fallbacks, healthPolicies | Low-level library defaults are not copied unless they apply and are evidenced. |
| Deployment topology | `deployment` | environments, deploymentUnits, resources, networkZones, routes, gateways | Infrastructure-as-code remains the deployment source of truth. |
| Configuration and Feature Flag variants | `configuration` | configurationKeys, featureFlags, configurationVariants/constraints | Runtime values without accessible evidence remain `UNKNOWN`. |
| Human approval, responsibility, assignment | `human-workflow` | taskTypes, assignment/approval/escalation/delegation policies; `HUMAN_TASK` nodes | Full UI interaction design remains outside behavioral DSL. |
| Privacy, classification, retention, lineage | `data-governance` | classifications, dataElements, purpose/retention/protection/residency policies, lineageEdges | Legal interpretation still requires authoritative policy/legal evidence. |
| Metrics, traces, logs, SLOs, alerts, audit | `observability` | signals, slos, alerts, auditEvents, traceRequirements | Debug logging remains filtered from business flow. |
| Tests, fixtures, stubs, assertions, exact coverage | `test-coverage` | fixtures, stubs, testCases, coverageClaims, coverageReports | Test runner and JaCoCo artifacts remain external evidence. |
| Versioned rules and decision tables | `rules` | ruleSets, rules, decisionTables, ruleEngineBindings; `APPLY_RULE` nodes | External rule assets remain authoritative and are referenced. |
| Behavior reuse, subflows, dependencies | `behavior-composition` | behaviorLinks, subflows, behaviorContracts; `CALL_BEHAVIOR` nodes | Composition must not hide concrete bindings/outcomes. |
| Bulk per-item results, checkpoints, retries | `batch` | batchDefinitions, checkpoints, itemOutcomePolicies, backfillPolicies | Stream-processing windows additionally use `messaging`. |
| Error taxonomy and transport mapping | `errors` | errorTypes, errorMappings, errorEquivalences, recoveryMappings | Raw stack traces and generic infrastructure faults are not business errors. |
| Projection consistency and source ownership | `projections` | readModels, consistencyExpectations, cache/reconciliationPolicies | Storage-engine/query implementation remains source evidence. |
| Model identity and evolution | `evolution` | elementChanges, aliases, migrationPlans, reviewRecords | Git remains the detailed change-history source of truth. |
| Performance, availability and other NFRs | `quality` | qualityRequirements, riskControls, complianceControls | Dedicated performance/security/compliance tools remain authoritative evidence. |
| Non-standard invocation boundaries | `custom-entrypoints` | operationKinds, entrypointBindings; `CUSTOM` operation | Add only bounded, reusable kinds; do not create arbitrary free-form operation semantics. |

The previous gap list is therefore no longer a list of concepts the DSL cannot express. It is the checklist of standard profiles that the extraction must assess and selectively enable.

## What still counts as unmodeled

Create `unmodeledContent` only in these cases:

1. **A standard profile was deferred.** The project has relevant source facts, but the requested scope/time did not include extracting them.
2. **Evidence is inaccessible.** The model can name the missing profile, but cannot determine its concrete contents; normally use `UNKNOWN`, plus an unresolved question rather than fabricate elements.
3. **A vendor/project-specific semantic shape exceeds the standard profile.** Examples include a proprietary decision explanation graph, unusual scientific workflow, or specialized device protocol.
4. **Two artifacts contradict each other.** Preserve executable behavior in the model and record the unresolved contract/policy/configuration drift.
5. **A requested concept is not implemented.** Put this under `unsupportedExpectedCapabilities`, not under unmodeled source content.

Do not create a gap merely because a profile is `NOT_APPLICABLE`.

## Required assessment

Emit one entry for every standard profile:

```yaml
modelAssessment:
  profileCoverage:
    - profile: security
      status: ENABLED
      reason: Role and tenant checks affect the operation outcome.
      evidenceRefs: [ev.access.service]
    - profile: saga
      status: NOT_APPLICABLE
      reason: No long-running multi-participant transaction occurs in scope.
      evidenceRefs: []
    - profile: deployment
      status: UNKNOWN
      reason: No deployment descriptors or runtime inventory were available.
      evidenceRefs: []
    - profile: quality
      status: DEFERRED
      reason: Source-backed latency thresholds were found but were outside this extraction run.
      evidenceRefs: [ev.client.config]
  concerns: []
  unmodeledContent:
    - id: gap.quality.latency-thresholds
      category: quality
      observedFact: Client configuration declares endpoint-specific latency budgets.
      reason: The quality profile was deliberately deferred.
      impact: Generated test specifications omit the latency acceptance criteria.
      recommendedAction: Enable quality and create qualityRequirements in the next run.
      proposedExtension: quality
      priority: MEDIUM
      evidenceRefs: [ev.client.config]
  unsupportedExpectedCapabilities: []
  unresolvedQuestions: []
```

Apply these rules:

- `ENABLED` must match a top-level profile and aspect section.
- A top-level profile must have an `ENABLED` entry.
- `DEFERRED` requires one or more matching `unmodeledContent` items.
- `UNKNOWN` identifies the missing artifact or evidence in `reason`.
- `NOT_APPLICABLE` states why the concern does not occur; do not fill the profile with hypothetical elements.
- Profile elements require source evidence exactly like core elements.

## Required gap report

Generate `business-behavior-gaps.md` from `modelAssessment`:

```markdown
# DSL Profile Coverage and Residual Gaps

## Profile coverage
| Profile | Status | Reason | Evidence |
|---|---|---|---|

## Deferred source-backed facts
### <gap id>: <title>
- Profile: <standard profile>
- Observed fact: <source-backed fact>
- Reason deferred: <scope/evidence/tooling reason>
- Test and analysis impact: <material loss>
- Next action: <enable profile or collect evidence>

## Non-standard semantics
- <fact that does not fit any standard profile and proposed bounded extension>

## Unknown because of missing evidence
- <question, missing artifact, and affected modeling decision>

## Expected but not implemented
- <expectation, source, search performed, and conclusion>
```

Keep this Markdown report semantically identical to the YAML assessment.

## Anti-patterns

Do not:

- report actors or roles as gaps while the `security` profile is available;
- overload `Aggregate` for databases, tenants, actors, queues, flags, or projections;
- overload `Interaction` for deployment topology or complete messaging semantics;
- put transaction, retry, deadline, or coverage detail into unstructured `notes`;
- enable every profile with invented or empty hypothetical objects;
- mark a profile `NOT_APPLICABLE` merely because its source was not inspected;
- mark a profile `ENABLED` without its aspect section and evidence;
- treat an external authoritative schema, IaC file, test report, or policy document as a DSL deficiency;
- create a custom extension before checking the standard profile catalog;
- discard a source-backed fact because it is inconvenient to model.
