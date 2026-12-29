# DSL 2.0 Standard Profile Contracts

Use profiles to add project-specific semantics without bloating the stable behavior core. Enable a profile only when source-backed facts require it. Do not use an extension-shaped free-form note when a standard profile exists.

## Contents

- [Profile mechanics](#profile-mechanics)
- [Security](#security)
- [Contract evolution](#contract-evolution)
- [Consistency](#consistency)
- [Saga](#saga)
- [Temporal](#temporal)
- [Messaging](#messaging)
- [Resilience](#resilience)
- [Deployment](#deployment)
- [Configuration](#configuration)
- [Human workflow](#human-workflow)
- [Data governance](#data-governance)
- [Observability](#observability)
- [Test coverage](#test-coverage)
- [Rules](#rules)
- [Behavior composition](#behavior-composition)
- [Batch](#batch)
- [Errors](#errors)
- [Projections](#projections)
- [Evolution](#evolution)
- [Quality](#quality)
- [Custom entrypoints](#custom-entrypoints)

## Profile mechanics

Declare `core` plus enabled profiles:

```yaml
dslVersion: "2.0"
profiles:
  - core
  - security
  - consistency
  - test-coverage
aspects:
  security: {}
  consistency: {}
  testing: {}
```

The profile-to-aspect mapping is fixed:

| Profile | `aspects` key |
|---|---|
| `security` | `security` |
| `contract-evolution` | `contractEvolution` |
| `consistency` | `consistency` |
| `saga` | `sagas` |
| `temporal` | `temporal` |
| `messaging` | `messaging` |
| `resilience` | `resilience` |
| `deployment` | `deployment` |
| `configuration` | `configuration` |
| `human-workflow` | `humanWorkflow` |
| `data-governance` | `dataGovernance` |
| `observability` | `observability` |
| `test-coverage` | `testing` |
| `rules` | `rules` |
| `behavior-composition` | `composition` |
| `batch` | `batch` |
| `errors` | `errors` |
| `projections` | `projections` |
| `evolution` | `evolution` |
| `quality` | `quality` |
| `custom-entrypoints` | `customEntrypoints` |

Every item in an aspect collection requires:

- `id`: stable ID;
- `name`: readable name;
- `evidenceRefs`: source-backed evidence;
- profile-specific fields below.

All keys ending in `Ref` or `Refs` inside `aspects` are DSL references and must resolve to a core or profile element. Use `sourcePointer`, `schemaPointer`, `metricName`, or another non-reference field for identifiers owned by external tools.

Reference local flow elements with qualified IDs: `<behaviorId>/<scenarioId>` for a scenario and `<behaviorId>/<scenarioId>/<nodeId>` for a node. Reference behavior bindings by their globally stable binding IDs.

For each standard profile, add a `modelAssessment.profileCoverage` entry with `ENABLED`, `NOT_APPLICABLE`, `UNKNOWN`, or `DEFERRED`. `DEFERRED` is allowed only when the observed fact is also recorded under `unmodeledContent`.

## Security

Use `aspects.security` for actors, roles, permissions, tenants, policies, and trust/data-access boundaries.

Collections:

- `actors`: require `kind` (`HUMAN`, `SERVICE`, `SYSTEM`, `ANONYMOUS`); optional `roleRefs`, `tenantRefs`, `credentialType`, `impersonatesActorRef`.
- `roles`: require `permissionRefs`; optional `tenantScoped`, `inheritsRoleRefs`.
- `permissions`: require `action`; optional `operationRefs`, `aggregateRefs`, `fieldSelectors`.
- `tenants`: require `tenantKey`; optional `isolation` (`SHARED`, `LOGICAL`, `PHYSICAL`), `parentTenantRef`.
- `policies`: require `effect` (`ALLOW`, `DENY`), `subjectRefs`, `condition`; optional `operationRefs`, `aggregateRefs`, `tenantRefs`, `fieldRules`, `priority`.
- `trustBoundaries`: require `sourceZone`, `targetZone`, `interactionRefs`; optional `requiredControls`.
- `dataAccessBoundaries`: require `dataElementRefs`, `subjectRefs`, `allowedPurposes`; optional `operationRefs`, `tenantRefs`.

Reference actors/policies from operations or behaviors with `actorRefs`, `policyRefs`, and `tenantRefs`.

## Contract evolution

Use `aspects.contractEvolution` while keeping the complete wire schema in OpenAPI, JSON Schema, protobuf, or AsyncAPI.

Collections:

- `contractVersions`: require `contractRef`, `version`, `status` (`ACTIVE`, `DEPRECATED`, `RETIRED`); optional `effectiveFrom`, `effectiveTo`, `supersedesRef`.
- `compatibilityPolicies`: require `contractRefs`, `mode` (`BACKWARD`, `FORWARD`, `FULL`, `NONE`), `rules`; optional `window`, `consumerRefs`.
- `serializationProfiles`: require `contractRefs`, `format`; optional `nullSemantics`, `defaultSemantics`, `unknownFieldPolicy`, `discriminator`, `mediaType`.
- `protocolMappings`: require `operationRef`, `contractRefs`, `mapping`; optional `pagination`, `streaming`, `multipart`, `binaryEncoding`.

Use contract fields only for business-relevant constraints; use these items for wire/version semantics.

## Consistency

Use `aspects.consistency` for local and distributed atomicity/concurrency facts.

Collections:

- `transactionScopes`: require `boundary`, `operationRefs`, `resourceRefs`, `atomicity`; optional `propagation`, `isolation`, `rollbackRules`, `aggregateRefs`.
- `concurrencyControls`: require `aggregateRefs`, `strategy` (`OPTIMISTIC`, `PESSIMISTIC`, `SERIALIZED`, `COMPARE_AND_SET`, `NONE`); optional `versionField`, `lockScope`, `conflictErrorRef`, `retryPolicyRef`.
- `atomicityGroups`: require `memberRefs`, `guarantee` (`ATOMIC`, `BEST_EFFORT`, `NON_ATOMIC`); optional `residualState`, `reconciliationRef`.
- `idempotencyPolicies`: require `operationRefs`, `keyExpression`, `scope`; optional `retention`, `duplicateOutcome`, `storeResourceRef`.

Reference transaction/atomicity semantics from scenarios or interactions with `transactionScopeRef` and `atomicityGroupRef`.

## Saga

Use `aspects.sagas` for long-running multi-party work and explicit compensation.

Collections:

- `sagaDefinitions`: require `behaviorRef`, `coordination` (`ORCHESTRATION`, `CHOREOGRAPHY`), `identityBinding`, `steps`, `terminalStates`; optional `ownerServiceRef`, `timeoutRef`.
- `checkpoints`: require `sagaRef`, `afterNodeRef`, `durability`; optional `resumeNodeRef`, `storedFields`.
- `compensationPolicies`: require `sagaRef`, `triggerConditions`, `ordering`; optional `maxAttempts`, `manualFallbackTaskRef`.

Each `steps` entry requires a forward `nodeRef`; use `compensationNodeRef` where compensation exists. Use `COMPENSATE` nodes for the actual inverse/mitigating action and a `COMPENSATED` outcome only when the modeled compensation reaches its declared terminal state.

## Temporal

Use `aspects.temporal` for explicit clocks, calendars, timers, and time rules.

Collections:

- `clocks`: require `kind` (`SYSTEM`, `BUSINESS`, `EVENT`, `TEST`); optional `zone`, `controllableInTests`.
- `calendars`: require `zone`, `workingDays`; optional `holidays`, `cutoffRules`.
- `temporalRules`: require `expression`, `clockRef`, `appliesToRefs`; optional `calendarRef`, `boundaryCases`, `violationErrorRef`.
- `timers`: require `startCondition`, `duration`, `expiryActionRef`; optional `clockRef`, `resetCondition`, `persistence`.
- `deadlines`: require `appliesToRefs`, `dueExpression`; optional `calendarRef`, `escalationRef`, `breachOutcomeRef`.

Use ISO-8601 duration/instant notation where possible and state inclusive/exclusive boundaries.

## Messaging

Use `aspects.messaging` for broker/stream semantics beyond a basic interaction.

Collections:

- `channels`: require `transport`, `address`, `messageContractRefs`; optional `partitionKey`, `retention`, `schemaRegistrySubject`.
- `consumerGroups`: require `channelRef`, `consumerServiceRefs`, `ackMode`; optional `offsetPolicy`, `maxInFlight`, `concurrency`.
- `deliveryPolicies`: require `interactionRefs`, `guarantee` (`AT_MOST_ONCE`, `AT_LEAST_ONCE`, `EXACTLY_ONCE_EFFECT`), `ordering`; optional `deduplicationRef`, `retryPolicyRef`.
- `deduplicationPolicies`: require `keyExpression`, `storeResourceRef`, `retention`; optional `duplicateOutcome`.
- `deadLetterPolicies`: require `channelRef`, `deadLetterChannelRef`, `routingConditions`; optional `replayPolicyRef`, `alertRef`.
- `replayPolicies`: require `channelRefs`, `startPosition`, `sideEffectPolicy`; optional `approvalPolicyRef`, `checkpointRef`.
- `streamWindows`: require `channelRef`, `kind`, `size`; optional `watermark`, `lateness`, `aggregationRuleRef`.

Model “exactly once” as `EXACTLY_ONCE_EFFECT` unless the infrastructure and application jointly prove stronger semantics.

## Resilience

Use `aspects.resilience` for complete degraded-mode behavior.

Collections:

- `retryPolicies`: require `maxAttempts`, `backoff`, `retryOn`; optional `jitter`, `exhaustedOutcomeRef`, `idempotencyPolicyRef`.
- `circuitBreakers`: require `interactionRefs`, `failureThreshold`, `openDuration`; optional `halfOpenCalls`, `fallbackRef`.
- `rateLimits`: require `appliesToRefs`, `limit`, `window`; optional `keyExpression`, `exceededErrorRef`.
- `bulkheads`: require `appliesToRefs`, `maxConcurrent`; optional `queueSize`, `rejectionErrorRef`.
- `backpressurePolicies`: require `appliesToRefs`, `strategy`; optional `bufferSize`, `dropOutcomeRef`.
- `fallbacks`: require `triggerConditions`, `actionRef`, `resultSemantics`; optional `stalenessLimit`, `degradedOutcomeRef`.
- `healthPolicies`: require `serviceRefs`, `readinessConditions`, `livenessConditions`; optional `dependencyRefs`.

Link policies to interactions/operations rather than copying numeric values into every flow node.

## Deployment

Use `aspects.deployment` for runtime topology, not logical service ownership.

Collections:

- `environments`: require `kind` (`LOCAL`, `TEST`, `STAGING`, `PRODUCTION`); optional `region`, `zone`, `configurationVariantRefs`.
- `deploymentUnits`: require `serviceRef`, `environmentRefs`, `runtime`; optional `replicas`, `region`, `zone`, `gatewayRefs`, `resourceRefs`.
- `resources`: require `kind` (`DATABASE`, `CACHE`, `BROKER`, `OBJECT_STORE`, `FILESYSTEM`, `SECRET_STORE`, `OTHER`), `ownerServiceRefs`; optional `technology`, `region`, `classificationRefs`.
- `networkZones`: require `trustLevel`; optional `allowedInteractionRefs`.
- `routes`: require `sourceRef`, `targetRef`, `environmentRefs`; optional `gatewayRef`, `discovery`, `failoverTargetRefs`.
- `gateways`: require `routeRefs`; optional `authPolicyRefs`, `rateLimitRefs`.

Never infer replicas, region, or failover from logical code alone; use deployment/configuration evidence.

## Configuration

Use `aspects.configuration` for environment and runtime behavior variants.

Collections:

- `configurationKeys`: require `sourcePointer`, `valueType`, `defaultValue`; optional `allowedValues`, `environmentOverrides`, `dynamic`, `secret`.
- `featureFlags`: require `keyRef`, `enabledBehaviorRefs`, `disabledBehaviorRefs`; optional `targetingRules`, `rollout`, `owner`.
- `configurationVariants`: require `assignments`, `appliesToRefs`; optional `environmentRefs`, `tenantRefs`, `validFrom`, `validTo`.
- `configurationConstraints`: require `keyRefs`, `condition`; optional `violationErrorRef`.

When a flag changes only one branch, link it to nodes/outcomes instead of duplicating an entire behavior.

## Human workflow

Use `aspects.humanWorkflow` for work that requires people, responsibility, or approval.

Collections:

- `taskTypes`: require `candidateRoleRefs`, `completionOperationRefs`; optional `formContractRef`, `slaRef`, `assignmentPolicyRef`.
- `assignmentPolicies`: require `taskTypeRefs`, `strategy`; optional `candidateActorRefs`, `candidateRoleRefs`, `tenantRefs`, `delegationAllowed`.
- `approvalPolicies`: require `appliesToRefs`, `approverRoleRefs`, `requiredApprovals`; optional `separationOfDuty`, `vetoRoleRefs`, `expiryRef`.
- `escalationPolicies`: require `taskTypeRefs`, `triggerRef`, `targetRoleRefs`; optional `repeat`, `maxEscalations`.
- `delegationPolicies`: require `delegatorRoleRefs`, `delegateRoleRefs`, `scope`; optional `validityRef`, `auditEventRef`.

Use `HUMAN_TASK` nodes with `humanTaskRef` for task creation/completion steps.

## Data governance

Use `aspects.dataGovernance` for data sensitivity, purpose, retention, and lineage.

Collections:

- `classifications`: require `level`, `handlingRules`; optional `jurisdiction`, `regulationRefs`.
- `dataElements`: require `sourcePointer`, `classificationRef`; optional `contractRef`, `aggregateRef`, `fieldPath`, `ownerServiceRef`.
- `purposePolicies`: require `dataElementRefs`, `allowedPurposes`; optional `consentRequired`, `legalBasis`.
- `retentionPolicies`: require `dataElementRefs`, `duration`, `terminalAction`; optional `startEventRef`, `legalHoldRuleRef`.
- `protectionPolicies`: require `dataElementRefs`, `controls`; optional `atRest`, `inTransit`, `masking`, `tokenization`.
- `lineageEdges`: require `fromRef`, `toRef`, `transformation`; optional `interactionRef`, `purpose`, `retentionPolicyRef`.
- `residencyPolicies`: require `dataElementRefs`, `allowedRegions`; optional `transferControls`.

Use field paths only against an authoritative referenced contract/schema.

## Observability

Use `aspects.observability` for operational assertions; keep ordinary debug logging filtered from behavior flows.

Collections:

- `signals`: require `kind` (`METRIC`, `LOG`, `TRACE`, `AUDIT`), `sourceRefs`, `signalName`; optional `attributes`, `correlationKey`, `sampling`.
- `slos`: require `serviceRefs`, `indicatorRef`, `target`, `window`; optional `errorBudget`, `behaviorRefs`.
- `alerts`: require `signalRefs`, `condition`, `severity`; optional `route`, `runbook`, `suppression`.
- `auditEvents`: require `eventName`, `actorRef`, `action`, `objectRefs`; optional `requiredFields`, `retentionPolicyRef`, `tamperProtection`.
- `traceRequirements`: require `interactionRefs`, `correlationBinding`; optional `requiredSpanNames`, `baggageFields`.

Reference signals from outcomes when an operational signal is part of the acceptance oracle.

## Test coverage

Use `aspects.testing` to turn test-oriented semantics into explicit test and coverage objects.

Collections:

- `fixtures`: require `aggregateStates`, `identityBindings`, `creationMode` (`API`, `DIRECT`, `SEED`, `EXTERNAL`); optional `setupOperationRefs`, `cleanup`, `constraints`.
- `stubs`: require `interactionRef`, `requestMatcher`, `response`; optional `latency`, `attemptSequence`, `assertions`.
- `testCases`: require `subjectRefs`, `fixtureRefs`, `steps`, `oracle`; optional `actorRefs`, `stubRefs`, `isolation`, `cleanup`, `tags`.
- `coverageClaims`: require `testCaseRefs`, `subjectRefs`, `dimension`, `status`, `evidenceRefs`; optional `denominatorKey`, `sourceDiscriminator`.
- `coverageReports`: require `scopeRefs`, `metrics`, `claimRefs`; optional `tool`, `artifactPath`, `revision`.

Allowed coverage dimensions:

- `OPERATION_ATTEMPT`
- `APPLICATION_REACH`
- `CONTEXT_VALID_SUCCESS`
- `REQUIRED_FLOW`
- `OUTCOME_ASSERTED`
- `FAILURE_DISCRIMINATOR`
- `STATE_TRANSITION`
- `INTERACTION_CONTRACT`

Allowed coverage status: `COVERED`, `PARTIAL`, `NOT_COVERED`, `UNKNOWN`.

A coverage claim must identify its denominator subject; code execution alone cannot satisfy a behavior outcome claim.

## Rules

Use `aspects.rules` for reusable, versioned business rules and decision tables.

Collections:

- `ruleSets`: require `version`, `effectiveFrom`, `ruleRefs`; optional `effectiveTo`, `jurisdiction`, `priorityPolicy`.
- `rules`: require `condition`, `result`; optional `inputRefs`, `outputRefs`, `priority`, `errorRef`.
- `decisionTables`: require `inputColumns`, `outputColumns`, `rows`, `hitPolicy`; optional `ruleSetRef`.
- `ruleEngineBindings`: require `ruleSetRef`, `sourcePointer`, `invocationNodeRefs`; optional `deploymentRef`.

Use `APPLY_RULE` nodes with `ruleRef` or `decisionTableRef`.

## Behavior composition

Use `aspects.composition` for reuse and dependencies among behaviors.

Collections:

- `behaviorLinks`: require `sourceBehaviorRef`, `targetBehaviorRef`, `relation` (`CALLS`, `REFINES`, `SPECIALIZES`, `DEPENDS_ON`, `PRECEDES`); optional `bindingRefs`, `condition`.
- `subflows`: require `ownerBehaviorRef`, `entryNodeRef`, `exitNodeRefs`, `nodeRefs`; optional `inputBindings`, `outputBindings`.
- `behaviorContracts`: require `behaviorRef`, `preconditions`, `postconditions`; optional `failureGuarantees`, `sideEffectSummary`.

Use `CALL_BEHAVIOR` nodes with `behaviorRef`; retain binding and outcome relationships so composition does not hide the concrete business chain.

## Batch

Use `aspects.batch` for bulk, streaming, and per-item semantics.

Collections:

- `batchDefinitions`: require `operationRef`, `itemIdentity`, `itemContractRef`, `processingPolicy`, `aggregationPolicy`; optional `chunkSize`, `parallelism`, `ordering`, `checkpointRef`.
- `checkpoints`: require `batchRef`, `positionExpression`, `persistence`; optional `resumePolicy`, `retention`.
- `itemOutcomePolicies`: require `batchRef`, `successOutcomeRef`, `failureErrorRefs`, `continueOnFailure`; optional `retryPolicyRef`, `compensationRef`.
- `backfillPolicies`: require `batchRef`, `selectionRule`, `idempotencyPolicyRef`; optional `approvalPolicyRef`, `rateLimitRef`.

Use `LOOP` for flow shape and this profile for item identities, checkpoints, and aggregation semantics.

## Errors

Use `aspects.errors` for reusable domain and transport failure semantics.

Collections:

- `errorTypes`: require `category` (`BUSINESS`, `CONFLICT`, `NOT_FOUND`, `POLICY`, `RETRYABLE`, `TECHNICAL`), `retryability`, `sourceDiscriminators`; optional `parentErrorRef`, `messageKey`, `detailsContractRef`.
- `errorMappings`: require `errorRef`, `boundaryRef`, `mapping`; optional `httpStatus`, `rpcStatus`, `eventContractRef`, `preservesCause`.
- `errorEquivalences`: require `memberErrorRefs`, `businessMeaning`; optional `canonicalErrorRef`.
- `recoveryMappings`: require `errorRefs`, `recoveryRef`; optional `terminalOutcomeRef`.

Behavior failures still record the concrete condition and failing node; reference `errorRef` to avoid merging by HTTP status.

## Projections

Use `aspects.projections` for read models, caches, and derived views.

Collections:

- `readModels`: require `ownerServiceRef`, `identityFields`, `sourceRefs`, `refreshTriggers`; optional `contractRef`, `storeResourceRef`, `lagExpectationRef`.
- `consistencyExpectations`: require `projectionRefs`, `kind` (`STRONG`, `READ_YOUR_WRITES`, `EVENTUAL`, `SNAPSHOT`); optional `maxLag`, `completionSignalRef`.
- `cachePolicies`: require `projectionRefs`, `keyExpression`, `invalidationTriggers`; optional `ttlRef`, `staleReadPolicy`.
- `reconciliationPolicies`: require `projectionRefs`, `sourceOfTruthRef`, `operationRef`; optional `scheduleRef`, `repairBehaviorRef`.

Reference projections from read operations and assertions instead of modeling projections as aggregates.

## Evolution

Use `aspects.evolution` to preserve identity and compatibility across regenerated models.

Collections:

- `elementChanges`: require `elementRef`, `changeType` (`ADDED`, `CHANGED`, `RENAMED`, `SPLIT`, `MERGED`, `DEPRECATED`, `REMOVED`), `revision`; optional `previousRef`, `replacementRefs`, `compatibilityImpact`.
- `aliases`: require `elementRef`, `previousIds`; optional `validUntil`.
- `migrationPlans`: require `fromVersion`, `toVersion`, `steps`; optional `affectedRefs`, `rollbackPlan`.
- `reviewRecords`: require `subjectRefs`, `decision`, `reviewer`, `revision`; optional `comments`, `confidenceBefore`, `confidenceAfter`.

Do not change a stable ID merely because a class, route ordering, or source file moved.

## Quality

Use `aspects.quality` for non-functional requirements and risk/compliance assertions.

Collections:

- `qualityRequirements`: require `category` (`PERFORMANCE`, `AVAILABILITY`, `ACCESSIBILITY`, `USABILITY`, `PORTABILITY`, `COST`, `ENERGY`, `COMPLIANCE`, `SECURITY`), `subjectRefs`, `measure`, `target`; optional `window`, `environmentRefs`, `verificationRef`.
- `riskControls`: require `risk`, `subjectRefs`, `controlRefs`; optional `likelihood`, `impact`, `residualRisk`.
- `complianceControls`: require `framework`, `controlId`, `subjectRefs`, `evidenceRefs`; optional `verificationRef`, `reviewFrequency`.

Keep these requirements separate from functional outcomes unless the business contract makes a threshold part of success.

## Custom entrypoints

Use `aspects.customEntrypoints` when an invocation boundary cannot be represented by a core operation kind.

Collections:

- `operationKinds`: require `kindName`, `invocationSemantics`, `requiredEntrypointFields`; optional `deliverySemantics`, `contractKinds`.
- `entrypointBindings`: require `operationRef`, `operationKindRef`, `context`; optional `platform`, `triggerContractRef`.

Typical candidates include database triggers, stored procedures, UI/device protocols, email/SMS ingestion, filesystem watchers, embedded library APIs, and specialized serverless triggers. Add a bounded custom kind instead of mislabeling it as `HTTP` or `INTERNAL`.

## Cross-Profile Rules

Apply these invariants:

1. Security policies reference the same actor/tenant context used by test cases.
2. Retry or replay requires an idempotency/deduplication policy when a repeated side effect is possible.
3. Saga compensation references forward and compensation nodes plus residual state.
4. Feature-flag variants identify affected nodes, behaviors, outcomes, or configuration assignments.
5. Human approval policies reference security roles and observable audit events where approval is regulated.
6. Data lineage across services references the same interactions and contracts as behavior flows.
7. SLO and alert subjects resolve to modeled services, operations, behaviors, interactions, or signals.
8. Coverage claims reference explicit test cases and a precise coverage dimension.
9. Batch partial failures use per-item outcome policies, not only a behavior-level `PARTIAL_FAILURE`.
10. Evolution aliases preserve mappings for test cases, coverage claims, and external consumers.
11. Quality targets state an environment/window when measurement depends on runtime conditions.
12. A profile may refine core meaning but must not contradict the source-backed core flow or outcome.
