#!/usr/bin/env python3
"""Validate core and standard-profile invariants of Business Behavior DSL 2.0."""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Iterable

from profile_validation import validate_profiles


REQUIRED_TOP_LEVEL = (
    "dslVersion",
    "profiles",
    "model",
    "analysisScope",
    "services",
    "contracts",
    "aggregates",
    "interactions",
    "behaviors",
    "evidence",
    "aspects",
    "modelAssessment",
)

OPERATION_KINDS = {
    "HTTP",
    "GRAPHQL",
    "RPC",
    "EVENT_CONSUMER",
    "EVENT_PRODUCER",
    "SCHEDULED_JOB",
    "TASK_HANDLER",
    "CLI",
    "INTERNAL",
    "CUSTOM",
}
CONTRACT_KINDS = {"REQUEST", "RESPONSE", "EVENT", "COMMAND", "ERROR", "SCALAR", "FILE", "STREAM"}
INTERACTION_MODES = {"SYNC", "EVENT", "TASK", "CALLBACK"}
TRIGGER_KINDS = {"OPERATION", "EVENT", "SCHEDULE", "MANUAL", "STATE_CHANGE"}
SCENARIO_TYPES = {"MAIN", "ALTERNATIVE", "FAILURE", "RECOVERY"}
NODE_KINDS = {
    "INVOKE",
    "ACTION",
    "VALIDATE",
    "DECISION",
    "STATE_CHANGE",
    "ASSERT",
    "PUBLISH_EVENT",
    "CONSUME_EVENT",
    "CREATE_TASK",
    "WAIT",
    "LOOP",
    "FORK",
    "JOIN",
    "CALL_BEHAVIOR",
    "HUMAN_TASK",
    "APPLY_RULE",
    "CHECKPOINT",
    "COMPENSATE",
    "RETURN",
}
EDGE_KINDS = {"SEQUENCE", "BRANCH", "ERROR", "LOOP", "FORK", "JOIN"}
OUTCOME_KINDS = {"SUCCESS", "ACCEPTED", "PARTIAL_FAILURE", "BUSINESS_FAILURE", "COMPENSATED"}
EVIDENCE_KINDS = {"SOURCE", "CONTRACT", "TEST", "MIGRATION", "CONFIG", "DOC", "COVERAGE"}
ORIGINS = {"EXTRACTED", "INFERRED", "MANUAL"}
CONFIDENCE = {"HIGH", "MEDIUM", "LOW"}
REVIEW_STATUS = {"UNREVIEWED", "CONFIRMED", "REJECTED"}
ASSESSMENT_STATUS = {"REPRESENTED", "PARTIAL", "NOT_REPRESENTED", "NOT_APPLICABLE", "UNKNOWN"}
PRIORITIES = {"HIGH", "MEDIUM", "LOW"}


class Validation:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, path: str, message: str) -> None:
        self.errors.append(f"{path}: {message}")

    def warn(self, path: str, message: str) -> None:
        self.warnings.append(f"{path}: {message}")

    def require_map(self, value: Any, path: str) -> dict[str, Any]:
        if not isinstance(value, dict):
            self.error(path, "must be a mapping")
            return {}
        return value

    def require_list(self, value: Any, path: str) -> list[Any]:
        if not isinstance(value, list):
            self.error(path, "must be a list")
            return []
        return value

    def require_fields(self, value: dict[str, Any], fields: Iterable[str], path: str) -> None:
        for field in fields:
            if field not in value or value[field] is None:
                self.error(f"{path}.{field}", "is required")

    def check_enum(self, value: Any, allowed: set[str], path: str) -> None:
        if value is not None and value not in allowed:
            self.error(path, f"must be one of {sorted(allowed)}, got {value!r}")


def load_document(path: Path) -> Any:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "YAML validation requires PyYAML. Use the bundled Codex Python runtime, "
            "install PyYAML in the active environment, or provide JSON."
        ) from exc
    return yaml.safe_load(text)


def item_id(item: Any) -> str | None:
    return item.get("id") if isinstance(item, dict) and isinstance(item.get("id"), str) else None


def build_index(items: list[Any], path: str, validation: Validation) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for index, raw in enumerate(items):
        item_path = f"{path}[{index}]"
        item = validation.require_map(raw, item_path)
        identifier = item_id(item)
        if not identifier:
            validation.error(f"{item_path}.id", "must be a non-empty string")
            continue
        if identifier in result:
            validation.error(f"{item_path}.id", f"duplicates {identifier!r}")
        else:
            result[identifier] = item
    return result


