"""Validation helpers for Business Behavior DSL 2.0 standard profiles."""

from __future__ import annotations

from typing import Any


PROFILE_TO_ASPECT = {
    "security": "security",
    "contract-evolution": "contractEvolution",
    "consistency": "consistency",
    "saga": "sagas",
    "temporal": "temporal",
    "messaging": "messaging",
    "resilience": "resilience",
    "deployment": "deployment",
    "configuration": "configuration",
    "human-workflow": "humanWorkflow",
    "data-governance": "dataGovernance",
    "observability": "observability",
    "test-coverage": "testing",
    "rules": "rules",
    "behavior-composition": "composition",
    "batch": "batch",
    "errors": "errors",
    "projections": "projections",
    "evolution": "evolution",
    "quality": "quality",
    "custom-entrypoints": "customEntrypoints",
}

STANDARD_PROFILES = tuple(PROFILE_TO_ASPECT)
PROFILE_COVERAGE_STATUS = {"ENABLED", "NOT_APPLICABLE", "UNKNOWN", "DEFERRED"}

# Every aspect collection item also requires id, name, and evidenceRefs.
PROFILE_COLLECTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "security": {
        "actors": ("kind",),
        "roles": ("permissionRefs",),
        "permissions": ("action",),
        "tenants": ("tenantKey",),
        "policies": ("effect", "subjectRefs", "condition"),
        "trustBoundaries": ("sourceZone", "targetZone", "interactionRefs"),
        "dataAccessBoundaries": ("dataElementRefs", "subjectRefs", "allowedPurposes"),
    },
    "contractEvolution": {
        "contractVersions": ("contractRef", "version", "status"),
        "compatibilityPolicies": ("contractRefs", "mode", "rules"),
        "serializationProfiles": ("contractRefs", "format"),
        "protocolMappings": ("operationRef", "contractRefs", "mapping"),
    },
    "consistency": {
        "transactionScopes": ("boundary", "operationRefs", "resourceRefs", "atomicity"),
        "concurrencyControls": ("aggregateRefs", "strategy"),
        "atomicityGroups": ("memberRefs", "guarantee"),
        "idempotencyPolicies": ("operationRefs", "keyExpression", "scope"),
    },
    "sagas": {
        "sagaDefinitions": ("behaviorRef", "coordination", "identityBinding", "steps", "terminalStates"),
        "checkpoints": ("sagaRef", "afterNodeRef", "durability"),
        "compensationPolicies": ("sagaRef", "triggerConditions", "ordering"),
    },
    "temporal": {
        "clocks": ("kind",),
        "calendars": ("zone", "workingDays"),
        "temporalRules": ("expression", "clockRef", "appliesToRefs"),
        "timers": ("startCondition", "duration", "expiryActionRef"),
        "deadlines": ("appliesToRefs", "dueExpression"),
    },
    "messaging": {
        "channels": ("transport", "address", "messageContractRefs"),
        "consumerGroups": ("channelRef", "consumerServiceRefs", "ackMode"),
        "deliveryPolicies": ("interactionRefs", "guarantee", "ordering"),
        "deduplicationPolicies": ("keyExpression", "storeResourceRef", "retention"),
        "deadLetterPolicies": ("channelRef", "deadLetterChannelRef", "routingConditions"),
        "replayPolicies": ("channelRefs", "startPosition", "sideEffectPolicy"),
        "streamWindows": ("channelRef", "kind", "size"),
    },
    "resilience": {
        "retryPolicies": ("maxAttempts", "backoff", "retryOn"),
        "circuitBreakers": ("interactionRefs", "failureThreshold", "openDuration"),
        "rateLimits": ("appliesToRefs", "limit", "window"),
        "bulkheads": ("appliesToRefs", "maxConcurrent"),
        "backpressurePolicies": ("appliesToRefs", "strategy"),
        "fallbacks": ("triggerConditions", "actionRef", "resultSemantics"),
        "healthPolicies": ("serviceRefs", "readinessConditions", "livenessConditions"),
    },
    "deployment": {
        "environments": ("kind",),
        "deploymentUnits": ("serviceRef", "environmentRefs", "runtime"),
        "resources": ("kind", "ownerServiceRefs"),
        "networkZones": ("trustLevel",),
        "routes": ("sourceRef", "targetRef", "environmentRefs"),
        "gateways": ("routeRefs",),
    },
    "configuration": {
        "configurationKeys": ("sourcePointer", "valueType", "defaultValue"),
        "featureFlags": ("keyRef", "enabledBehaviorRefs", "disabledBehaviorRefs"),
        "configurationVariants": ("assignments", "appliesToRefs"),
        "configurationConstraints": ("keyRefs", "condition"),
    },
    "humanWorkflow": {
        "taskTypes": ("candidateRoleRefs", "completionOperationRefs"),
        "assignmentPolicies": ("taskTypeRefs", "strategy"),
        "approvalPolicies": ("appliesToRefs", "approverRoleRefs", "requiredApprovals"),
        "escalationPolicies": ("taskTypeRefs", "triggerRef", "targetRoleRefs"),
        "delegationPolicies": ("delegatorRoleRefs", "delegateRoleRefs", "scope"),
    },
    "dataGovernance": {
        "classifications": ("level", "handlingRules"),
        "dataElements": ("sourcePointer", "classificationRef"),
        "purposePolicies": ("dataElementRefs", "allowedPurposes"),
        "retentionPolicies": ("dataElementRefs", "duration", "terminalAction"),
        "protectionPolicies": ("dataElementRefs", "controls"),
        "lineageEdges": ("fromRef", "toRef", "transformation"),
        "residencyPolicies": ("dataElementRefs", "allowedRegions"),
    },
    "observability": {
        "signals": ("kind", "sourceRefs", "signalName"),
        "slos": ("serviceRefs", "indicatorRef", "target", "window"),
        "alerts": ("signalRefs", "condition", "severity"),
        "auditEvents": ("eventName", "actorRef", "action", "objectRefs"),
        "traceRequirements": ("interactionRefs", "correlationBinding"),
    },
    "testing": {
        "fixtures": ("aggregateStates", "identityBindings", "creationMode"),
        "stubs": ("interactionRef", "requestMatcher", "response"),
        "testCases": ("subjectRefs", "fixtureRefs", "steps", "oracle"),
        "coverageClaims": ("testCaseRefs", "subjectRefs", "dimension", "status"),
        "coverageReports": ("scopeRefs", "metrics", "claimRefs"),
    },
    "rules": {
        "ruleSets": ("version", "effectiveFrom", "ruleRefs"),
        "rules": ("condition", "result"),
        "decisionTables": ("inputColumns", "outputColumns", "rows", "hitPolicy"),
        "ruleEngineBindings": ("ruleSetRef", "sourcePointer", "invocationNodeRefs"),
    },
    "composition": {
        "behaviorLinks": ("sourceBehaviorRef", "targetBehaviorRef", "relation"),
        "subflows": ("ownerBehaviorRef", "entryNodeRef", "exitNodeRefs", "nodeRefs"),
        "behaviorContracts": ("behaviorRef", "preconditions", "postconditions"),
    },
    "batch": {
        "batchDefinitions": ("operationRef", "itemIdentity", "itemContractRef", "processingPolicy", "aggregationPolicy"),
        "checkpoints": ("batchRef", "positionExpression", "persistence"),
        "itemOutcomePolicies": ("batchRef", "successOutcomeRef", "failureErrorRefs", "continueOnFailure"),
        "backfillPolicies": ("batchRef", "selectionRule", "idempotencyPolicyRef"),
    },
    "errors": {
        "errorTypes": ("category", "retryability", "sourceDiscriminators"),
        "errorMappings": ("errorRef", "boundaryRef", "mapping"),
        "errorEquivalences": ("memberErrorRefs", "businessMeaning"),
        "recoveryMappings": ("errorRefs", "recoveryRef"),
    },
    "projections": {
        "readModels": ("ownerServiceRef", "identityFields", "sourceRefs", "refreshTriggers"),
        "consistencyExpectations": ("projectionRefs", "kind"),
        "cachePolicies": ("projectionRefs", "keyExpression", "invalidationTriggers"),
        "reconciliationPolicies": ("projectionRefs", "sourceOfTruthRef", "operationRef"),
    },
    "evolution": {
        "elementChanges": ("elementRef", "changeType", "revision"),
        "aliases": ("elementRef", "previousIds"),
        "migrationPlans": ("fromVersion", "toVersion", "steps"),
        "reviewRecords": ("subjectRefs", "decision", "reviewer", "revision"),
    },
    "quality": {
        "qualityRequirements": ("category", "subjectRefs", "measure", "target"),
        "riskControls": ("risk", "subjectRefs", "controlRefs"),
        "complianceControls": ("framework", "controlId", "subjectRefs"),
    },
    "customEntrypoints": {
        "operationKinds": ("kindName", "invocationSemantics", "requiredEntrypointFields"),
        "entrypointBindings": ("operationRef", "operationKindRef", "context"),
    },
}

