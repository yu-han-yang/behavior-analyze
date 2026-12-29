#!/usr/bin/env python3
"""Validate typed Source Fact Card V2 calibration documents.

V2 validates relations rather than treating populated fields as proof.  In
particular it closes synchronous execution paths, checks per-instance state
chains, keeps boundary calls atomic, and models commit/partial-effect semantics.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import yaml

from source_analysis import source_model


ROOT_KINDS = {"HTTP", "EVENT_CONSUMER", "TASK_DO", "TASK_COMPLETION", "SCHEDULER"}
NODE_KINDS = {
    "READ", "VALIDATE", "COMPUTE", "MUTATION", "INTERACTION", "TASK_ENQUEUE",
    "EVENT_PUBLISH", "RETURN", "THROW", "CATCH", "COMMIT_BOUNDARY", "ASYNC_BOUNDARY",
}
CALL_KINDS = {
    "ROOT", "LOCAL_CALL", "SERVICE_CALL", "REPOSITORY_CALL", "REMOTE_CALL",
    "FRAMEWORK_CALLBACK", "OPERATION_RETURN", "EXCEPTION_TERMINAL", "TRANSACTION", "ASYNC_HANDOFF",
}
EDGE_KINDS = {"SYNC", "ASYNC", "SUCCESS", "FAILURE", "BRANCH", "LOOP"}
WRITE_MECHANISMS = {
    "REPOSITORY_SAVE", "REPOSITORY_DELETE", "DIRTY_CHECKING", "COLLECTION_ADD",
    "COLLECTION_REMOVE", "COLLECTION_CLEAR", "TASK_PERSIST", "EVENT_APPEND",
}
PERSISTENCE_MECHANISMS = WRITE_MECHANISMS | {"JPA_ENTITY", "NONE_EXTERNAL_ONLY"}
TRANSACTION_KINDS = {"DATABASE_TRANSACTION", "NO_TRANSACTION", "REMOTE_BOUNDARY", "ASYNC_TRANSACTION"}
OUTCOMES = {"SUCCESS", "BUSINESS_FAILURE", "TECHNICAL_FAILURE", "RECOVERED", "PARTIAL_FAILURE", "NO_OP"}
COMMIT_DISPOSITIONS = {"COMMITTED", "FULL_ROLLBACK", "PARTIAL_COMMIT", "NO_LOCAL_CHANGE", "ASYNC_ACCEPTED"}
OBSERVATION_BOUNDARIES = {"PERSISTENCE", "REMOTE_BOUNDARY", "ASYNC_BOUNDARY", "BUSINESS_RETURN", "EXCEPTION_TERMINAL"}
OPERATION_KINDS = {"HTTP_ENDPOINT", "TOPIC", "TASK_TYPE", "EVENT_TYPE", "RPC", "DATABASE_OPERATION"}
TRANSPORTS = {"HTTP", "KAFKA", "TASK", "GRPC", "DATABASE", "IN_PROCESS"}
ALT_KINDS = {
    "IF", "ELSE", "WHEN", "NULL", "NON_NULL", "EMPTY", "NON_EMPTY", "TRY", "CATCH",
    "EARLY_RETURN", "FEATURE_ENABLED", "FEATURE_DISABLED", "LOOP_ZERO", "LOOP_ONE", "LOOP_MANY",
}
FAILURE_POSITIONS = {"BEFORE_FIRST", "FIRST_ITEM", "MIDDLE_ITEM", "LAST_ITEM", "AFTER_ALL"}
PLACEHOLDER = re.compile(r"^(?:CURRENT|REQUESTED|SOURCE|DERIVED|CONCRETE)_(?:.+)$|_OR_|^(?:ANY|UNKNOWN|UNSPECIFIED)$")
COMPOSITE_OPERATION = re.compile(r"(?:\bthen\b|\band\b|\+|,|;|POST\s*.*GET|GET\s*.*POST)", re.I)
LOCATION = re.compile(r"(src/.+?):(\d+)(?:-(\d+))?")


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, location: str, message: str) -> None:
        self.errors.append(f"{location}: {message}")

    def warning(self, location: str, message: str) -> None:
        self.warnings.append(f"{location}: {message}")


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _required(value: Any, fields: Iterable[str], location: str, result: ValidationResult) -> None:
    if not isinstance(value, dict):
        result.error(location, "must be a mapping")
        return
    for name in fields:
        if name not in value:
            result.error(f"{location}.{name}", "required field is missing")


def _unique(items: list[Any], key: str, location: str, result: ValidationResult) -> dict[str, dict[str, Any]]:
    output: dict[str, dict[str, Any]] = {}
    if not isinstance(items, list):
        result.error(location, "must be a list")
        return output
    for index, item in enumerate(items):
        item_location = f"{location}[{index}]"
        if not isinstance(item, dict):
            result.error(item_location, "must be a mapping")
            continue
        identity = item.get(key)
        if not isinstance(identity, str) or not identity:
            result.error(f"{item_location}.{key}", "must be a non-empty string")
        elif identity in output:
            result.error(f"{item_location}.{key}", f"duplicate id {identity!r}")
        else:
            output[identity] = item
    return output


def _source_slice(project_root: Path, value: Any, location: str, result: ValidationResult) -> str | None:
    match = LOCATION.fullmatch(str(value))
    if not match:
        result.error(location, "sourceLocation must be src/path:start[-end]")
        return None
    path = project_root / match.group(1)
    if not path.is_file():
        result.error(location, f"source path does not exist: {match.group(1)}")
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start, end = int(match.group(2)), int(match.group(3) or match.group(2))
    if start < 1 or end < start or end > len(lines):
        result.error(location, f"invalid source range {start}-{end}; file has {len(lines)} lines")
        return None
    return "\n".join(lines[start - 1:end])


def _source_symbol(project_root: Path, model: Any, value: Any, location: str, result: ValidationResult) -> None:
    if not isinstance(value, str) or "#" not in value:
        result.error(location, "sourceSymbol must use src/path#symbol")
        return
    path_text, symbol = value.split("#", 1)
    path = project_root / path_text
    if not path_text.startswith("src/") or not path.is_file():
        result.error(location, f"source path does not exist: {path_text}")
        return
    if model.declarations_for_evidence(value):
        return
    text = path.read_text(encoding="utf-8")
    if not re.search(rf"\b(?:class|interface|object|enum\s+class)\s+{re.escape(symbol)}\b", text):
        result.error(location, f"symbol is not source-locatable: {value}")


def _bindings(value: Any, location: str, result: ValidationResult) -> set[str]:
    names: set[str] = set()
    if not isinstance(value, list):
        result.error(location, "must be a list of typed value bindings")
        return names
    for index, binding in enumerate(value):
        where = f"{location}[{index}]"
        if not isinstance(binding, dict):
            result.error(where, "must be a mapping")
            continue
        name = binding.get("name")
        expression = binding.get("expression")
        if not isinstance(name, str) or not name:
            result.error(f"{where}.name", "must be non-empty")
        elif name in names:
            result.error(f"{where}.name", f"duplicate binding {name!r}")
        else:
            names.add(name)
        if not isinstance(expression, str) or not expression:
            result.error(f"{where}.expression", "must be non-empty")
    return names


def _reachable(start: str, target: str, adjacency: dict[str, set[str]]) -> bool:
    queue = deque([start])
    seen = {start}
    while queue:
        node = queue.popleft()
        if node == target:
            return True
        for following in adjacency.get(node, set()):
            if following not in seen:
                seen.add(following)
                queue.append(following)
    return False


def _canonical(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _canonical(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_canonical(item) for item in value]
    return value


def compute_equivalence_signature(
    scenario: dict[str, Any],
    nodes: dict[str, dict[str, Any]],
    writes: dict[str, dict[str, Any]],
    interactions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    ordered = list(scenario.get("orderedNodeRefs", []))
    ordered_set = set(ordered)
    write_refs = [ref for ref, item in writes.items() if item.get("nodeRef") in ordered_set]
    interaction_refs = list(scenario.get("interactionRefs", []))
    task_nodes = [ref for ref in ordered if nodes.get(ref, {}).get("kind") == "TASK_ENQUEUE"]
    returned_values = [
        binding.get("name")
        for ref in ordered
        if nodes.get(ref, {}).get("kind") == "RETURN"
        for binding in _list(nodes.get(ref, {}).get("outputs"))
        if isinstance(binding, dict) and binding.get("name")
    ]
    recovery_refs = sorted(
        str(_dict(interactions.get(ref, {}).get("recoveryBehavior")).get("interactionRef"))
        for ref in interaction_refs
        if _dict(interactions.get(ref, {}).get("recoveryBehavior")).get("interactionRef")
    )
    return {
        "aggregateWriteRefs": write_refs,
        "interactionRefs": interaction_refs,
        "orderedNodeRefs": ordered,
        "transactionSegmentRefs": list(scenario.get("transactionSegmentRefs", [])),
        "commitDisposition": scenario.get("commitDisposition"),
        "outcome": scenario.get("outcome"),
        "partialEffects": list(scenario.get("partialEffects", [])),
        "instanceRefs": sorted({writes[ref].get("instanceRef") for ref in write_refs}),
        "recoveryRefs": recovery_refs,
        "taskNodeRefs": task_nodes,
        "returnedValues": returned_values,
        "loopProgress": [
            {
                "loopRef": item.get("loopRef"),
                "failurePosition": item.get("failurePosition"),
                "completedItemCount": item.get("completedItemCount"),
                "completedItemEffects": item.get("completedItemEffects", []),
            }
            for item in _list(scenario.get("loopBindings")) if isinstance(item, dict)
        ],
    }


def validate_document(document: dict[str, Any], project_root: Path, *, strict: bool = False) -> ValidationResult:
    result = ValidationResult()
    if not isinstance(document, dict):
        result.error("document", "must be a mapping")
        return result
    _required(
        document,
        [
            "schemaVersion", "artifactKind", "projectRef", "sourceRevision", "releaseGate", "status", "verification",
            "operationRoots", "executionNodes", "executionEdges", "branchConditions", "aggregateCatalog",
            "aggregateReads", "aggregateWrites", "interactions", "transactionSegments", "loops",
            "behaviorTargets", "scenarioPartitions", "unresolved",
        ],
        "document",
        result,
    )
    if str(document.get("schemaVersion")) != "2.0":
        result.error("schemaVersion", "must be '2.0'")
    if document.get("artifactKind") != "SOURCE_FACT_CARD_CALIBRATION_SET_V2":
        result.error("artifactKind", "must be SOURCE_FACT_CARD_CALIBRATION_SET_V2")
    if document.get("releaseGate") != "NOT_GROUND_TRUTH":
        result.error("releaseGate", "V2 calibration must remain NOT_GROUND_TRUTH")
    if document.get("status") not in {"SOURCE_VERIFIED", "PARTIALLY_VERIFIED"}:
        result.error("status", "must be SOURCE_VERIFIED or PARTIALLY_VERIFIED")

    model = source_model(str(project_root.resolve()))
    roots = _unique(_list(document.get("operationRoots")), "operationRef", "operationRoots", result)
    nodes = _unique(_list(document.get("executionNodes")), "id", "executionNodes", result)
    edges = _unique(_list(document.get("executionEdges")), "id", "executionEdges", result)
    branches = _unique(_list(document.get("branchConditions")), "id", "branchConditions", result)
    aggregates = _unique(_list(document.get("aggregateCatalog")), "aggregateRef", "aggregateCatalog", result)
    reads = _unique(_list(document.get("aggregateReads")), "id", "aggregateReads", result)
    writes = _unique(_list(document.get("aggregateWrites")), "id", "aggregateWrites", result)
    interactions = _unique(_list(document.get("interactions")), "id", "interactions", result)
    segments = _unique(_list(document.get("transactionSegments")), "id", "transactionSegments", result)
    loops = _unique(_list(document.get("loops")), "id", "loops", result)
    behaviors = _unique(_list(document.get("behaviorTargets")), "id", "behaviorTargets", result)
    scenarios = _unique(_list(document.get("scenarioPartitions")), "id", "scenarioPartitions", result)
    for name, values in (
        ("operationRoots", roots), ("executionNodes", nodes), ("executionEdges", edges),
        ("branchConditions", branches), ("aggregateCatalog", aggregates), ("aggregateWrites", writes),
        ("transactionSegments", segments), ("behaviorTargets", behaviors), ("scenarioPartitions", scenarios),
    ):
        if not values:
            result.error(name, "must be a non-empty typed collection")

    primary_ids: dict[str, str] = {}
    for namespace, index in (
        ("operationRoots", roots), ("executionNodes", nodes), ("executionEdges", edges),
        ("branchConditions", branches), ("aggregateReads", reads), ("aggregateWrites", writes),
        ("interactions", interactions), ("transactionSegments", segments), ("loops", loops),
        ("behaviorTargets", behaviors), ("scenarioPartitions", scenarios),
    ):
        for identity in index:
            if identity in primary_ids:
                result.error(namespace, f"id {identity!r} also appears in {primary_ids[identity]}; ids are globally unique")
            primary_ids[identity] = namespace

    all_values: set[str] = set()
    for index, root in enumerate(_list(document.get("operationRoots"))):
        where = f"operationRoots[{index}]"
        _required(root, ["operationRef", "kind", "sourceSymbol", "sourceLocation", "inputBindings", "frameworkLifecycle", "triggerCondition", "entryNodeRef"], where, result)
        if not isinstance(root, dict):
            continue
        if root.get("kind") not in ROOT_KINDS:
            result.error(f"{where}.kind", f"must be one of {sorted(ROOT_KINDS)}")
        if not isinstance(root.get("frameworkLifecycle"), dict) or not root.get("frameworkLifecycle"):
            result.error(f"{where}.frameworkLifecycle", "must describe the framework lifecycle")
        if not isinstance(root.get("triggerCondition"), str) or not root.get("triggerCondition"):
            result.error(f"{where}.triggerCondition", "must be non-empty")
        _source_symbol(project_root, model, root.get("sourceSymbol"), f"{where}.sourceSymbol", result)
        _source_slice(project_root, root.get("sourceLocation"), f"{where}.sourceLocation", result)
        all_values |= _bindings(root.get("inputBindings"), f"{where}.inputBindings", result)
        if root.get("entryNodeRef") not in nodes:
            result.error(f"{where}.entryNodeRef", f"unknown execution node {root.get('entryNodeRef')!r}")
        if root.get("kind") == "TASK_COMPLETION":
            for field_name in ("predecessorOperationRef", "activationCondition", "doTaskCommitRequirement", "retryRelation"):
                if not root.get(field_name):
                    result.error(f"{where}.{field_name}", "TASK_COMPLETION must declare doTask causality")
            predecessor = roots.get(root.get("predecessorOperationRef"))
            if predecessor is None or predecessor.get("kind") != "TASK_DO":
                result.error(f"{where}.predecessorOperationRef", "must reference a TASK_DO operation")

    for index, node in enumerate(_list(document.get("executionNodes"))):
        where = f"executionNodes[{index}]"
        _required(node, ["id", "kind", "sourceSymbol", "sourceLocation", "callKind", "transactionSegmentRef", "loopRef", "branchRef", "inputs", "outputs"], where, result)
        if not isinstance(node, dict):
            continue
        if node.get("kind") not in NODE_KINDS:
            result.error(f"{where}.kind", f"must be one of {sorted(NODE_KINDS)}")
        if node.get("callKind") not in CALL_KINDS:
            result.error(f"{where}.callKind", f"must be one of {sorted(CALL_KINDS)}")
        _source_symbol(project_root, model, node.get("sourceSymbol"), f"{where}.sourceSymbol", result)
        _source_slice(project_root, node.get("sourceLocation"), f"{where}.sourceLocation", result)
        all_values |= _bindings(node.get("inputs"), f"{where}.inputs", result)
        all_values |= _bindings(node.get("outputs"), f"{where}.outputs", result)
        if node.get("loopRef") is not None and node.get("loopRef") not in loops:
            result.error(f"{where}.loopRef", f"unknown loop {node.get('loopRef')!r}")
        if node.get("branchRef") is not None and node.get("branchRef") not in branches:
            result.error(f"{where}.branchRef", f"unknown branch {node.get('branchRef')!r}")

    adjacency: dict[str, set[str]] = defaultdict(set)
    outgoing: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, edge in enumerate(_list(document.get("executionEdges"))):
        where = f"executionEdges[{index}]"
        _required(edge, ["id", "from", "to", "kind", "conditionRef", "sourceLocation", "valueBindings"], where, result)
        if not isinstance(edge, dict):
            continue
        if edge.get("from") not in nodes or edge.get("to") not in nodes:
            result.error(where, "from and to must reference executionNodes")
            continue
        if edge.get("kind") not in EDGE_KINDS:
            result.error(f"{where}.kind", f"must be one of {sorted(EDGE_KINDS)}")
        _source_slice(project_root, edge.get("sourceLocation"), f"{where}.sourceLocation", result)
        _bindings(edge.get("valueBindings"), f"{where}.valueBindings", result)
        adjacency[edge["from"]].add(edge["to"])
        outgoing[edge["from"]].append(edge)

    root_reach: dict[str, set[str]] = {}
    for root_ref, root in roots.items():
        entry = root.get("entryNodeRef")
        root_reach[root_ref] = {node_id for node_id in nodes if isinstance(entry, str) and _reachable(entry, node_id, adjacency)}

    alternatives: dict[str, tuple[str, dict[str, Any]]] = {}
    evidence_owners: dict[tuple[str, str], str] = {}
    for index, branch in enumerate(_list(document.get("branchConditions"))):
        where = f"branchConditions[{index}]"
        _required(branch, ["id", "operationRootRef", "expression", "sourceLocation", "alternatives", "exhaustiveness", "mutuallyExclusive", "affectedNodes"], where, result)
        if not isinstance(branch, dict):
            continue
        root_ref = branch.get("operationRootRef")
        if root_ref not in roots:
            result.error(f"{where}.operationRootRef", f"unknown operation root {root_ref!r}")
        source_text = _source_slice(project_root, branch.get("sourceLocation"), f"{where}.sourceLocation", result)
        expression = branch.get("expression")
        if not isinstance(expression, str) or not expression:
            result.error(f"{where}.expression", "must be non-empty")
        elif source_text is not None and re.sub(r"\s+", " ", expression).strip() not in re.sub(r"\s+", " ", source_text):
            result.error(f"{where}.expression", "expression is not present at sourceLocation")
        ownership_key = (str(branch.get("sourceLocation")), str(expression))
        if ownership_key in evidence_owners and evidence_owners[ownership_key] != root_ref:
            result.error(where, "the same branch evidence is reused across Operations")
        evidence_owners[ownership_key] = str(root_ref)
        affected = _list(branch.get("affectedNodes"))
        for node_ref in affected:
            if node_ref not in nodes:
                result.error(f"{where}.affectedNodes", f"unknown node {node_ref!r}")
            elif root_ref in roots and node_ref not in root_reach.get(str(root_ref), set()):
                result.error(f"{where}.affectedNodes", f"node {node_ref!r} is outside operation {root_ref!r}")
        alts = _list(branch.get("alternatives"))
        if len(alts) < 2:
            result.error(f"{where}.alternatives", "must contain at least two alternatives")
        if branch.get("exhaustiveness") not in {"SOURCE_EXHAUSTIVE", "PARTIAL"}:
            result.error(f"{where}.exhaustiveness", "must be SOURCE_EXHAUSTIVE or PARTIAL")
        if not isinstance(branch.get("mutuallyExclusive"), bool):
            result.error(f"{where}.mutuallyExclusive", "must be boolean")
        for alt_index, alt in enumerate(alts):
            alt_where = f"{where}.alternatives[{alt_index}]"
            _required(alt, ["id", "kind", "condition", "nodeRefs", "disposition", "scenarioRefs", "exclusionReason"], alt_where, result)
            if not isinstance(alt, dict):
                continue
            alt_id = alt.get("id")
            if not isinstance(alt_id, str) or not alt_id:
                result.error(f"{alt_where}.id", "must be non-empty")
            elif alt_id in alternatives:
                result.error(f"{alt_where}.id", f"duplicate alternative id {alt_id!r}")
            else:
                alternatives[alt_id] = (str(root_ref), alt)
            if alt.get("kind") not in ALT_KINDS:
                result.error(f"{alt_where}.kind", f"must be one of {sorted(ALT_KINDS)}")
            if not isinstance(alt.get("condition"), str) or not alt.get("condition"):
                result.error(f"{alt_where}.condition", "must be non-empty")
            if len(_list(alt.get("scenarioRefs"))) != len(set(_list(alt.get("scenarioRefs")))):
                result.error(f"{alt_where}.scenarioRefs", "branch alternative has duplicate Scenario ownership")
            for node_ref in _list(alt.get("nodeRefs")):
                if node_ref not in nodes:
                    result.error(f"{alt_where}.nodeRefs", f"unknown node {node_ref!r}")
                elif root_ref in roots and node_ref not in root_reach.get(str(root_ref), set()):
                    result.error(f"{alt_where}.nodeRefs", f"node {node_ref!r} is outside operation {root_ref!r}")
            if alt.get("disposition") == "SCENARIO":
                if not _list(alt.get("scenarioRefs")):
                    result.error(alt_where, "SCENARIO alternative must reference at least one Scenario")
            elif alt.get("disposition") == "EXCLUDED":
                if not alt.get("exclusionReason") or not alt.get("exclusionEvidence"):
                    result.error(alt_where, "excluded alternative requires reason and source evidence")
                else:
                    _source_symbol(project_root, model, alt.get("exclusionEvidence"), f"{alt_where}.exclusionEvidence", result)
            else:
                result.error(f"{alt_where}.disposition", "must be SCENARIO or EXCLUDED")

    for edge_id, edge in edges.items():
        condition_ref = edge.get("conditionRef")
        if condition_ref is not None and condition_ref not in alternatives:
            result.error(f"executionEdges[{edge_id!r}].conditionRef", f"unknown branch alternative {condition_ref!r}")

    aggregate_dimensions: dict[str, tuple[set[str], set[str]]] = {}
    for index, aggregate in enumerate(_list(document.get("aggregateCatalog"))):
        where = f"aggregateCatalog[{index}]"
        _required(aggregate, ["aggregateRef", "identityExpression", "identityEvidence", "stateDimensions", "domainValues", "dynamicValueDimensions", "persistenceMechanism"], where, result)
        if not isinstance(aggregate, dict):
            continue
        if not isinstance(aggregate.get("identityExpression"), str) or not aggregate.get("identityExpression"):
            result.error(f"{where}.identityExpression", "must be non-empty")
        finite = set(_list(aggregate.get("stateDimensions")))
        dynamic = set(_list(aggregate.get("dynamicValueDimensions")))
        if finite & dynamic:
            result.error(where, f"dimensions cannot be both finite and dynamic: {sorted(finite & dynamic)}")
        if aggregate.get("businessRole") not in {"CORE", "SUPPORTING"}:
            result.error(f"{where}.businessRole", "must classify the persisted business Aggregate as CORE or SUPPORTING")
        persistence = set(_list(aggregate.get("persistenceMechanism")))
        if not persistence or not persistence <= PERSISTENCE_MECHANISMS:
            result.error(f"{where}.persistenceMechanism", "must contain a supported persistence or external-effect mechanism")
        domain_map = _dict(aggregate.get("domainValues"))
        if finite != set(domain_map):
            result.error(f"{where}.domainValues", "must define exactly the declared finite stateDimensions")
        for dimension, values in domain_map.items():
            if not isinstance(values, list) or not values:
                result.error(f"{where}.domainValues.{dimension}", "must be a non-empty finite list")
            elif any(not isinstance(value, (str, bool, int)) or (isinstance(value, str) and PLACEHOLDER.search(value)) for value in values):
                result.error(f"{where}.domainValues.{dimension}", "contains a dynamic or placeholder enum value")
        _source_symbol(project_root, model, aggregate.get("identityEvidence"), f"{where}.identityEvidence", result)
        aggregate_dimensions[str(aggregate.get("aggregateRef"))] = (finite, dynamic)

    if not reads:
        result.error("aggregateReads", "at least one structured Aggregate read is required")
    for collection_name, collection in (("aggregateReads", reads), ("aggregateWrites", writes)):
        for identity, item in collection.items():
            where = f"{collection_name}[{identity!r}]"
            aggregate_ref = item.get("aggregateRef")
            if aggregate_ref not in aggregates:
                result.error(f"{where}.aggregateRef", f"references undeclared Aggregate {aggregate_ref!r}")
                continue
            dimensions = aggregate_dimensions.get(str(aggregate_ref), (set(), set()))
            if item.get("stateDimension") not in dimensions[0] | dimensions[1]:
                result.error(f"{where}.stateDimension", f"undeclared stateDimension {item.get('stateDimension')!r}")
            if not item.get("instanceRef"):
                result.error(f"{where}.instanceRef", "must identify the Aggregate instance")

    for read_id, read in reads.items():
        values = read.get("possibleValues")
        finite, dynamic = aggregate_dimensions.get(str(read.get("aggregateRef")), (set(), set()))
        dimension = read.get("stateDimension")
        if dimension in finite and (not isinstance(values, list) or not set(values) <= set(_dict(aggregates[read["aggregateRef"]].get("domainValues")).get(dimension, []))):
            result.error(f"aggregateReads[{read_id!r}].possibleValues", "contains value outside Aggregate domainValues")
        if dimension in dynamic and values not in (None, []):
            result.error(f"aggregateReads[{read_id!r}].possibleValues", "dynamic dimensions do not declare finite possibleValues")
        for write_ref in _list(read.get("producesPreStateFor")):
            if write_ref not in writes:
                result.error(f"aggregateReads[{read_id!r}].producesPreStateFor", f"unknown Aggregate write {write_ref!r}")
            else:
                write = writes[write_ref]
                for field_name in ("aggregateRef", "instanceRef", "stateDimension"):
                    if read.get(field_name) != write.get(field_name):
                        result.error(
                            f"aggregateReads[{read_id!r}].producesPreStateFor",
                            f"read and write disagree on {field_name}",
                        )
        _source_slice(project_root, read.get("sourceLocation"), f"aggregateReads[{read_id!r}].sourceLocation", result)

    node_effects: dict[str, list[str]] = defaultdict(list)
    for write_id, write in writes.items():
        where = f"aggregateWrites[{write_id!r}]"
        if write.get("mechanism") not in WRITE_MECHANISMS:
            result.error(f"{where}.mechanism", f"must be one of {sorted(WRITE_MECHANISMS)}")
        node_ref = write.get("nodeRef")
        if node_ref not in nodes or nodes.get(node_ref, {}).get("kind") not in {"MUTATION", "TASK_ENQUEUE", "EVENT_PUBLISH"}:
            result.error(f"{where}.nodeRef", "must reference a mutation/task/event execution node")
        else:
            node_effects[node_ref].append(write_id)
        segment_ref = write.get("transactionSegmentRef")
        if segment_ref not in segments:
            result.error(f"{where}.transactionSegmentRef", f"unknown transaction segment {segment_ref!r}")
        finite, dynamic = aggregate_dimensions.get(str(write.get("aggregateRef")), (set(), set()))
        dimension = write.get("stateDimension")
        if write.get("conditionRef") is not None and write.get("conditionRef") not in alternatives:
            result.error(f"{where}.conditionRef", "must reference a branch alternative")
        if dimension in finite:
            domain = set(_dict(aggregates[write["aggregateRef"]].get("domainValues")).get(dimension, []))
            if write.get("oldValue") not in domain or write.get("newValue") not in domain:
                result.error(where, "oldValue/newValue must belong to the declared finite domain")
            if write.get("valueFlow") not in (None, {}):
                result.error(f"{where}.valueFlow", "finite enum writes must use oldValue/newValue")
        if dimension in dynamic:
            if write.get("oldValue") is not None or write.get("newValue") is not None:
                result.error(where, "dynamic values must use valueFlow, not enum endpoints")
            flow = _dict(write.get("valueFlow"))
            if not flow.get("fromExpression") or not flow.get("toExpression"):
                result.error(f"{where}.valueFlow", "dynamic write requires fromExpression and toExpression")
        for endpoint in (write.get("oldValue"), write.get("newValue")):
            if isinstance(endpoint, str) and PLACEHOLDER.search(endpoint):
                result.error(where, f"placeholder state is forbidden: {endpoint!r}")
        _source_slice(project_root, write.get("sourceLocation"), f"{where}.sourceLocation", result)

    for interaction_id, interaction in interactions.items():
        where = f"interactions[{interaction_id!r}]"
        _required(interaction, ["callerServiceRef", "callerOperationRefs", "callerComponentRef", "localClientComponentRef", "targetServiceRef", "targetIdentityEvidence", "transport", "operation", "requestBindings", "correlationBindings", "responseBindings", "successObservation", "failureModes", "recoveryBehavior", "transactionSegmentRef", "sourceLocation", "nodeRef"], where, result)
        if interaction.get("transport") not in TRANSPORTS:
            result.error(f"{where}.transport", f"must be one of {sorted(TRANSPORTS)}")
        if not all(interaction.get(name) for name in ("callerServiceRef", "callerComponentRef", "localClientComponentRef", "targetServiceRef")):
            result.error(where, "Interaction must identify caller, client component, and target")
        caller_refs = _list(interaction.get("callerOperationRefs"))
        if not caller_refs or any(ref not in roots for ref in caller_refs):
            result.error(f"{where}.callerOperationRefs", "must reference real operation roots")
        operation = _dict(interaction.get("operation"))
        if operation.get("kind") not in OPERATION_KINDS or not isinstance(operation.get("name"), str) or not operation.get("name"):
            result.error(f"{where}.operation", "must identify one typed boundary operation")
        elif COMPOSITE_OPERATION.search(operation["name"]) or any(key in operation for key in ("methods", "endpoints", "topics", "taskTypes", "eventTypes")):
            result.error(f"{where}.operation", "Interaction combines more than one real boundary call")
        compatible_operations = {
            "HTTP": {"HTTP_ENDPOINT"}, "KAFKA": {"TOPIC", "EVENT_TYPE"}, "TASK": {"TASK_TYPE"},
            "GRPC": {"RPC"}, "DATABASE": {"DATABASE_OPERATION"}, "IN_PROCESS": {"EVENT_TYPE"},
        }
        if operation.get("kind") not in compatible_operations.get(str(interaction.get("transport")), set()):
            result.error(f"{where}.operation", "operation kind is incompatible with transport")
        if operation.get("kind") in {"TASK_TYPE", "EVENT_TYPE"}:
            evidence = _dict(interaction.get("operationEvidence"))
            source = _source_slice(project_root, evidence.get("sourceLocation"), f"{where}.operationEvidence.sourceLocation", result)
            if source is not None and operation.get("name") not in source:
                result.error(f"{where}.operationEvidence", "task/event type is not the exact source value")
        _source_symbol(project_root, model, interaction.get("targetIdentityEvidence"), f"{where}.targetIdentityEvidence", result)
        _source_slice(project_root, interaction.get("sourceLocation"), f"{where}.sourceLocation", result)
        request_names = _bindings(interaction.get("requestBindings"), f"{where}.requestBindings", result)
        response_names = _bindings(interaction.get("responseBindings"), f"{where}.responseBindings", result)
        all_values |= request_names | response_names
        node_ref = interaction.get("nodeRef")
        if node_ref not in nodes or nodes.get(node_ref, {}).get("kind") != "INTERACTION":
            result.error(f"{where}.nodeRef", "must reference an INTERACTION execution node")
        else:
            node_effects[node_ref].append(interaction_id)
            for caller_ref in caller_refs:
                if caller_ref in roots and node_ref not in root_reach.get(caller_ref, set()):
                    result.error(f"{where}.nodeRef", f"Interaction node is outside caller Operation {caller_ref!r}")
        if interaction.get("transactionSegmentRef") not in segments:
            result.error(f"{where}.transactionSegmentRef", "must reference a transaction segment")

    for interaction_id, interaction in interactions.items():
        where = f"interactions[{interaction_id!r}]"
        available = all_values | {
            binding.get("name") for binding in _list(interaction.get("requestBindings")) + _list(interaction.get("responseBindings"))
            if isinstance(binding, dict)
        }
        correlations = _list(interaction.get("correlationBindings"))
        if not correlations:
            result.error(f"{where}.correlationBindings", "must contain real input/output value-flow")
        for index, binding in enumerate(correlations):
            item_where = f"{where}.correlationBindings[{index}]"
            if not isinstance(binding, dict) or binding.get("from") not in available or binding.get("to") not in available:
                result.error(item_where, "from/to must reference declared input, request, or response values")
            elif binding.get("to") not in {
                item.get("name") for item in _list(interaction.get("requestBindings")) + _list(interaction.get("responseBindings"))
                if isinstance(item, dict)
            }:
                result.error(item_where, "correlation target must be a request or response value of this Interaction")
        recovery = _dict(interaction.get("recoveryBehavior"))
        recovery_ref = recovery.get("interactionRef")
        if recovery_ref is not None:
            if recovery_ref not in interactions or recovery_ref == interaction_id:
                result.error(f"{where}.recoveryBehavior.interactionRef", "must reference a separate Interaction")
            elif interactions[recovery_ref].get("operation") == interaction.get("operation"):
                result.error(f"{where}.recoveryBehavior", "recovery call must have its own distinct boundary operation")

    segment_effects: dict[str, set[str]] = defaultdict(set)
    for index, segment in enumerate(_list(document.get("transactionSegments"))):
        where = f"transactionSegments[{index}]"
        _required(segment, ["id", "kind", "entryNode", "exitNode", "includedNodes", "commitPoint", "rollbackScope", "nonRollbackableEffects", "evidence"], where, result)
        if not isinstance(segment, dict):
            continue
        segment_id = segment.get("id")
        if segment.get("kind") not in TRANSACTION_KINDS:
            result.error(f"{where}.kind", f"must be one of {sorted(TRANSACTION_KINDS)}")
        included = _list(segment.get("includedNodes"))
        if segment.get("entryNode") not in included or segment.get("exitNode") not in included:
            result.error(where, "entryNode and exitNode must be includedNodes")
        for node_ref in included:
            if node_ref not in nodes:
                result.error(f"{where}.includedNodes", f"unknown node {node_ref!r}")
            elif nodes[node_ref].get("transactionSegmentRef") != segment_id:
                result.error(f"{where}.includedNodes", f"node {node_ref!r} declares a different transaction segment")
            segment_effects[str(segment_id)].update(node_effects.get(node_ref, []))
        if segment.get("commitPoint") is not None and segment.get("commitPoint") not in included:
            result.error(f"{where}.commitPoint", "must be null or an included node")
        for effect_ref in _list(segment.get("nonRollbackableEffects")):
            if effect_ref not in segment_effects.get(str(segment_id), set()):
                result.error(f"{where}.nonRollbackableEffects", f"effect {effect_ref!r} is not produced in this segment")
        evidence = _list(segment.get("evidence"))
        if not evidence:
            result.error(f"{where}.evidence", "must contain source evidence")
        for evidence_index, anchor in enumerate(evidence):
            _source_symbol(project_root, model, anchor, f"{where}.evidence[{evidence_index}]", result)

    for node_id, node in nodes.items():
        if node.get("kind") in {"MUTATION", "INTERACTION"}:
            segment_ref = node.get("transactionSegmentRef")
            if segment_ref not in segments or node_id not in _list(segments.get(segment_ref, {}).get("includedNodes")):
                result.error(f"executionNodes[{node_id!r}].transactionSegmentRef", "Mutation/Interaction is not covered by its transaction segment")

    for root_ref, root in roots.items():
        if root.get("kind") == "TASK_COMPLETION":
            predecessor = roots.get(root.get("predecessorOperationRef"), {})
            own_segment = nodes.get(root.get("entryNodeRef"), {}).get("transactionSegmentRef")
            predecessor_segment = nodes.get(predecessor.get("entryNodeRef"), {}).get("transactionSegmentRef")
            if own_segment is not None and own_segment == predecessor_segment:
                result.error(f"operationRoots[{root_ref!r}]", "TASK_DO and TASK_COMPLETION must not share one transaction")

    for loop_id, loop in loops.items():
        where = f"loops[{loop_id!r}]"
        _required(loop, ["operationRootRef", "collectionExpression", "itemIdentity", "sourceLocation", "zeroItemPath", "perItemEntry", "perItemExit", "itemBranchRefs", "completedItemEffects", "failurePositions", "continuationAfterLoop"], where, result)
        if loop.get("operationRootRef") not in roots:
            result.error(f"{where}.operationRootRef", "must reference an operation root")
        for field_name in ("zeroItemPath", "perItemEntry", "perItemExit", "continuationAfterLoop"):
            if loop.get(field_name) not in nodes:
                result.error(f"{where}.{field_name}", "must reference an execution node")
        positions = set(_list(loop.get("failurePositions")))
        if not positions or not positions <= FAILURE_POSITIONS:
            result.error(f"{where}.failurePositions", "must use typed failure positions")
        for branch_ref in _list(loop.get("itemBranchRefs")):
            if branch_ref not in branches:
                result.error(f"{where}.itemBranchRefs", f"unknown branch {branch_ref!r}")
        for effect_ref in _list(loop.get("completedItemEffects")):
            if effect_ref not in writes and effect_ref not in interactions:
                result.error(f"{where}.completedItemEffects", f"unknown effect {effect_ref!r}")
        _source_slice(project_root, loop.get("sourceLocation"), f"{where}.sourceLocation", result)

    scenario_to_behavior: dict[str, str] = {}
    for behavior_id, behavior in behaviors.items():
        where = f"behaviorTargets[{behavior_id!r}]"
        _required(behavior, ["goal", "operationRootRefs", "observationBoundary", "includedAggregateRefs", "includedInteractionRefs", "synchronousContinuationRefs", "exclusionBoundary"], where, result)
        if not isinstance(behavior.get("goal"), str) or not behavior.get("goal"):
            result.error(f"{where}.goal", "must be non-empty")
        if behavior.get("observationBoundary") not in OBSERVATION_BOUNDARIES:
            result.error(f"{where}.observationBoundary", f"must be one of {sorted(OBSERVATION_BOUNDARIES)}")
        if any(ref not in roots for ref in _list(behavior.get("operationRootRefs"))):
            result.error(f"{where}.operationRootRefs", "contains an unknown operation root")
        if any(ref not in aggregates for ref in _list(behavior.get("includedAggregateRefs"))):
            result.error(f"{where}.includedAggregateRefs", "contains an undeclared Aggregate")
        if any(ref not in interactions for ref in _list(behavior.get("includedInteractionRefs"))):
            result.error(f"{where}.includedInteractionRefs", "contains an unknown Interaction")
        if any(ref not in nodes for ref in _list(behavior.get("synchronousContinuationRefs"))):
            result.error(f"{where}.synchronousContinuationRefs", "contains an unknown execution node")

    for scenario_id, scenario in scenarios.items():
        where = f"scenarioPartitions[{scenario_id!r}]"
        _required(scenario, ["behaviorTargetRef", "operationRootRef", "pathConditionRefs", "orderedNodeRefs", "stateBindings", "initialState", "transitions", "finalState", "interactionRefs", "transactionSegmentRefs", "loopBindings", "outcome", "commitDisposition", "partialEffects", "equivalenceSignature", "mergedPathVariants", "evidence"], where, result)
        behavior_ref, root_ref = scenario.get("behaviorTargetRef"), scenario.get("operationRootRef")
        if behavior_ref not in behaviors:
            result.error(f"{where}.behaviorTargetRef", "must reference exactly one Behavior")
        else:
            scenario_to_behavior[scenario_id] = str(behavior_ref)
            if root_ref not in _list(behaviors[behavior_ref].get("operationRootRefs")):
                result.error(where, "Scenario operation does not belong to its Behavior")
        if root_ref not in roots:
            result.error(f"{where}.operationRootRef", "unknown operation root")
        path_refs = _list(scenario.get("pathConditionRefs"))
        if len(path_refs) != len(set(path_refs)):
            result.error(f"{where}.pathConditionRefs", "branch alternative is repeated in one Scenario")
        for alt_ref in path_refs:
            owner = alternatives.get(alt_ref)
            if owner is None:
                result.error(f"{where}.pathConditionRefs", f"unknown branch alternative {alt_ref!r}")
            elif owner[0] != root_ref:
                result.error(f"{where}.pathConditionRefs", f"branch {alt_ref!r} belongs to a different Operation")
            elif scenario_id not in _list(owner[1].get("scenarioRefs")):
                result.error(f"{where}.pathConditionRefs", f"branch {alt_ref!r} does not declare this Scenario")
        ordered = _list(scenario.get("orderedNodeRefs"))
        if not ordered:
            result.error(f"{where}.orderedNodeRefs", "must be non-empty")
        elif root_ref in roots:
            entry = roots[root_ref].get("entryNodeRef")
            if ordered[0] != entry:
                result.error(f"{where}.orderedNodeRefs", "must begin at the operation entry node")
            for node_ref in ordered:
                if node_ref not in nodes or node_ref not in root_reach.get(str(root_ref), set()):
                    result.error(f"{where}.orderedNodeRefs", f"node {node_ref!r} is not reachable from the operation root")
            for left, right in zip(ordered, ordered[1:]):
                if right not in adjacency.get(left, set()):
                    result.error(f"{where}.orderedNodeRefs", f"no execution edge connects {left!r} to {right!r}")
            last = nodes.get(ordered[-1], {})
            active_outgoing = [
                edge for edge in outgoing.get(ordered[-1], [])
                if edge.get("kind") != "ASYNC" and (edge.get("conditionRef") is None or edge.get("conditionRef") in path_refs)
            ]
            if active_outgoing:
                result.error(f"{where}.orderedNodeRefs", "synchronous path is truncated before its reachable continuation")
            if last.get("kind") in {"READ", "VALIDATE", "COMPUTE", "CATCH"} or last.get("callKind") in {"LOCAL_CALL", "SERVICE_CALL"}:
                result.error(f"{where}.orderedNodeRefs", "synchronous path stops at an ordinary Service/Step boundary")
            if last.get("kind") == "RETURN" and last.get("callKind") != "OPERATION_RETURN":
                result.error(f"{where}.orderedNodeRefs", "RETURN is not an operation-level business return")
            continuations = _list(behaviors.get(behavior_ref, {}).get("synchronousContinuationRefs"))
            if any(ref not in ordered for ref in continuations):
                result.error(f"{where}.orderedNodeRefs", "omits a declared synchronous continuation")

        state_bindings = _dict(scenario.get("stateBindings"))
        initial, final = _dict(scenario.get("initialState")), _dict(scenario.get("finalState"))
        transitions_by_state: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for transition_index, transition in enumerate(_list(scenario.get("transitions"))):
            transition_where = f"{where}.transitions[{transition_index}]"
            _required(transition, ["stateRef", "aggregateWriteRef", "from", "to"], transition_where, result)
            if not isinstance(transition, dict):
                continue
            state_ref, write_ref = transition.get("stateRef"), transition.get("aggregateWriteRef")
            if state_ref not in state_bindings:
                result.error(f"{transition_where}.stateRef", "must reference stateBindings")
                continue
            if write_ref not in writes:
                result.error(f"{transition_where}.aggregateWriteRef", "must reference aggregateWrites")
                continue
            binding, write = _dict(state_bindings[state_ref]), writes[write_ref]
            for field_name in ("aggregateRef", "instanceRef", "stateDimension"):
                if binding.get(field_name) != write.get(field_name):
                    result.error(transition_where, f"state binding and Aggregate write disagree on {field_name}")
            aggregate_ref, dimension = write.get("aggregateRef"), write.get("stateDimension")
            dynamic_dimensions = aggregate_dimensions.get(str(aggregate_ref), (set(), set()))[1]
            if dimension in dynamic_dimensions:
                flow = _dict(write.get("valueFlow"))
                expected_from, expected_to = flow.get("fromExpression"), flow.get("toExpression")
            else:
                expected_from, expected_to = write.get("oldValue"), write.get("newValue")
            if transition.get("from") != expected_from or transition.get("to") != expected_to:
                result.error(transition_where, "transition endpoints must equal the Aggregate write/valueFlow endpoints")
            transitions_by_state[str(state_ref)].append(transition)
        for state_ref, chain in transitions_by_state.items():
            if initial.get(state_ref) != chain[0].get("from"):
                result.error(f"{where}.initialState.{state_ref}", "does not equal the first transition from")
            for previous, following in zip(chain, chain[1:]):
                if previous.get("to") != following.get("from"):
                    result.error(f"{where}.transitions", f"state chain for {state_ref!r} is not continuous")
            if final.get(state_ref) != chain[-1].get("to"):
                result.error(f"{where}.finalState.{state_ref}", "does not equal the last transition to")
        if set(initial) != set(state_bindings) or set(final) != set(state_bindings):
            result.error(where, "initialState/finalState must cover every and only stateBindings")

        scenario_interactions = _list(scenario.get("interactionRefs"))
        if any(ref not in interactions for ref in scenario_interactions):
            result.error(f"{where}.interactionRefs", "contains an unknown Interaction")
        ordered_interactions = {
            effect for node_ref in ordered for effect in node_effects.get(node_ref, []) if effect in interactions
        }
        if set(scenario_interactions) != ordered_interactions:
            result.error(f"{where}.interactionRefs", "must equal Interaction effects on orderedNodeRefs")
        tx_refs = _list(scenario.get("transactionSegmentRefs"))
        if any(ref not in segments for ref in tx_refs):
            result.error(f"{where}.transactionSegmentRefs", "contains an unknown transaction segment")
        required_tx = {
            nodes[node_ref].get("transactionSegmentRef") for node_ref in ordered
            if node_ref in nodes and nodes[node_ref].get("transactionSegmentRef") is not None
        }
        if set(tx_refs) != required_tx:
            result.error(f"{where}.transactionSegmentRefs", "must exactly cover ordered execution nodes")

        if scenario.get("outcome") not in OUTCOMES:
            result.error(f"{where}.outcome", f"must be one of {sorted(OUTCOMES)}")
        if scenario.get("commitDisposition") not in COMMIT_DISPOSITIONS:
            result.error(f"{where}.commitDisposition", f"must be one of {sorted(COMMIT_DISPOSITIONS)}")
        nonrollbackable = {
            effect for tx_ref in tx_refs for effect in _list(segments.get(tx_ref, {}).get("nonRollbackableEffects"))
        }
        partial = set(_list(scenario.get("partialEffects")))
        unknown_partial = partial - (set(writes) | set(interactions))
        if unknown_partial:
            result.error(f"{where}.partialEffects", f"contains unknown effects: {sorted(unknown_partial)}")
        if scenario.get("commitDisposition") == "FULL_ROLLBACK" and nonrollbackable:
            result.error(where, "remote/previously committed effects make FULL_ROLLBACK impossible")
        if scenario.get("outcome") == "PARTIAL_FAILURE":
            if not nonrollbackable <= partial or not partial:
                result.error(f"{where}.partialEffects", "must list every committed or non-rollbackable effect")
        elif partial:
            result.error(f"{where}.partialEffects", "partialEffects require PARTIAL_FAILURE")
        if scenario.get("outcome") == "NO_OP":
            effectful = {"MUTATION", "INTERACTION", "TASK_ENQUEUE", "EVENT_PUBLISH"}
            if any(nodes.get(ref, {}).get("kind") in effectful for ref in ordered):
                result.error(where, "a skipped remote call does not make an effectful Behavior NO_OP")
        for alt_ref in path_refs:
            alt = alternatives.get(alt_ref, ("", {}))[1]
            if alt.get("kind") == "CATCH" and not alt.get("rethrows") and scenario.get("outcome") == "TECHNICAL_FAILURE":
                result.error(where, "a catch that returns a business response is RECOVERED, not TECHNICAL_FAILURE")

        loop_bindings = _list(scenario.get("loopBindings"))
        seen_loop_bindings: set[str] = set()
        for binding_index, binding in enumerate(loop_bindings):
            binding_where = f"{where}.loopBindings[{binding_index}]"
            if not isinstance(binding, dict) or binding.get("loopRef") not in loops:
                result.error(binding_where, "must reference a declared loop")
                continue
            loop_ref = binding["loopRef"]
            if loop_ref in seen_loop_bindings:
                result.error(binding_where, "duplicate loop binding")
            seen_loop_bindings.add(loop_ref)
            failure_position = binding.get("failurePosition")
            if failure_position not in FAILURE_POSITIONS:
                result.error(f"{binding_where}.failurePosition", "must declare a typed failure position")
            count = binding.get("completedItemCount")
            effects = _list(binding.get("completedItemEffects"))
            if failure_position == "FIRST_ITEM" and (count != 0 or effects):
                result.error(binding_where, "FIRST_ITEM failure has no completed item effects")
            if failure_position in {"MIDDLE_ITEM", "LAST_ITEM", "AFTER_ALL"} and (not isinstance(count, int) or count < 1):
                result.error(binding_where, "failure after the first item must record completedItemCount")
            if failure_position in {"MIDDLE_ITEM", "LAST_ITEM"} and not effects:
                result.error(binding_where, "mid-loop failure must record completed item effects")

        expected_signature = compute_equivalence_signature(scenario, nodes, writes, interactions)
        if _canonical(scenario.get("equivalenceSignature")) != _canonical(expected_signature):
            result.error(f"{where}.equivalenceSignature", "does not match typed Scenario effects")
        variants = _list(scenario.get("mergedPathVariants"))
        if len(variants) == 1:
            result.warning(f"{where}.mergedPathVariants", "single path variant is redundant")
        for variant_index, variant in enumerate(variants):
            signature = _dict(variant).get("effectSignature")
            if _canonical(signature) != _canonical(expected_signature):
                result.error(f"{where}.mergedPathVariants[{variant_index}]", "merged source path has a non-equivalent effect signature")
        evidence = _list(scenario.get("evidence"))
        if not evidence:
            result.error(f"{where}.evidence", "must contain source evidence")
        for evidence_index, anchor in enumerate(evidence):
            _source_symbol(project_root, model, anchor, f"{where}.evidence[{evidence_index}]", result)

    for alt_id, (_root_ref, alt) in alternatives.items():
        for scenario_ref in _list(alt.get("scenarioRefs")):
            if scenario_ref not in scenarios:
                result.error(f"branchAlternative[{alt_id!r}].scenarioRefs", f"unknown Scenario {scenario_ref!r}")
            elif alt_id not in _list(scenarios[scenario_ref].get("pathConditionRefs")):
                result.error(f"branchAlternative[{alt_id!r}].scenarioRefs", "Scenario does not reciprocally reference alternative")

    for behavior_id in behaviors:
        if behavior_id not in scenario_to_behavior.values():
            result.error(f"behaviorTargets[{behavior_id!r}]", "Behavior has no Scenario partition")

    unresolved = document.get("unresolved")
    if not isinstance(unresolved, list):
        result.error("unresolved", "must be a list")
        unresolved = []
    if unresolved:
        if strict:
            result.error("unresolved", "strict mode forbids unresolved facts")
        else:
            result.warning("unresolved", f"{len(unresolved)} unresolved fact(s) remain")

    verification = _dict(document.get("verification"))
    _required(verification, ["method", "reviewedEvidence", "closedAlternativeRefs", "reviewerConclusion"], "verification", result)
    if verification.get("method") != "SOURCE_TRACE_REVIEW":
        result.error("verification.method", "SOURCE_VERIFIED cannot be inferred from field completeness")
    for index, evidence in enumerate(_list(verification.get("reviewedEvidence"))):
        _source_symbol(project_root, model, evidence, f"verification.reviewedEvidence[{index}]", result)
    if document.get("status") == "SOURCE_VERIFIED":
        if unresolved:
            result.error("status", "SOURCE_VERIFIED cannot contain unresolved facts")
        if not _list(verification.get("reviewedEvidence")):
            result.error("verification.reviewedEvidence", "SOURCE_VERIFIED requires reviewed source evidence")
        if set(_list(verification.get("closedAlternativeRefs"))) != set(alternatives):
            result.error("verification.closedAlternativeRefs", "SOURCE_VERIFIED requires every source branch alternative to be closed")
        if verification.get("reviewerConclusion") != "SOURCE_PATHS_CLOSED":
            result.error("verification.reviewerConclusion", "SOURCE_VERIFIED requires explicit source-path closure")
        partial_branches = [branch_id for branch_id, branch in branches.items() if branch.get("exhaustiveness") != "SOURCE_EXHAUSTIVE"]
        if partial_branches:
            result.error("verification.closedAlternativeRefs", f"SOURCE_VERIFIED has non-exhaustive branches: {partial_branches}")
    elif document.get("status") == "PARTIALLY_VERIFIED":
        result.warning("status", "card set remains partially verified")
    return result


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Source Fact Card V2 document must be a mapping")
    return value


def self_test() -> ValidationResult:
    result = ValidationResult()
    malformed = {
        "schemaVersion": "2.0", "artifactKind": "SOURCE_FACT_CARD_CALIBRATION_SET_V2",
        "releaseGate": "NOT_GROUND_TRUTH", "status": "SOURCE_VERIFIED", "verification": {},
        "operationRoots": [], "executionNodes": [], "executionEdges": [], "branchConditions": [],
        "aggregateCatalog": [], "aggregateReads": [], "aggregateWrites": [], "interactions": [],
        "transactionSegments": [], "loops": [], "behaviorTargets": [], "scenarioPartitions": [], "unresolved": ["open"],
    }
    checked = validate_document(malformed, Path.cwd(), strict=True)
    if len(checked.errors) < 5:
        result.error("self-test", "malformed fixture was not rejected by independent checks")
    warning_probe = dict(malformed, status="PARTIALLY_VERIFIED", unresolved=[])
    warned = validate_document(warning_probe, Path.cwd(), strict=False)
    if not warned.warnings:
        result.error("self-test", "warning path is not reachable")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cards", nargs="?", type=Path)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--fail-on-warnings", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        result = self_test()
    elif args.cards is None:
        parser.error("cards is required unless --self-test is used")
    else:
        try:
            result = validate_document(load_yaml(args.cards), args.project_root, strict=args.strict)
        except (OSError, ValueError, yaml.YAMLError) as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 2
    if args.json:
        print(json.dumps({"errors": result.errors, "warnings": result.warnings}, ensure_ascii=False, indent=2))
    else:
        print(f"Source Fact Card V2 validation: {len(result.errors)} errors, {len(result.warnings)} warnings")
        for message in result.errors:
            print(f"ERROR {message}")
        for message in result.warnings:
            print(f"WARNING {message}")
    return 1 if result.errors or (args.fail_on_warnings and result.warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