def check_refs(
    refs: Any,
    target: dict[str, Any],
    path: str,
    validation: Validation,
    *,
    allow_empty: bool = True,
) -> None:
    values = validation.require_list(refs, path)
    if not values and not allow_empty:
        validation.error(path, "must contain at least one reference")
    for index, ref in enumerate(values):
        if not isinstance(ref, str):
            validation.error(f"{path}[{index}]", "must be a string reference")
        elif ref not in target:
            validation.error(f"{path}[{index}]", f"unresolved reference {ref!r}")


def check_optional_ref(ref: Any, target: dict[str, Any], path: str, validation: Validation) -> None:
    if ref is None:
        return
    if not isinstance(ref, str):
        validation.error(path, "must be a string reference")
    elif ref not in target:
        validation.error(path, f"unresolved reference {ref!r}")


def check_evidence_refs(
    owner: dict[str, Any], path: str, evidence: dict[str, Any], validation: Validation, *, required: bool = True
) -> None:
    if "evidenceRefs" not in owner:
        if required:
            validation.error(f"{path}.evidenceRefs", "is required")
        return
    check_refs(owner.get("evidenceRefs"), evidence, f"{path}.evidenceRefs", validation, allow_empty=not required)


def reachable_nodes(entry: str, adjacency: dict[str, list[str]]) -> set[str]:
    reached: set[str] = set()
    queue: deque[str] = deque([entry])
    while queue:
        current = queue.popleft()
        if current in reached:
            continue
        reached.add(current)
        queue.extend(adjacency.get(current, []))
    return reached


CORE_PROFILE_REFERENCE_FIELDS = {
    "customOperationKindRef",
    "actorRefs",
    "policyRefs",
    "tenantRefs",
    "configurationKeyRefs",
    "featureFlagRefs",
    "configurationVariantRefs",
    "transactionScopeRef",
    "transactionScopeRefs",
    "atomicityGroupRef",
    "sagaRefs",
    "temporalRuleRefs",
    "resiliencePolicyRefs",
    "deliveryPolicyRefs",
    "traceRequirementRefs",
    "qualityRequirementRefs",
    "errorRef",
    "errorRefs",
    "projectionRef",
    "projectionRefs",
    "testCaseRefs",
    "humanTaskRef",
    "ruleRef",
    "decisionTableRef",
    "checkpointRef",
    "behaviorRef",
    "outcomeRef",
}


def is_src_path(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    normalized = value.rstrip("/")
    return normalized == "src" or normalized.startswith("src/")


def check_core_profile_refs(value: Any, path: str, all_ids: set[str], validation: Validation) -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}"
            if key in CORE_PROFILE_REFERENCE_FIELDS:
                refs = child if isinstance(child, list) else [child]
                for index, ref in enumerate(refs):
                    ref_path = f"{child_path}[{index}]" if isinstance(child, list) else child_path
                    if not isinstance(ref, str):
                        validation.error(ref_path, "must be a string reference")
                    elif ref not in all_ids:
                        validation.error(ref_path, f"unresolved core/profile reference {ref!r}")
            else:
                check_core_profile_refs(child, child_path, all_ids, validation)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            check_core_profile_refs(child, f"{path}[{index}]", all_ids, validation)