PROFILE_ENUMS: dict[tuple[str, str, str], set[str]] = {
    ("security", "actors", "kind"): {"HUMAN", "SERVICE", "SYSTEM", "ANONYMOUS"},
    ("security", "tenants", "isolation"): {"SHARED", "LOGICAL", "PHYSICAL"},
    ("security", "policies", "effect"): {"ALLOW", "DENY"},
    ("contractEvolution", "contractVersions", "status"): {"ACTIVE", "DEPRECATED", "RETIRED"},
    ("contractEvolution", "compatibilityPolicies", "mode"): {"BACKWARD", "FORWARD", "FULL", "NONE"},
    ("consistency", "concurrencyControls", "strategy"): {"OPTIMISTIC", "PESSIMISTIC", "SERIALIZED", "COMPARE_AND_SET", "NONE"},
    ("consistency", "atomicityGroups", "guarantee"): {"ATOMIC", "BEST_EFFORT", "NON_ATOMIC"},
    ("sagas", "sagaDefinitions", "coordination"): {"ORCHESTRATION", "CHOREOGRAPHY"},
    ("temporal", "clocks", "kind"): {"SYSTEM", "BUSINESS", "EVENT", "TEST"},
    ("messaging", "deliveryPolicies", "guarantee"): {"AT_MOST_ONCE", "AT_LEAST_ONCE", "EXACTLY_ONCE_EFFECT"},
    ("deployment", "environments", "kind"): {"LOCAL", "TEST", "STAGING", "PRODUCTION"},
    ("deployment", "resources", "kind"): {"DATABASE", "CACHE", "BROKER", "OBJECT_STORE", "FILESYSTEM", "SECRET_STORE", "OTHER"},
    ("testing", "fixtures", "creationMode"): {"API", "DIRECT", "SEED", "EXTERNAL"},
    ("testing", "coverageClaims", "dimension"): {
        "OPERATION_ATTEMPT", "APPLICATION_REACH", "CONTEXT_VALID_SUCCESS", "REQUIRED_FLOW",
        "OUTCOME_ASSERTED", "FAILURE_DISCRIMINATOR", "STATE_TRANSITION", "INTERACTION_CONTRACT",
    },
    ("testing", "coverageClaims", "status"): {"COVERED", "PARTIAL", "NOT_COVERED", "UNKNOWN"},
    ("composition", "behaviorLinks", "relation"): {"CALLS", "REFINES", "SPECIALIZES", "DEPENDS_ON", "PRECEDES"},
    ("errors", "errorTypes", "category"): {"BUSINESS", "CONFLICT", "NOT_FOUND", "POLICY", "RETRYABLE", "TECHNICAL"},
    ("projections", "consistencyExpectations", "kind"): {"STRONG", "READ_YOUR_WRITES", "EVENTUAL", "SNAPSHOT"},
    ("evolution", "elementChanges", "changeType"): {"ADDED", "CHANGED", "RENAMED", "SPLIT", "MERGED", "DEPRECATED", "REMOVED"},
    ("quality", "qualityRequirements", "category"): {"PERFORMANCE", "AVAILABILITY", "ACCESSIBILITY", "USABILITY", "PORTABILITY", "COST", "ENERGY", "COMPLIANCE", "SECURITY"},
}

