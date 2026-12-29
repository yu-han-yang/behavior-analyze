#!/usr/bin/env python3
"""Validate Source Semantic Graph V1 pilot artifacts in author or release mode."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from source_analysis import source_model


LIFECYCLES = {"AUTHOR_SOURCE_TRACED", "PENDING_INDEPENDENT_REVIEW", "INDEPENDENTLY_VERIFIED", "REJECTED"}
NODE_KINDS = {
    "ENTRY", "VALIDATE", "READ", "LOCAL_CALL", "SERVICE_CALL", "COMPUTE", "WRITE",
    "INTERACTION", "EVENT_PUBLISH", "EVENT_LISTENER", "TASK_CREATE", "TASK_DO",
    "TASK_COMPLETION", "CATCH", "RETURN", "THROW",
}
EDGE_KINDS = {
    "SEQUENTIAL", "TRUE_BRANCH", "FALSE_BRANCH", "EXCEPTION", "LOOP_ENTER",
    "LOOP_NEXT", "LOOP_EXIT", "CALL", "RETURN", "ASYNC_CONTINUATION",
}
CONDITIONAL_EDGES = {"TRUE_BRANCH", "FALSE_BRANCH", "EXCEPTION", "LOOP_ENTER", "LOOP_NEXT", "LOOP_EXIT"}
TX_KINDS = {"REQUIRED", "REQUIRES_NEW", "TASK_FRAMEWORK", "NON_TRANSACTIONAL", "UNKNOWN"}
PROOF_ORIGINS = {"STATICALLY_EXTRACTED", "MANUALLY_CONFIRMED_FROM_SOURCE", "FRAMEWORK_CONTRACT", "UNRESOLVED"}
PROOF_STATUSES = {"SOURCE_PROVEN", "FRAMEWORK_PROVEN", "UNRESOLVED"}
PRESTATE_KINDS = {
    "QUERY_RESULT", "GUARD", "CONSTRUCTOR_DEFAULT", "FINITE_DOMAIN",
    "PREVIOUS_WRITE_IN_SAME_PATH", "FRAMEWORK_CONTRACT",
}
DISPOSITIONS = {"INCLUDED", "EXCLUDED_WITH_SOURCE_REASON", "UNRESOLVED_IN_REVIEW_QUEUE"}
LOCATION = re.compile(r"^(src/.+?):(\d+)(?:-(\d+))?$")
PLACEHOLDER = re.compile(r"^(?:CURRENT|REQUESTED|CONCRETE|SOURCE|DERIVED)_|_OR_|^(?:ANY|UNKNOWN|UNSPECIFIED)$")
MUTABLE_IDENTITY_FIELDS = {
    "status", "resultat", "aktiv", "erferdigstilt", "opprettettidspunkt", "aktiverttidspunkt",
    "vedtaksdato", "steg", "frist", "timestamp", "state",
}


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    statistics: dict[str, Any] = field(default_factory=dict)

    def error(self, where: str, message: str) -> None:
        self.errors.append(f"{where}: {message}")

    def warning(self, where: str, message: str) -> None:
        self.warnings.append(f"{where}: {message}")


def _list(value: Any) -> list:
    return value if isinstance(value, list) else []


def _dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _index(items: Any, key: str, where: str, result: ValidationResult) -> dict[str, dict]:
    output: dict[str, dict] = {}
    if not isinstance(items, list):
        result.error(where, "must be a list")
        return output
    for index, item in enumerate(items):
        item_where = f"{where}[{index}]"
        if not isinstance(item, dict):
            result.error(item_where, "must be a mapping")
            continue
        identity = item.get(key)
        if not isinstance(identity, str) or not identity:
            result.error(item_where, f"{key} must be a non-empty string")
        elif identity in output:
            result.error(item_where, f"duplicate {key} {identity!r}")
        else:
            output[identity] = item
    return output


def _required(item: Any, fields: list[str], where: str, result: ValidationResult) -> None:
    if not isinstance(item, dict):
        result.error(where, "must be a mapping")
        return
    for name in fields:
        if name not in item:
            result.error(f"{where}.{name}", "required field is missing")


def stable_id(prefix: str, source_identity: dict[str, Any]) -> str:
    raw = (
        f"{source_identity.get('sourcePath', '')}#"
        f"{source_identity.get('enclosingSymbol', '')}:"
        f"{source_identity.get('sourceRange', '')}:"
        f"{source_identity.get('semanticRole', '')}"
    )
    return f"{prefix}.{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]}"


def _source_slice(project_root: Path, value: Any, where: str, result: ValidationResult) -> str | None:
    match = LOCATION.fullmatch(str(value))
    if not match:
        result.error(where, "source location must be src/path:start[-end]")
        return None
    path = project_root / match.group(1)
    if not path.is_file():
        result.error(where, f"source path does not exist: {match.group(1)}")
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start, end = int(match.group(2)), int(match.group(3) or match.group(2))
    if start < 1 or end < start or end > len(lines):
        result.error(where, f"invalid source range {start}-{end}; file has {len(lines)} lines")
        return None
    return "\n".join(lines[start - 1:end])


def _source_symbol(project_root: Path, model: Any, value: Any, where: str, result: ValidationResult) -> None:
    if not isinstance(value, str) or "#" not in value:
        result.error(where, "source symbol must use src/path#symbol")
        return
    path_text, symbol = value.split("#", 1)
    path = project_root / path_text
    if not path_text.startswith("src/") or not path.is_file():
        result.error(where, f"source symbol path does not exist: {path_text}")
        return
    if model.declarations_for_evidence(value):
        return
    text = path.read_text(encoding="utf-8")
    if not re.search(rf"\b(?:class|interface|object|enum\s+class)\s+{re.escape(symbol)}\b", text):
        result.error(where, f"source symbol is not locatable: {value}")


def _check_source_identity(item: dict, prefix: str, where: str, result: ValidationResult) -> None:
    source_identity = _dict(item.get("sourceIdentity"))
    _required(source_identity, ["sourcePath", "enclosingSymbol", "sourceRange", "semanticRole"], f"{where}.sourceIdentity", result)
    if source_identity and item.get("id") != stable_id(prefix, source_identity):
        result.error(f"{where}.id", "stable ID does not match source identity")
    if any(token in str(item.get("id", "")).lower() for token in ("scenario", "behavior")):
        result.error(f"{where}.id", "stable ID contains downstream Scenario/Behavior identity")


def _canonical(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _canonical(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_canonical(item) for item in value]
    return value


def _interaction_semantics(interaction: dict) -> dict:
    return {
        "callerSourceLocation": interaction.get("callerSourceLocation"),
        "localClientComponent": interaction.get("localClientComponent"),
        "transport": interaction.get("transport"),
        "targetService": interaction.get("targetService"),
        "operation": _canonical(interaction.get("operation")),
        "purpose": interaction.get("purpose"),
        "requestValueFlow": _canonical(interaction.get("requestValueFlow")),
        "responseValueFlow": _canonical(interaction.get("responseValueFlow")),
        "correlationBindings": _canonical(interaction.get("correlationBindings")),
    }


def compute_effect_signature(path: dict, graph: dict) -> dict:
    conditions = {item.get("id"): item for item in _list(graph.get("conditions")) if isinstance(item, dict)}
    interactions = {item.get("id"): item for item in _list(graph.get("interactions")) if isinstance(item, dict)}
    nodes = {item.get("id"): item for item in _list(graph.get("nodes")) if isinstance(item, dict)}
    path_nodes = set(_list(path.get("nodeRefs")))
    semantic_interactions = [
        _interaction_semantics(item)
        for item in _list(graph.get("interactions"))
        if isinstance(item, dict) and item.get("callerNodeRef") in path_nodes
    ]
    task_effects = [
        {
            "kind": nodes[node_ref].get("kind"),
            "sourceLocation": nodes[node_ref].get("sourceLocation"),
            "outputs": _canonical(nodes[node_ref].get("outputs")),
        }
        for node_ref in _list(path.get("nodeRefs"))
        if node_ref in nodes and nodes[node_ref].get("kind") in {"TASK_CREATE", "EVENT_PUBLISH", "EVENT_LISTENER", "TASK_COMPLETION"}
    ]
    return {
        "operationRef": path.get("operationRef"),
        "conditions": [
            {
                "expression": conditions[ref].get("expression"),
                "sourceLocation": conditions[ref].get("sourceLocation"),
            }
            for ref in _list(path.get("conditionRefs")) if ref in conditions
        ],
        "transitions": [
            {
                key: transition.get(key)
                for key in (
                    "aggregateRef", "instanceRole", "stateDimension", "from", "to",
                    "fromExpression", "toExpression",
                )
                if transition.get(key) is not None
            }
            for transition in _list(path.get("transitions")) if isinstance(transition, dict)
        ],
        "interactions": semantic_interactions,
        "taskAndEventEffects": task_effects,
        "outcome": path.get("outcome"),
        "commitDisposition": path.get("commitDisposition"),
        "partialEffects": _canonical(path.get("partialEffects")),
        "loopBindings": [
            {
                key: binding.get(key)
                for key in ("loopSemantic", "failurePosition", "completedItemCount", "completedEffectSemantics")
                if binding.get(key) is not None
            }
            for binding in _list(path.get("loopBindings")) if isinstance(binding, dict)
        ],
    }


def _all_fact_refs(graph: dict) -> set[str]:
    refs: set[str] = set()
    for collection in (
        "nodes", "edges", "conditions", "preStateProofs", "reads", "writes",
        "interactions", "transactionRegions", "loops", "frameworkFacts",
    ):
        refs.update(str(item.get("id")) for item in _list(graph.get(collection)) if isinstance(item, dict) and item.get("id"))
    refs.update(str(item.get("operationRef")) for item in _list(graph.get("operationGraphs")) if isinstance(item, dict))
    return refs


def validate_bundle(bundle: dict[str, Any], project_root: Path, *, mode: str = "author") -> ValidationResult:
    result = ValidationResult()
    graph = _dict(bundle.get("graph"))
    paths_document = _dict(bundle.get("paths"))
    extracted = _dict(bundle.get("extracted"))
    adjudications_document = _dict(bundle.get("adjudications"))
    review_queue = _dict(bundle.get("reviewQueue"))
    for name, value in (
        ("graph", graph), ("paths", paths_document), ("extracted", extracted),
        ("adjudications", adjudications_document), ("reviewQueue", review_queue),
    ):
        if not value:
            result.error(name, "artifact is missing or empty")
    if result.errors:
        return result

    if graph.get("schemaVersion") != "1.0" or graph.get("artifactKind") != "SOURCE_SEMANTIC_GRAPH_V1_PILOT":
        result.error("graph", "invalid schemaVersion or artifactKind")
    lifecycle = graph.get("lifecycleStatus")
    if lifecycle not in LIFECYCLES:
        result.error("graph.lifecycleStatus", "invalid lifecycle state")
    if paths_document.get("lifecycleStatus") != lifecycle or review_queue.get("lifecycleStatus") != lifecycle:
        result.error("lifecycleStatus", "all authoritative artifacts must use one lifecycle state")
    if mode == "author":
        if lifecycle not in {"AUTHOR_SOURCE_TRACED", "PENDING_INDEPENDENT_REVIEW"}:
            result.error("graph.lifecycleStatus", "author mode requires an author-review lifecycle state")
    elif mode == "release":
        if lifecycle != "INDEPENDENTLY_VERIFIED":
            result.error("graph.lifecycleStatus", "release requires INDEPENDENTLY_VERIFIED")
        review = _dict(graph.get("independentReview"))
        if review.get("decision") != "VERIFIED" or not review.get("reviewer"):
            result.error("graph.independentReview", "release requires explicit independent review evidence")
    else:
        result.error("mode", "must be author or release")

    model = source_model(str(project_root.resolve()))
    operations = _index(graph.get("operationGraphs"), "operationRef", "operationGraphs", result)
    nodes = _index(graph.get("nodes"), "id", "nodes", result)
    edges = _index(graph.get("edges"), "id", "edges", result)
    conditions = _index(graph.get("conditions"), "id", "conditions", result)
    aggregates = _index(graph.get("aggregates"), "aggregateRef", "aggregates", result)
    proofs = _index(graph.get("preStateProofs"), "id", "preStateProofs", result)
    reads = _index(graph.get("reads"), "id", "reads", result)
    writes = _index(graph.get("writes"), "id", "writes", result)
    interactions = _index(graph.get("interactions"), "id", "interactions", result)
    transactions = _index(graph.get("transactionRegions"), "id", "transactionRegions", result)
    loops = _index(graph.get("loops"), "id", "loops", result)
    framework = _index(graph.get("frameworkFacts"), "id", "frameworkFacts", result)
    paths = _index(paths_document.get("paths"), "id", "paths", result)
    candidates = _index(extracted.get("candidates"), "id", "candidates", result)
    adjudications = _index(adjudications_document.get("adjudications"), "candidateRef", "adjudications", result)
    queue_items = _index(review_queue.get("items"), "id", "reviewQueue.items", result)

    pilot_operations = {
        "op.behandling-controller.opprett-behandling",
        "op.journalfor-vedtaksbrev-task.do-task",
        "op.opprett-oppgave-task.do-task",
    }
    if set(operations) == pilot_operations:
        from build_source_semantic_graph_v1 import extract_candidates_from_scope

        recomputed = {item["id"]: item for item in extract_candidates_from_scope(project_root)}
        if set(recomputed) != set(candidates):
            missing = sorted(set(recomputed) - set(candidates))
            extra = sorted(set(candidates) - set(recomputed))
            result.error("sourceCensus", f"extractor closure mismatch; missing={missing}, extra={extra}")
        for candidate_id in set(recomputed) & set(candidates):
            for key in ("sourceIdentity", "sourceLocation", "symbol", "snippet", "operationRefs"):
                if _canonical(recomputed[candidate_id].get(key)) != _canonical(candidates[candidate_id].get(key)):
                    result.error(f"candidates[{candidate_id}].{key}", "does not match current-source extraction")

    if len(operations) != 3 and graph.get("projectRef") == "familie-ba-sak":
        result.warning("operationGraphs", f"pilot artifact normally has exactly three operations; found {len(operations)}")
    for operation_ref, operation in operations.items():
        _required(operation, ["kind", "sourceSymbol", "entryNodeRef", "nodeRefs", "edgeRefs"], f"operationGraphs[{operation_ref}]", result)
        _source_symbol(project_root, model, operation.get("sourceSymbol"), f"operationGraphs[{operation_ref}].sourceSymbol", result)
        if operation.get("entryNodeRef") not in nodes:
            result.error(f"operationGraphs[{operation_ref}].entryNodeRef", "unknown entry node")
        for ref in _list(operation.get("nodeRefs")):
            if ref not in nodes or nodes[ref].get("operationRef") != operation_ref:
                result.error(f"operationGraphs[{operation_ref}].nodeRefs", f"node {ref!r} is missing or owned elsewhere")
        for ref in _list(operation.get("edgeRefs")):
            if ref not in edges or edges[ref].get("operationRef") != operation_ref:
                result.error(f"operationGraphs[{operation_ref}].edgeRefs", f"edge {ref!r} is missing or owned elsewhere")
    owned_nodes = [ref for item in operations.values() for ref in _list(item.get("nodeRefs"))]
    if len(owned_nodes) != len(set(owned_nodes)) or set(owned_nodes) != set(nodes):
        result.error("operationGraphs", "nodes must belong to exactly one shared operation graph")

    for node_id, item in nodes.items():
        where = f"nodes[{node_id}]"
        _required(item, ["operationRef", "kind", "sourceIdentity", "sourceLocation", "sourceSymbol", "inputs", "outputs", "proofOrigin"], where, result)
        if item.get("kind") not in NODE_KINDS:
            result.error(f"{where}.kind", "invalid node kind")
        if item.get("proofOrigin") not in PROOF_ORIGINS:
            result.error(f"{where}.proofOrigin", "invalid proof origin")
        _check_source_identity(item, "node", where, result)
        _source_slice(project_root, item.get("sourceLocation"), f"{where}.sourceLocation", result)
        _source_symbol(project_root, model, item.get("sourceSymbol"), f"{where}.sourceSymbol", result)
        if item.get("kind") in {"LOCAL_CALL", "SERVICE_CALL"}:
            if item.get("resolutionStatus") == "RESOLVED":
                if item.get("calleeEntryRef") not in nodes or item.get("returnContinuationRef") not in nodes:
                    result.error(where, "resolved synchronous call lacks callee entry or return continuation")
            elif item.get("resolutionStatus") != "UNRESOLVED":
                result.error(where, "synchronous call requires resolutionStatus")

    for edge_id, item in edges.items():
        where = f"edges[{edge_id}]"
        _required(item, ["operationRef", "from", "to", "kind", "conditionRef", "sourceLocation"], where, result)
        if item.get("kind") not in EDGE_KINDS:
            result.error(f"{where}.kind", "invalid edge kind")
        if item.get("from") not in nodes or item.get("to") not in nodes:
            result.error(where, "edge endpoints must reference shared nodes")
        if item.get("kind") in CONDITIONAL_EDGES and not item.get("conditionRef"):
            result.error(where, "conditional edge requires conditionRef")
        if item.get("conditionRef") is not None and item.get("conditionRef") not in conditions:
            result.error(f"{where}.conditionRef", "unknown condition")
        _source_slice(project_root, item.get("sourceLocation"), f"{where}.sourceLocation", result)
        if item.get("sourceIdentity"):
            _check_source_identity(item, "edge", where, result)

    conditional_by_condition: dict[str, set[str]] = {}
    for edge_id, item in edges.items():
        if item.get("conditionRef"):
            conditional_by_condition.setdefault(str(item["conditionRef"]), set()).add(edge_id)
    for condition_id, item in conditions.items():
        where = f"conditions[{condition_id}]"
        _required(item, ["operationRef", "expression", "sourceLocation", "valueDependencies", "outgoingEdgeRefs", "proofStatus"], where, result)
        _check_source_identity(item, "condition", where, result)
        source = _source_slice(project_root, item.get("sourceLocation"), f"{where}.sourceLocation", result)
        expression = re.sub(r"\s+", " ", str(item.get("expression", ""))).strip()
        if source is not None and expression not in re.sub(r"\s+", " ", source):
            result.error(f"{where}.expression", "condition expression is absent from source evidence")
        if set(_list(item.get("outgoingEdgeRefs"))) != conditional_by_condition.get(condition_id, set()):
            result.error(f"{where}.outgoingEdgeRefs", "must exactly match conditional edges")
        if item.get("proofStatus") not in PROOF_STATUSES:
            result.error(f"{where}.proofStatus", "invalid proof status")

    for aggregate_ref, item in aggregates.items():
        where = f"aggregates[{aggregate_ref}]"
        _required(item, ["type", "identityExpression", "identityEvidence", "instanceRoles", "stateDimensions"], where, result)
        identity_text = str(item.get("identityExpression", "")).lower()
        if any(re.search(rf"\b{re.escape(field)}\b", identity_text) for field in MUTABLE_IDENTITY_FIELDS):
            result.error(f"{where}.identityExpression", "mutable state in aggregate identity")
        dimensions = _dict(item.get("stateDimensions"))
        if "presence" in dimensions and not {"NON_EXISTENT", "CREATED", "PERSISTED"} <= set(_list(dimensions["presence"])):
            result.error(f"{where}.stateDimensions.presence", "presence domain is incomplete")
        _source_slice(project_root, item.get("identityEvidence"), f"{where}.identityEvidence", result)

    for proof_id, item in proofs.items():
        where = f"preStateProofs[{proof_id}]"
        _required(item, ["kind", "sourceLocation", "provesWriteRefs", "expression"], where, result)
        if item.get("kind") not in PRESTATE_KINDS:
            result.error(f"{where}.kind", "invalid pre-state proof kind")
        if item.get("sourceIdentity"):
            _check_source_identity(item, "prestate", where, result)
        _source_slice(project_root, item.get("sourceLocation"), f"{where}.sourceLocation", result)

    for read_id, item in reads.items():
        where = f"reads[{read_id}]"
        _required(item, ["operationRef", "aggregateRef", "instanceRole", "stateDimension", "queryOrExpression", "sourceLocation", "producesPreStateFor", "proofOrigin"], where, result)
        if item.get("aggregateRef") not in aggregates:
            result.error(f"{where}.aggregateRef", "unknown aggregate")
        for ref in _list(item.get("producesPreStateFor")):
            if ref not in writes:
                result.error(f"{where}.producesPreStateFor", f"unknown pre-state consumer {ref!r}")
            else:
                write = writes[ref]
                if any(item.get(key) != write.get(key) for key in ("aggregateRef", "instanceRole", "stateDimension")):
                    result.error(f"{where}.producesPreStateFor", "read and write identify different state")
        _source_slice(project_root, item.get("sourceLocation"), f"{where}.sourceLocation", result)

    for write_id, item in writes.items():
        where = f"writes[{write_id}]"
        _required(item, ["operationRef", "aggregateRef", "instanceRole", "stateDimension", "mechanism", "sourceLocation", "nodeRef", "preStateProofRefs", "proofOrigin"], where, result)
        _check_source_identity(item, "write", where, result)
        aggregate = aggregates.get(item.get("aggregateRef"), {})
        dimension = _dict(aggregate.get("stateDimensions")).get(item.get("stateDimension"))
        proof_refs = _list(item.get("preStateProofRefs"))
        if not proof_refs:
            result.error(where, "write lacks pre-state proof")
        for ref in proof_refs:
            if ref not in proofs or write_id not in _list(proofs[ref].get("provesWriteRefs")):
                result.error(f"{where}.preStateProofRefs", f"proof {ref!r} is missing or not reciprocal")
        if item.get("nodeRef") not in nodes or nodes[item["nodeRef"]].get("kind") not in {"WRITE", "TASK_CREATE", "EVENT_PUBLISH"}:
            result.error(f"{where}.nodeRef", "write must reference a shared effect node")
        if dimension == "DYNAMIC":
            if not item.get("fromExpression") or not item.get("toExpression") or item.get("from") is not None or item.get("to") is not None:
                result.error(where, "dynamic write requires value-flow expressions and no fixed values")
        else:
            if "from" not in item or "to" not in item:
                result.error(where, "finite write requires from/to")
            allowed = set(_list(dimension))
            if allowed and (item.get("from") not in allowed or item.get("to") not in allowed):
                result.error(where, "finite transition value is outside aggregate domain")
        for value in (item.get("from"), item.get("to")):
            if isinstance(value, str) and PLACEHOLDER.search(value):
                result.error(where, "placeholder state value is forbidden")
        _source_slice(project_root, item.get("sourceLocation"), f"{where}.sourceLocation", result)

    semantic_owners: dict[str, str] = {}
    for interaction_id, item in interactions.items():
        where = f"interactions[{interaction_id}]"
        _required(item, [
            "operationRef", "callerNodeRef", "callerSourceLocation", "localClientComponent", "transport",
            "targetService", "operation", "purpose", "requestValueFlow", "responseValueFlow",
            "correlationBindings", "retryProofStatus", "idempotencyProofStatus",
            "compensationProofStatus", "pathRefs", "sourceEvidence",
        ], where, result)
        _check_source_identity(item, "interaction", where, result)
        if item.get("callerNodeRef") not in nodes or nodes[item["callerNodeRef"]].get("kind") != "INTERACTION":
            result.error(f"{where}.callerNodeRef", "must reference an INTERACTION node")
        semantic_key = json.dumps(_canonical(_interaction_semantics(item)), ensure_ascii=False, sort_keys=True)
        if semantic_key in semantic_owners:
            if {item.get("semanticLayer"), interactions[semantic_owners[semantic_key]].get("semanticLayer")} == {"WRAPPER", "TRANSPORT"}:
                result.error(where, "wrapper and transport split into two interactions")
            else:
                result.error(where, f"duplicate semantic interaction with {semantic_owners[semantic_key]!r}")
        semantic_owners[semantic_key] = interaction_id
        if item.get("sameBoundaryRef") or item.get("semanticLayer") in {"WRAPPER", "TRANSPORT"}:
            result.error(where, "wrapper and transport split into two interactions")
        if any(token in str(item.get("localClientComponent")) + str(item.get("targetService")) for token in ("ApplicationEventPublisher", "SpringApplicationEvent")) and item.get("transport") != "IN_PROCESS":
            result.error(where, "local Spring event cannot be remote")
        operation = _dict(item.get("operation"))
        endpoint = operation.get("endpoint")
        evidence_text = []
        for index, evidence in enumerate(_list(item.get("sourceEvidence"))):
            source = _source_slice(project_root, evidence, f"{where}.sourceEvidence[{index}]", result)
            if source is not None:
                evidence_text.append(source)
        if endpoint and not any(str(endpoint) in source for source in evidence_text):
            result.error(f"{where}.operation.endpoint", "interaction endpoint absent from source evidence")
        if not _list(item.get("correlationBindings")):
            result.error(f"{where}.correlationBindings", "interaction requires source value correlation")

    for tx_id, item in transactions.items():
        where = f"transactionRegions[{tx_id}]"
        _required(item, [
            "operationRef", "kind", "entryNodeRef", "exitNodeRefs", "nodeRefs", "propagation",
            "rollbackOn", "noRollbackOn", "commitEvidence", "rollbackEvidence", "sourceEvidence",
            "proofStatus", "singletonReason",
        ], where, result)
        if item.get("kind") not in TX_KINDS:
            result.error(f"{where}.kind", "invalid transaction kind")
        members = _list(item.get("nodeRefs"))
        if item.get("entryNodeRef") not in members or any(ref not in members for ref in _list(item.get("exitNodeRefs"))):
            result.error(where, "transaction entry/exits must belong to nodeRefs")
        if any(ref not in nodes for ref in members):
            result.error(f"{where}.nodeRefs", "unknown transaction node")
        if len(members) == 1 and not item.get("singletonReason"):
            result.error(f"{where}.singletonReason", "singleton transaction requires a source reason")
        if item.get("proofStatus") not in PROOF_STATUSES:
            result.error(f"{where}.proofStatus", "invalid proof status")
        for index, evidence in enumerate(_list(item.get("sourceEvidence"))):
            _source_slice(project_root, evidence, f"{where}.sourceEvidence[{index}]", result)
    if len(transactions) > 1 and transactions and all(len(_list(item.get("nodeRefs"))) == 1 for item in transactions.values()):
        result.error("transactionRegions", "all transaction regions are singleton")

    required_loop_fields = [
        "headerNodeRef", "iterableValueRef", "itemIdentityRef", "enterEdgeRef", "nextEdgeRef",
        "exitEdgeRef", "itemBranchRefs", "zeroItemPathRef", "completedItemEffectRefs",
        "failurePositions", "sourceEvidence",
    ]
    for loop_id, item in loops.items():
        where = f"loops[{loop_id}]"
        _required(item, required_loop_fields, where, result)
        if any(item.get(name) in (None, "") for name in ("itemIdentityRef", "zeroItemPathRef")) or not _list(item.get("itemBranchRefs")):
            result.error(where, "loop missing required semantic field")
        for name in ("enterEdgeRef", "nextEdgeRef", "exitEdgeRef"):
            if item.get(name) not in edges:
                result.error(f"{where}.{name}", "unknown loop edge")
        if item.get("zeroItemPathRef") not in paths:
            result.error(f"{where}.zeroItemPathRef", "unknown zero-item path")

    for fact_id, item in framework.items():
        where = f"frameworkFacts[{fact_id}]"
        _required(item, ["framework", "producerNodeRef", "consumerNodeRef", "causalityKind", "ordering", "retrySemantics", "sourceEvidence", "proofStatus"], where, result)
        if item.get("producerNodeRef") not in nodes or item.get("consumerNodeRef") not in nodes:
            result.error(where, "framework causality must reference shared nodes")

    for path_id, item in paths.items():
        where = f"paths[{path_id}]"
        for forbidden in ("nodes", "edges", "interactions", "transactionRegions", "loops"):
            if forbidden in item:
                result.error(where, "Scenario path cannot own graph facts")
        operation_ref = item.get("operationRef")
        if operation_ref not in operations:
            result.error(f"{where}.operationRef", "unknown operation")
            continue
        node_refs, edge_refs = _list(item.get("nodeRefs")), _list(item.get("edgeRefs"))
        if any(ref not in nodes for ref in node_refs) or any(ref not in edges for ref in edge_refs):
            result.error(where, "path references unknown shared graph facts")
        if node_refs and node_refs[0] != operations[operation_ref].get("entryNodeRef"):
            result.error(f"{where}.nodeRefs", "path must begin at operation entry")
        for index, (left, right) in enumerate(zip(node_refs, node_refs[1:])):
            if index >= len(edge_refs):
                result.error(where, "path adjacency is not backed by shared edge")
                continue
            edge_item = edges.get(edge_refs[index], {})
            if edge_item.get("from") != left or edge_item.get("to") != right:
                result.error(where, "path adjacency is not backed by shared edge")
        if len(edge_refs) != max(0, len(node_refs) - 1):
            result.error(where, "path adjacency is not backed by shared edge")
        for transition in _list(item.get("transitions")):
            write_ref = _dict(transition).get("writeRef")
            if write_ref not in writes:
                result.error(f"{where}.transitions", "transition references unknown write")
                continue
            write = writes[write_ref]
            for key in ("aggregateRef", "instanceRole", "stateDimension", "from", "to", "fromExpression", "toExpression"):
                if key in transition and transition.get(key) != write.get(key):
                    result.error(f"{where}.transitions", f"transition disagrees with write on {key}")
        expected = compute_effect_signature(item, graph)
        if _canonical(item.get("effectSignature")) != _canonical(expected):
            result.error(f"{where}.effectSignature", "effect signature is not normalized")

    for operation_ref in operations:
        if not any(path.get("operationRef") == operation_ref for path in paths.values()):
            result.error(f"operationGraphs[{operation_ref}]", "operation has no referenced path")

    candidate_ids, adjudication_ids = set(candidates), set(adjudications)
    for missing in sorted(candidate_ids - adjudication_ids):
        result.error("sourceCensus", f"candidate lacks adjudication: {missing}")
    for extra in sorted(adjudication_ids - candidate_ids):
        result.error("sourceCensus", f"adjudication has no extracted candidate: {extra}")
    for candidate_id, item in candidates.items():
        if item.get("sourceIdentity"):
            _check_source_identity(item, "candidate", f"candidates[{candidate_id}]", result)
        _source_slice(project_root, item.get("sourceLocation"), f"candidates[{candidate_id}].sourceLocation", result)
    all_fact_refs = _all_fact_refs(graph)
    for candidate_id, item in adjudications.items():
        where = f"adjudications[{candidate_id}]"
        disposition = item.get("disposition")
        if disposition not in DISPOSITIONS:
            result.error(f"{where}.disposition", "invalid candidate disposition")
        if disposition == "INCLUDED":
            if not _list(item.get("graphRefs")) or any(ref not in all_fact_refs for ref in _list(item.get("graphRefs"))):
                result.error(f"{where}.graphRefs", "included candidate must reference graph facts")
        elif disposition == "EXCLUDED_WITH_SOURCE_REASON" and not item.get("sourceReason"):
            result.error(f"{where}.sourceReason", "source-backed exclusion reason is required")
        elif disposition == "UNRESOLVED_IN_REVIEW_QUEUE" and item.get("reviewQueueRef") not in queue_items:
            result.error(f"{where}.reviewQueueRef", "unresolved candidate must reference review queue")
    census = _dict(graph.get("sourceCensus"))
    if set(_list(census.get("candidateRefs"))) != candidate_ids or set(_list(census.get("adjudicationRefs"))) != adjudication_ids:
        result.error("sourceCensus", "graph census refs do not exactly close extracted candidates and adjudications")
    if _dict(extracted.get("statistics")).get("total") != len(candidates):
        result.error("extracted.statistics.total", "must be computed from candidate count")

    declared_count = review_queue.get("declaredCount")
    if declared_count != len(queue_items):
        result.error("reviewQueue.declaredCount", "declaredCount does not expose actual review queue size")
    unresolved_refs: set[str] = set()
    for collection in (nodes, conditions, interactions, transactions, framework):
        for fact_id, item in collection.items():
            statuses = [item.get("proofOrigin"), item.get("proofStatus"), item.get("retryProofStatus"), item.get("idempotencyProofStatus"), item.get("compensationProofStatus")]
            if "UNRESOLVED" in statuses:
                refs = set(_list(item.get("reviewQueueRefs")))
                if not refs or not refs <= set(queue_items):
                    result.error(f"unresolved[{fact_id}]", "unresolved fact is not fully exposed in review queue")
                unresolved_refs.update(refs)
    for item in adjudications.values():
        if item.get("disposition") == "UNRESOLVED_IN_REVIEW_QUEUE":
            unresolved_refs.add(str(item.get("reviewQueueRef")))
    for queue_id, item in queue_items.items():
        related = set(_list(item.get("relatedFactRefs")))
        if not related:
            result.error(f"reviewQueue.items[{queue_id}]", "review item must identify related facts or candidates")
        if queue_id not in unresolved_refs:
            result.error(f"reviewQueue.items[{queue_id}]", "review item is hidden from unresolved references")
    if mode == "release" and queue_items:
        result.error("reviewQueue", "release mode requires an empty review queue")

    disposition_counts = {name: sum(1 for item in adjudications.values() if item.get("disposition") == name) for name in sorted(DISPOSITIONS)}
    result.statistics = {
        "operations": len(operations), "nodes": len(nodes), "edges": len(edges),
        "conditions": len(conditions), "reads": len(reads), "writes": len(writes),
        "interactions": len(interactions), "transactionRegions": len(transactions),
        "loops": len(loops), "frameworkFacts": len(framework), "paths": len(paths),
        "sourceCensus": {
            "total": len(candidates),
            "included": disposition_counts["INCLUDED"],
            "excluded": disposition_counts["EXCLUDED_WITH_SOURCE_REASON"],
            "unresolved": disposition_counts["UNRESOLVED_IN_REVIEW_QUEUE"],
            "omitted": len(candidate_ids - adjudication_ids),
        },
        "reviewQueue": len(queue_items),
    }
    return result


def load_bundle(pilot_dir: Path) -> dict[str, Any]:
    files = {
        "graph": "source-semantic-graph.yaml",
        "paths": "scenario-paths.yaml",
        "extracted": "extracted-source-facts.yaml",
        "adjudications": "manual-adjudications.yaml",
        "reviewQueue": "review-queue.yaml",
    }
    output = {}
    for key, name in files.items():
        value = yaml.safe_load((pilot_dir / name).read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError(f"{name} must contain a mapping")
        output[key] = value
    return output


def self_test(project_root: Path) -> ValidationResult:
    malformed = {
        "graph": {"schemaVersion": "1.0"},
        "paths": {"schemaVersion": "1.0"},
        "extracted": {"schemaVersion": "1.0"},
        "adjudications": {"schemaVersion": "1.0"},
        "reviewQueue": {"schemaVersion": "1.0"},
    }
    checked = validate_bundle(malformed, project_root, mode="author")
    result = ValidationResult()
    if len(checked.errors) < 5:
        result.error("self-test", "malformed bundle was not rejected by independent checks")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot_dir", nargs="?", type=Path)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--mode", choices=["author", "release"], default="author")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = self_test(args.project_root) if args.self_test else validate_bundle(load_bundle(args.pilot_dir), args.project_root, mode=args.mode)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    payload = {"errors": result.errors, "warnings": result.warnings, "statistics": result.statistics}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Source Semantic Graph V1 ({args.mode}): {len(result.errors)} errors, {len(result.warnings)} warnings")
        for message in result.errors:
            print(f"ERROR {message}")
        for message in result.warnings:
            print(f"WARNING {message}")
        if result.statistics:
            print(json.dumps(result.statistics, ensure_ascii=False, sort_keys=True))
    return 1 if result.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