def validate_document(document: Any) -> Validation:
    v = Validation()
    root = v.require_map(document, "$" )
    for key in REQUIRED_TOP_LEVEL:
        if key not in root:
            v.error(f"$.{key}", "top-level key is required")

    if str(root.get("dslVersion")) != "2.0":
        v.error("$.dslVersion", "must be \"2.0\"")

    model = v.require_map(root.get("model"), "$.model")
    v.require_fields(model, ("id", "name"), "$.model")

    scope = v.require_map(root.get("analysisScope"), "$.analysisScope")
    v.require_fields(
        scope,
        ("repositories", "includedPaths", "excludedPaths", "entrypointKinds", "inputs", "missingInputs"),
        "$.analysisScope",
    )
    for field in ("repositories", "includedPaths", "excludedPaths", "entrypointKinds", "inputs", "missingInputs"):
        if field in scope:
            v.require_list(scope[field], f"$.analysisScope.{field}")
    for index, included_path in enumerate(scope.get("includedPaths", [])):
        if not is_src_path(included_path):
            v.error(f"$.analysisScope.includedPaths[{index}]", "must be src or a descendant of src/")

    services_list = v.require_list(root.get("services"), "$.services")
    contracts_list = v.require_list(root.get("contracts"), "$.contracts")
    aggregates_list = v.require_list(root.get("aggregates"), "$.aggregates")
    interactions_list = v.require_list(root.get("interactions"), "$.interactions")
    behaviors_list = v.require_list(root.get("behaviors"), "$.behaviors")
    evidence_list = v.require_list(root.get("evidence"), "$.evidence")

    services = build_index(services_list, "$.services", v)
    contracts = build_index(contracts_list, "$.contracts", v)
    aggregates = build_index(aggregates_list, "$.aggregates", v)
    interactions = build_index(interactions_list, "$.interactions", v)
    behaviors = build_index(behaviors_list, "$.behaviors", v)
    evidence = build_index(evidence_list, "$.evidence", v)

    operations: dict[str, dict[str, Any]] = {}
    operation_owner: dict[str, str] = {}
    for service_index, raw_service in enumerate(services_list):
        path = f"$.services[{service_index}]"
        service = v.require_map(raw_service, path)
        v.require_fields(service, ("id", "name", "kind", "domain", "operations", "evidenceRefs"), path)
        v.check_enum(service.get("kind"), {"OWNED", "EXTERNAL"}, f"{path}.kind")
        check_evidence_refs(service, path, evidence, v)
        for op_index, raw_op in enumerate(v.require_list(service.get("operations"), f"{path}.operations")):
            op_path = f"{path}.operations[{op_index}]"
            op = v.require_map(raw_op, op_path)
            v.require_fields(op, ("id", "name", "kind", "evidenceRefs"), op_path)
            op_identifier = item_id(op)
            if op_identifier:
                if op_identifier in operations:
                    v.error(f"{op_path}.id", f"duplicates operation {op_identifier!r}")
                else:
                    operations[op_identifier] = op
                    operation_owner[op_identifier] = str(service.get("id"))
            v.check_enum(op.get("kind"), OPERATION_KINDS, f"{op_path}.kind")
            if op.get("kind") == "CUSTOM" and not op.get("customOperationKindRef"):
                v.error(f"{op_path}.customOperationKindRef", "is required for CUSTOM operation")
            check_evidence_refs(op, op_path, evidence, v)
            check_optional_ref(op.get("requestContractRef"), contracts, f"{op_path}.requestContractRef", v)
            for field in ("responseContractRefs", "errorContractRefs"):
                if field in op:
                    check_refs(op[field], contracts, f"{op_path}.{field}", v)

    for index, raw_contract in enumerate(contracts_list):
        path = f"$.contracts[{index}]"
        contract = v.require_map(raw_contract, path)
        v.require_fields(contract, ("id", "name", "kind", "evidenceRefs"), path)
        v.check_enum(contract.get("kind"), CONTRACT_KINDS, f"{path}.kind")
        check_evidence_refs(contract, path, evidence, v)

    transitions: dict[str, dict[str, Any]] = {}
    transition_owner: dict[str, str] = {}
    invariants: dict[str, dict[str, Any]] = {}
    for index, raw_aggregate in enumerate(aggregates_list):
        path = f"$.aggregates[{index}]"
        aggregate = v.require_map(raw_aggregate, path)
        v.require_fields(
            aggregate,
            ("id", "name", "identityFields", "states", "invariants", "transitions", "evidenceRefs"),
            path,
        )
        aggregate_id = str(aggregate.get("id"))
        identity_fields = v.require_list(aggregate.get("identityFields"), f"{path}.identityFields")
        if not identity_fields:
            v.warn(f"{path}.identityFields", "aggregate has no stable identity field")
        states = v.require_list(aggregate.get("states"), f"{path}.states")
        state_set = {state for state in states if isinstance(state, str)}
        check_evidence_refs(aggregate, path, evidence, v)

        for inv_index, raw_invariant in enumerate(v.require_list(aggregate.get("invariants"), f"{path}.invariants")):
            inv_path = f"{path}.invariants[{inv_index}]"
            invariant = v.require_map(raw_invariant, inv_path)
            v.require_fields(invariant, ("id", "statement", "evidenceRefs"), inv_path)
            inv_id = item_id(invariant)
            if inv_id:
                if inv_id in invariants:
                    v.error(f"{inv_path}.id", f"duplicates invariant {inv_id!r}")
                else:
                    invariants[inv_id] = invariant
            check_evidence_refs(invariant, inv_path, evidence, v)

        for tr_index, raw_transition in enumerate(v.require_list(aggregate.get("transitions"), f"{path}.transitions")):
            tr_path = f"{path}.transitions[{tr_index}]"
            transition = v.require_map(raw_transition, tr_path)
            v.require_fields(transition, ("id", "from", "to", "triggerOperationRef", "effect", "evidenceRefs"), tr_path)
            tr_id = item_id(transition)
            if tr_id:
                if tr_id in transitions:
                    v.error(f"{tr_path}.id", f"duplicates transition {tr_id!r}")
                else:
                    transitions[tr_id] = transition
                    transition_owner[tr_id] = aggregate_id
            source_state = transition.get("from")
            target_state = transition.get("to")
            if source_state is not None and source_state not in state_set | {"ANY", "SAME"}:
                v.error(f"{tr_path}.from", f"state {source_state!r} is not declared on {aggregate_id!r}")
            if target_state is not None and target_state not in state_set | {"ANY", "SAME"}:
                v.error(f"{tr_path}.to", f"state {target_state!r} is not declared on {aggregate_id!r}")
            check_optional_ref(transition.get("triggerOperationRef"), operations, f"{tr_path}.triggerOperationRef", v)
            check_evidence_refs(transition, tr_path, evidence, v)

    for index, raw_interaction in enumerate(interactions_list):
        path = f"$.interactions[{index}]"
        interaction = v.require_map(raw_interaction, path)
        v.require_fields(
            interaction,
            ("id", "name", "callerServiceRef", "calleeServiceRef", "mode", "transport", "evidenceRefs"),
            path,
        )
        check_optional_ref(interaction.get("callerServiceRef"), services, f"{path}.callerServiceRef", v)
        check_optional_ref(interaction.get("calleeServiceRef"), services, f"{path}.calleeServiceRef", v)
        v.check_enum(interaction.get("mode"), INTERACTION_MODES, f"{path}.mode")
        check_optional_ref(interaction.get("targetOperationRef"), operations, f"{path}.targetOperationRef", v)
        if not interaction.get("targetOperationRef") and not interaction.get("targetHint"):
            v.error(path, "requires targetOperationRef or targetHint")
        target_ref = interaction.get("targetOperationRef")
        callee_ref = interaction.get("calleeServiceRef")
        if isinstance(target_ref, str) and isinstance(callee_ref, str):
            owner = operation_owner.get(target_ref)
            if owner and owner != callee_ref:
                v.error(f"{path}.targetOperationRef", f"operation belongs to {owner!r}, not callee {callee_ref!r}")
        check_optional_ref(interaction.get("requestContractRef"), contracts, f"{path}.requestContractRef", v)
        if "responseContractRefs" in interaction:
            check_refs(interaction["responseContractRefs"], contracts, f"{path}.responseContractRefs", v)
        check_evidence_refs(interaction, path, evidence, v)

    scenario_nodes_by_behavior: dict[str, dict[str, set[str]]] = defaultdict(dict)
    qualified_flow_ids: set[str] = set()
    outcomes_global: dict[str, dict[str, Any]] = {}
    bindings_global: dict[str, dict[str, Any]] = {}
    for behavior_index, raw_behavior in enumerate(behaviors_list):
        path = f"$.behaviors[{behavior_index}]"
        behavior = v.require_map(raw_behavior, path)
        v.require_fields(
            behavior,
            (
                "id",
                "name",
                "goal",
                "trigger",
                "serviceScope",
                "aggregateScope",
                "stateChain",
                "scenarios",
                "outcomes",
                "evidenceRefs",
                "confidence",
            ),
            path,
        )
        behavior_id = str(behavior.get("id"))
        v.check_enum(behavior.get("confidence"), CONFIDENCE, f"{path}.confidence")
        check_evidence_refs(behavior, path, evidence, v)
        check_refs(behavior.get("serviceScope"), services, f"{path}.serviceScope", v, allow_empty=False)
        check_refs(behavior.get("aggregateScope"), aggregates, f"{path}.aggregateScope", v)
        if "invariantRefs" in behavior:
            check_refs(behavior["invariantRefs"], invariants, f"{path}.invariantRefs", v)

        trigger = v.require_map(behavior.get("trigger"), f"{path}.trigger")
        v.require_fields(trigger, ("kind",), f"{path}.trigger")
        v.check_enum(trigger.get("kind"), TRIGGER_KINDS, f"{path}.trigger.kind")
        if trigger.get("kind") == "OPERATION":
            if "operationRef" not in trigger:
                v.error(f"{path}.trigger.operationRef", "is required for OPERATION trigger")
            check_optional_ref(trigger.get("operationRef"), operations, f"{path}.trigger.operationRef", v)

        for pre_index, raw_precondition in enumerate(v.require_list(behavior.get("preconditions", []), f"{path}.preconditions")):
            pre_path = f"{path}.preconditions[{pre_index}]"
            precondition = v.require_map(raw_precondition, pre_path)
            v.require_fields(precondition, ("id", "statement", "evidenceRefs"), pre_path)
            if "setupOperationRefs" in precondition:
                check_refs(precondition["setupOperationRefs"], operations, f"{pre_path}.setupOperationRefs", v)
            check_evidence_refs(precondition, pre_path, evidence, v)

        for binding_index, raw_binding in enumerate(v.require_list(behavior.get("bindings", []), f"{path}.bindings")):
            binding_path = f"{path}.bindings[{binding_index}]"
            binding = v.require_map(raw_binding, binding_path)
            v.require_fields(binding, ("id", "from", "to", "meaning", "evidenceRefs"), binding_path)
            binding_id = item_id(binding)
            if binding_id:
                if binding_id in bindings_global:
                    v.error(f"{binding_path}.id", f"duplicates global binding ID {binding_id!r}")
                else:
                    bindings_global[binding_id] = binding
            check_evidence_refs(binding, binding_path, evidence, v)

        scenarios_list = v.require_list(behavior.get("scenarios"), f"{path}.scenarios")
        scenarios = build_index(scenarios_list, f"{path}.scenarios", v)
        if not any(s.get("type") == "MAIN" for s in scenarios.values()):
            v.warn(f"{path}.scenarios", "behavior has no MAIN scenario")

        behavior_interaction_services: set[str] = set()
        scenario_transition_refs: dict[str, list[str]] = {}
        for scenario_index, raw_scenario in enumerate(scenarios_list):
            scenario_path = f"{path}.scenarios[{scenario_index}]"
            scenario = v.require_map(raw_scenario, scenario_path)
            v.require_fields(scenario, ("id", "name", "type", "entryNode", "nodes", "edges"), scenario_path)
            v.check_enum(scenario.get("type"), SCENARIO_TYPES, f"{scenario_path}.type")

            nodes_list = v.require_list(scenario.get("nodes"), f"{scenario_path}.nodes")
            nodes = build_index(nodes_list, f"{scenario_path}.nodes", v)
            scenario_id = str(scenario.get("id"))
            scenario_nodes_by_behavior[behavior_id][scenario_id] = set(nodes)
            scenario_transition_refs[scenario_id] = [
                str(node["transitionRef"])
                for node in nodes.values()
                if node.get("kind") == "STATE_CHANGE" and node.get("transitionRef")
            ]
            qualified_flow_ids.add(f"{behavior_id}/{scenario_id}")
            qualified_flow_ids.update(f"{behavior_id}/{scenario_id}/{node_id}" for node_id in nodes)
            entry = scenario.get("entryNode")
            if entry not in nodes:
                v.error(f"{scenario_path}.entryNode", f"unresolved node {entry!r}")

            for node_index, raw_node in enumerate(nodes_list):
                node_path = f"{scenario_path}.nodes[{node_index}]"
                node = v.require_map(raw_node, node_path)
                v.require_fields(node, ("id", "kind", "evidenceRefs"), node_path)
                v.check_enum(node.get("kind"), NODE_KINDS, f"{node_path}.kind")
                check_optional_ref(node.get("operationRef"), operations, f"{node_path}.operationRef", v)
                check_optional_ref(node.get("interactionRef"), interactions, f"{node_path}.interactionRef", v)
                check_optional_ref(node.get("aggregateRef"), aggregates, f"{node_path}.aggregateRef", v)
                check_optional_ref(node.get("transitionRef"), transitions, f"{node_path}.transitionRef", v)
                check_optional_ref(node.get("invariantRef"), invariants, f"{node_path}.invariantRef", v)
                if node.get("transitionRef") and node.get("aggregateRef"):
                    tr_owner = transition_owner.get(str(node.get("transitionRef")))
                    if tr_owner and tr_owner != node.get("aggregateRef"):
                        v.error(
                            f"{node_path}.transitionRef",
                            f"transition belongs to {tr_owner!r}, not {node.get('aggregateRef')!r}",
                        )
                interaction_ref = node.get("interactionRef")
                if isinstance(interaction_ref, str) and interaction_ref in interactions:
                    interaction = interactions[interaction_ref]
                    for field in ("callerServiceRef", "calleeServiceRef"):
                        ref = interaction.get(field)
                        if isinstance(ref, str):
                            behavior_interaction_services.add(ref)
                if node.get("kind") == "STATE_CHANGE" and not node.get("aggregateRef"):
                    v.error(f"{node_path}.aggregateRef", "is required for STATE_CHANGE")
                if node.get("kind") == "DECISION" and not node.get("condition"):
                    v.warn(f"{node_path}.condition", "DECISION should state its business condition")
                if node.get("kind") == "CALL_BEHAVIOR" and not node.get("behaviorRef"):
                    v.error(f"{node_path}.behaviorRef", "is required for CALL_BEHAVIOR")
                if node.get("kind") == "HUMAN_TASK" and not node.get("humanTaskRef"):
                    v.error(f"{node_path}.humanTaskRef", "is required for HUMAN_TASK")
                if node.get("kind") == "APPLY_RULE" and not (node.get("ruleRef") or node.get("decisionTableRef")):
                    v.error(node_path, "APPLY_RULE requires ruleRef or decisionTableRef")
                if node.get("kind") == "CHECKPOINT" and not node.get("checkpointRef"):
                    v.error(f"{node_path}.checkpointRef", "is required for CHECKPOINT")
                if node.get("kind") == "COMPENSATE":
                    compensated = node.get("compensationForNodeRef")
                    if not compensated:
                        v.error(f"{node_path}.compensationForNodeRef", "is required for COMPENSATE")
                    elif compensated not in nodes:
                        v.error(f"{node_path}.compensationForNodeRef", f"unresolved local node {compensated!r}")
                check_evidence_refs(node, node_path, evidence, v)

            adjacency: dict[str, list[str]] = defaultdict(list)
            outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
            edges = v.require_list(scenario.get("edges"), f"{scenario_path}.edges")
            for edge_index, raw_edge in enumerate(edges):
                edge_path = f"{scenario_path}.edges[{edge_index}]"
                edge = v.require_map(raw_edge, edge_path)
                v.require_fields(edge, ("from", "to"), edge_path)
                source = edge.get("from")
                target = edge.get("to")
                if source not in nodes:
                    v.error(f"{edge_path}.from", f"unresolved node {source!r}")
                if target not in nodes:
                    v.error(f"{edge_path}.to", f"unresolved node {target!r}")
                if source in nodes and target in nodes:
                    adjacency[str(source)].append(str(target))
                    outgoing[str(source)].append(edge)
                v.check_enum(edge.get("kind"), EDGE_KINDS, f"{edge_path}.kind")

            if isinstance(entry, str) and entry in nodes:
                reached = reachable_nodes(entry, adjacency)
                for missing in sorted(set(nodes) - reached):
                    v.error(f"{scenario_path}.nodes", f"node {missing!r} is unreachable from entry {entry!r}")
            for node_id, node in nodes.items():
                if node.get("kind") == "DECISION" and len(outgoing.get(node_id, [])) > 1:
                    for edge in outgoing[node_id]:
                        if not edge.get("when"):
                            v.warn(f"{scenario_path}.edges", f"branch from DECISION {node_id!r} has no when condition")
                if node.get("kind") not in {"RETURN"} and not outgoing.get(node_id):
                    v.warn(f"{scenario_path}.nodes[{node_id}]", "non-RETURN terminal node should be intentional")

        declared_scope = set(v.require_list(behavior.get("serviceScope"), f"{path}.serviceScope"))
        missing_scope = behavior_interaction_services - declared_scope
        if missing_scope:
            v.error(f"{path}.serviceScope", f"missing interaction services {sorted(missing_scope)}")

        outcomes_list = v.require_list(behavior.get("outcomes"), f"{path}.outcomes")
        outcomes = build_index(outcomes_list, f"{path}.outcomes", v)
        for outcome_id, outcome_item in outcomes.items():
            if outcome_id in outcomes_global:
                v.error(f"{path}.outcomes", f"duplicates global outcome ID {outcome_id!r}")
            else:
                outcomes_global[outcome_id] = outcome_item
        if not outcomes_list:
            v.error(f"{path}.outcomes", "must contain at least one outcome")
        for outcome_index, raw_outcome in enumerate(outcomes_list):
            outcome_path = f"{path}.outcomes[{outcome_index}]"
            outcome = v.require_map(raw_outcome, outcome_path)
            v.require_fields(outcome, ("id", "kind", "scenarioRefs", "result", "observable", "evidenceRefs"), outcome_path)
            v.check_enum(outcome.get("kind"), OUTCOME_KINDS, f"{outcome_path}.kind")
            check_refs(outcome.get("scenarioRefs"), scenarios, f"{outcome_path}.scenarioRefs", v, allow_empty=False)
            check_evidence_refs(outcome, outcome_path, evidence, v)
            failure = outcome.get("failure")
            if outcome.get("kind") in {"BUSINESS_FAILURE", "PARTIAL_FAILURE", "COMPENSATED"}:
                if not isinstance(failure, dict):
                    v.warn(f"{outcome_path}.failure", "failure/compensation outcome should include concrete discriminator metadata")
                else:
                    v.require_fields(
                        failure,
                        ("failingNodeRef", "sourceDiscriminator", "violatedRule", "condition"),
                        f"{outcome_path}.failure",
                    )
                    referenced_scenarios = outcome.get("scenarioRefs", [])
                    valid_nodes: set[str] = set()
                    if isinstance(referenced_scenarios, list):
                        for scenario_ref in referenced_scenarios:
                            valid_nodes.update(scenario_nodes_by_behavior[behavior_id].get(str(scenario_ref), set()))
                    if failure.get("failingNodeRef") not in valid_nodes:
                        v.error(
                            f"{outcome_path}.failure.failingNodeRef",
                            "must reference a node in one of outcome.scenarioRefs",
                        )

        state_chain = v.require_map(behavior.get("stateChain"), f"{path}.stateChain")
        v.require_fields(state_chain, ("initial", "paths"), f"{path}.stateChain")
        initial_states = v.require_map(state_chain.get("initial"), f"{path}.stateChain.initial")
        aggregate_scope = set(v.require_list(behavior.get("aggregateScope"), f"{path}.aggregateScope"))
        for aggregate_ref, state in initial_states.items():
            if aggregate_ref not in aggregates:
                v.error(f"{path}.stateChain.initial.{aggregate_ref}", "references an unknown aggregate")
                continue
            if aggregate_ref not in aggregate_scope:
                v.error(f"{path}.stateChain.initial.{aggregate_ref}", "aggregate is missing from behavior.aggregateScope")
            declared_states = set(v.require_list(aggregates[aggregate_ref].get("states"), f"aggregate {aggregate_ref}.states"))
            if state not in declared_states:
                v.error(f"{path}.stateChain.initial.{aggregate_ref}", f"state {state!r} is not declared by the aggregate")

        state_paths = v.require_list(state_chain.get("paths"), f"{path}.stateChain.paths")
        if not state_paths:
            v.error(f"{path}.stateChain.paths", "must contain at least one state-transition path")
        seen_state_scenarios: set[str] = set()
        total_transitions = 0
        for state_path_index, raw_state_path in enumerate(state_paths):
            state_path_location = f"{path}.stateChain.paths[{state_path_index}]"
            state_path = v.require_map(raw_state_path, state_path_location)
            v.require_fields(state_path, ("scenarioRef", "transitionRefs", "outcomeRef"), state_path_location)
            scenario_ref = state_path.get("scenarioRef")
            if scenario_ref not in scenarios:
                v.error(f"{state_path_location}.scenarioRef", f"unresolved scenario {scenario_ref!r}")
            elif scenario_ref in seen_state_scenarios:
                v.error(f"{state_path_location}.scenarioRef", f"duplicates state path for scenario {scenario_ref!r}")
            else:
                seen_state_scenarios.add(str(scenario_ref))

            path_transitions = v.require_list(state_path.get("transitionRefs"), f"{state_path_location}.transitionRefs")
            total_transitions += len(path_transitions)
            for transition_index, transition_ref in enumerate(path_transitions):
                transition_location = f"{state_path_location}.transitionRefs[{transition_index}]"
                if transition_ref not in transitions:
                    v.error(transition_location, f"unresolved transition {transition_ref!r}")
                    continue
                owner = transition_owner.get(str(transition_ref))
                if owner not in aggregate_scope:
                    v.error(transition_location, f"transition aggregate {owner!r} is missing from behavior.aggregateScope")
            if scenario_ref in scenario_transition_refs and path_transitions != scenario_transition_refs[scenario_ref]:
                v.error(
                    f"{state_path_location}.transitionRefs",
                    f"must match STATE_CHANGE node order {scenario_transition_refs[scenario_ref]!r}",
                )

            outcome_ref = state_path.get("outcomeRef")
            if outcome_ref not in outcomes:
                v.error(f"{state_path_location}.outcomeRef", f"unresolved behavior outcome {outcome_ref!r}")
            elif scenario_ref not in outcomes[outcome_ref].get("scenarioRefs", []):
                v.error(
                    f"{state_path_location}.outcomeRef",
                    f"outcome {outcome_ref!r} does not reference scenario {scenario_ref!r}",
                )
        if total_transitions == 0:
            v.error(
                f"{path}.stateChain.paths",
                "BusinessBehavior requires at least one aggregate transition; keep pure reads as Operations",
            )

    for index, raw_ev in enumerate(evidence_list):
        path = f"$.evidence[{index}]"
        ev = v.require_map(raw_ev, path)
        v.require_fields(ev, ("id", "kind", "location", "origin", "claim", "confidence", "reviewStatus"), path)
        v.check_enum(ev.get("kind"), EVIDENCE_KINDS, f"{path}.kind")
        v.check_enum(ev.get("origin"), ORIGINS, f"{path}.origin")
        v.check_enum(ev.get("confidence"), CONFIDENCE, f"{path}.confidence")
        v.check_enum(ev.get("reviewStatus"), REVIEW_STATUS, f"{path}.reviewStatus")
        location = v.require_map(ev.get("location"), f"{path}.location")
        v.require_fields(location, ("path",), f"{path}.location")
        if location.get("path") and not is_src_path(location.get("path")):
            v.error(f"{path}.location.path", "evidence path must be src or a descendant of src/")
        if ev.get("origin") == "INFERRED" and ev.get("confidence") == "HIGH":
            v.warn(path, "INFERRED evidence with HIGH confidence needs explicit corroboration")

    assessment = v.require_map(root.get("modelAssessment"), "$.modelAssessment")
    v.require_fields(
        assessment,
        ("profileCoverage", "concerns", "unmodeledContent", "unsupportedExpectedCapabilities", "unresolvedQuestions"),
        "$.modelAssessment",
    )
    concerns_list = v.require_list(assessment.get("concerns"), "$.modelAssessment.concerns")
    build_index(concerns_list, "$.modelAssessment.concerns", v)
    gap_categories: set[str] = set()
    for index, raw_concern in enumerate(concerns_list):
        path = f"$.modelAssessment.concerns[{index}]"
        concern = v.require_map(raw_concern, path)
        v.require_fields(concern, ("id", "category", "status", "summary", "evidenceRefs"), path)
        v.check_enum(concern.get("status"), ASSESSMENT_STATUS, f"{path}.status")
        check_evidence_refs(concern, path, evidence, v, required=False)

    gaps_list = v.require_list(assessment.get("unmodeledContent"), "$.modelAssessment.unmodeledContent")
    build_index(gaps_list, "$.modelAssessment.unmodeledContent", v)
    for index, raw_gap in enumerate(gaps_list):
        path = f"$.modelAssessment.unmodeledContent[{index}]"
        gap = v.require_map(raw_gap, path)
        v.require_fields(
            gap,
            (
                "id",
                "category",
                "observedFact",
                "reason",
                "impact",
                "recommendedAction",
                "priority",
                "evidenceRefs",
            ),
            path,
        )
        v.check_enum(gap.get("priority"), PRIORITIES, f"{path}.priority")
        check_evidence_refs(gap, path, evidence, v)
        if isinstance(gap.get("category"), str):
            gap_categories.add(gap["category"])

    for index, raw_concern in enumerate(concerns_list):
        concern = raw_concern if isinstance(raw_concern, dict) else {}
        if concern.get("status") in {"PARTIAL", "NOT_REPRESENTED"}:
            category = concern.get("category")
            if category not in gap_categories:
                v.warn(
                    f"$.modelAssessment.concerns[{index}]",
                    "PARTIAL/NOT_REPRESENTED concern has no unmodeledContent item with the same category",
                )

    v.require_list(assessment.get("unsupportedExpectedCapabilities"), "$.modelAssessment.unsupportedExpectedCapabilities")
    v.require_list(assessment.get("unresolvedQuestions"), "$.modelAssessment.unresolvedQuestions")

    core_ids = (
        set(services)
        | set(operations)
        | set(contracts)
        | set(aggregates)
        | set(invariants)
        | set(transitions)
        | set(interactions)
        | set(behaviors)
        | set(outcomes_global)
        | set(bindings_global)
        | set(evidence)
        | qualified_flow_ids
    )
    profile_elements = validate_profiles(root, core_ids, evidence, v)
    all_ids = core_ids | set(profile_elements)
    for top_key in ("services", "contracts", "aggregates", "interactions", "behaviors"):
        check_core_profile_refs(root.get(top_key), f"$.{top_key}", all_ids, v)

    if not services:
        v.warn("$.services", "model contains no services")
    if not operations:
        v.warn("$.services[].operations", "model contains no operations")
    if not behaviors:
        v.warn("$.behaviors", "model contains no business behaviors")
    if not evidence:
        v.error("$.evidence", "model must contain evidence")

    return v


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate core/profile structure, references, flow reachability, evidence, and gap reporting for DSL v2.0."
    )
    parser.add_argument("dsl_file", type=Path, help="Path to a .yaml, .yml, or .json DSL file")
    parser.add_argument(
        "--strict-warnings",
        action="store_true",
        help="Return a non-zero exit status when warnings remain",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.dsl_file.is_file():
        print(f"ERROR: file not found: {args.dsl_file}", file=sys.stderr)
        return 2
    try:
        document = load_document(args.dsl_file)
    except Exception as exc:  # Give one actionable parser/dependency error.
        print(f"ERROR: could not load {args.dsl_file}: {exc}", file=sys.stderr)
        return 2

    result = validate_document(document)
    for message in result.errors:
        print(f"ERROR {message}")
    for message in result.warnings:
        print(f"WARN  {message}")

    print(
        f"Validation complete: {len(result.errors)} error(s), "
        f"{len(result.warnings)} warning(s)."
    )
    if result.errors or (args.strict_warnings and result.warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