# These names end with Ref/Refs but point into an external authority or source location.
NON_DSL_REFERENCE_FIELDS = {
    "schemaRef",
    "sourcePointer",
    "schemaPointer",
    "artifactPath",
    "sourceDiscriminators",
}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _check_reference_value(value: Any, path: str, all_ids: set[str], validation: Any) -> None:
    values = value if isinstance(value, list) else [value]
    for index, reference in enumerate(values):
        ref_path = f"{path}[{index}]" if isinstance(value, list) else path
        if not isinstance(reference, str):
            validation.error(ref_path, "must be a string reference")
        elif reference not in all_ids:
            validation.error(ref_path, f"unresolved profile/core reference {reference!r}")


def _walk_profile_refs(value: Any, path: str, all_ids: set[str], evidence: dict[str, Any], validation: Any) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key == "evidenceRefs":
                refs = validation.require_list(child, child_path)
                for index, ref in enumerate(refs):
                    if not isinstance(ref, str) or ref not in evidence:
                        validation.error(f"{child_path}[{index}]", f"unresolved evidence reference {ref!r}")
            elif key not in NON_DSL_REFERENCE_FIELDS and (key.endswith("Ref") or key.endswith("Refs")):
                _check_reference_value(child, child_path, all_ids, validation)
            else:
                _walk_profile_refs(child, child_path, all_ids, evidence, validation)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            _walk_profile_refs(child, f"{path}[{index}]", all_ids, evidence, validation)


def validate_profiles(root: dict[str, Any], core_ids: set[str], evidence: dict[str, Any], validation: Any) -> dict[str, dict[str, Any]]:
    profiles = validation.require_list(root.get("profiles"), "$.profiles")
    if "core" not in profiles:
        validation.error("$.profiles", "must include 'core'")
    if len(profiles) != len(set(str(profile) for profile in profiles)):
        validation.error("$.profiles", "contains duplicate profile names")
    for index, profile in enumerate(profiles):
        if profile != "core" and profile not in PROFILE_TO_ASPECT:
            validation.error(f"$.profiles[{index}]", f"unknown standard profile {profile!r}")

    enabled = {profile for profile in profiles if profile in PROFILE_TO_ASPECT}
    aspects = validation.require_map(root.get("aspects"), "$.aspects")
    expected_aspects = {PROFILE_TO_ASPECT[profile] for profile in enabled}
    for aspect_key in sorted(expected_aspects - set(aspects)):
        validation.error(f"$.aspects.{aspect_key}", "is required by the enabled profile")
    for aspect_key in sorted(set(aspects) - expected_aspects):
        profile = next((name for name, key in PROFILE_TO_ASPECT.items() if key == aspect_key), None)
        if profile:
            validation.error(f"$.aspects.{aspect_key}", f"requires top-level profile {profile!r}")
        else:
            validation.error(f"$.aspects.{aspect_key}", "is not a standard DSL 2.0 aspect key")

    profile_elements: dict[str, dict[str, Any]] = {}
    item_paths: dict[str, str] = {}
    for aspect_key, raw_section in aspects.items():
        section_path = f"$.aspects.{aspect_key}"
        section = validation.require_map(raw_section, section_path)
        allowed_collections = PROFILE_COLLECTIONS.get(aspect_key, {})
        if not section:
            validation.warn(section_path, "enabled aspect contains no profile elements")
        for collection_name, raw_items in section.items():
            collection_path = f"{section_path}.{collection_name}"
            if collection_name not in allowed_collections:
                validation.error(collection_path, "is not a declared collection for this standard profile")
                continue
            items = validation.require_list(raw_items, collection_path)
            required = ("id", "name", "evidenceRefs") + allowed_collections[collection_name]
            for index, raw_item in enumerate(items):
                item_path = f"{collection_path}[{index}]"
                item = validation.require_map(raw_item, item_path)
                validation.require_fields(item, required, item_path)
                identifier = item.get("id")
                if not isinstance(identifier, str) or not identifier:
                    validation.error(f"{item_path}.id", "must be a non-empty string")
                elif identifier in core_ids or identifier in profile_elements:
                    validation.error(f"{item_path}.id", f"duplicates core/profile ID {identifier!r}")
                else:
                    profile_elements[identifier] = item
                    item_paths[identifier] = item_path
                enum_values = PROFILE_ENUMS.get((aspect_key, collection_name, "kind"))
                if enum_values:
                    validation.check_enum(item.get("kind"), enum_values, f"{item_path}.kind")
                for enum_key in ("status", "effect", "mode", "strategy", "guarantee", "coordination", "creationMode", "dimension", "relation", "category", "changeType", "isolation"):
                    values = PROFILE_ENUMS.get((aspect_key, collection_name, enum_key))
                    if values:
                        validation.check_enum(item.get(enum_key), values, f"{item_path}.{enum_key}")

    all_ids = core_ids | set(profile_elements)
    for identifier, item in profile_elements.items():
        _walk_profile_refs(item, item_paths[identifier], all_ids, evidence, validation)

    assessment = validation.require_map(root.get("modelAssessment"), "$.modelAssessment")
    coverage_items = validation.require_list(assessment.get("profileCoverage"), "$.modelAssessment.profileCoverage")
    coverage_by_profile: dict[str, dict[str, Any]] = {}
    for index, raw_item in enumerate(coverage_items):
        path = f"$.modelAssessment.profileCoverage[{index}]"
        item = validation.require_map(raw_item, path)
        validation.require_fields(item, ("profile", "status", "reason", "evidenceRefs"), path)
        profile = item.get("profile")
        if profile not in PROFILE_TO_ASPECT:
            validation.error(f"{path}.profile", f"must be a standard profile, got {profile!r}")
            continue
        if profile in coverage_by_profile:
            validation.error(f"{path}.profile", f"duplicates profile coverage for {profile!r}")
        else:
            coverage_by_profile[profile] = item
        validation.check_enum(item.get("status"), PROFILE_COVERAGE_STATUS, f"{path}.status")
        refs = validation.require_list(item.get("evidenceRefs"), f"{path}.evidenceRefs")
        for ref_index, ref in enumerate(refs):
            if not isinstance(ref, str) or ref not in evidence:
                validation.error(f"{path}.evidenceRefs[{ref_index}]", f"unresolved evidence reference {ref!r}")
        if item.get("status") == "ENABLED" and not refs:
            validation.error(f"{path}.evidenceRefs", "ENABLED profile requires evidence")
        if item.get("status") == "UNKNOWN" and not str(item.get("reason", "")).strip():
            validation.error(f"{path}.reason", "UNKNOWN profile must identify missing evidence")

    missing_coverage = set(STANDARD_PROFILES) - set(coverage_by_profile)
    for profile in sorted(missing_coverage):
        validation.error("$.modelAssessment.profileCoverage", f"missing standard profile {profile!r}")

    assessment_enabled = {profile for profile, item in coverage_by_profile.items() if item.get("status") == "ENABLED"}
    if assessment_enabled != enabled:
        validation.error(
            "$.modelAssessment.profileCoverage",
            f"ENABLED set {sorted(assessment_enabled)} does not match top-level profiles {sorted(enabled)}",
        )

    gaps = _as_list(assessment.get("unmodeledContent"))
    for profile, item in coverage_by_profile.items():
        if item.get("status") != "DEFERRED":
            continue
        aspect_key = PROFILE_TO_ASPECT[profile]
        matched = any(
            isinstance(gap, dict)
            and (gap.get("proposedExtension") == profile or gap.get("category") in {profile, aspect_key})
            for gap in gaps
        )
        if not matched:
            validation.error(
                "$.modelAssessment.unmodeledContent",
                f"DEFERRED profile {profile!r} requires a matching gap item",
            )

    return profile_elements
