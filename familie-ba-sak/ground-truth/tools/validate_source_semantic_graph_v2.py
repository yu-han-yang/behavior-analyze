#!/usr/bin/env python3
"""Independent schema-first validator and external release gate."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

import yaml


ARTIFACT_FILES = {
    "source-scope.yaml": "SOURCE_SEMANTIC_SCOPE_V2",
    "extracted-source-candidates.yaml": "EXTRACTED_SOURCE_CANDIDATES_V2",
    "audit-surface-candidates.yaml": "AUDIT_SURFACE_CANDIDATES_V2",
    "candidate-reconciliation.yaml": "CANDIDATE_RECONCILIATION_V2",
    "manual-adjudications.yaml": "MANUAL_ADJUDICATIONS_V2",
    "source-semantic-graph.yaml": "SOURCE_SEMANTIC_GRAPH_V2",
    "scenario-paths.yaml": "SCENARIO_PATHS_V2",
    "review-queue.yaml": "REVIEW_QUEUE_V2",
}


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _resolve_ref(registry: dict, reference: str) -> dict:
    if not reference.startswith("#/"):
        raise ValueError(f"only local schema references are supported: {reference}")
    current: Any = registry
    for part in reference[2:].split("/"):
        current = current[part.replace("~1", "/").replace("~0", "~")]
    return current


def _schema_walk(value: Any, schema: dict, registry: dict, path: str, errors: list[str]) -> None:
    if "$ref" in schema:
        _schema_walk(value, _resolve_ref(registry, schema["$ref"]), registry, path, errors)
        return
    if "allOf" in schema:
        for index, part in enumerate(schema["allOf"]):
            _schema_walk(value, part, registry, f"{path}.allOf[{index}]", errors)
    if "anyOf" in schema:
        alternatives = []
        for part in schema["anyOf"]:
            candidate_errors: list[str] = []
            _schema_walk(value, part, registry, path, candidate_errors)
            alternatives.append(candidate_errors)
        if all(alternatives):
            errors.append(f"{path}: does not match any allowed schema")
        return
    if "oneOf" in schema:
        matches = 0
        for part in schema["oneOf"]:
            candidate_errors = []
            _schema_walk(value, part, registry, path, candidate_errors)
            if not candidate_errors:
                matches += 1
        if matches != 1:
            errors.append(f"{path}: expected exactly one matching schema, got {matches}")
        return

    expected_type = schema.get("type")
    if expected_type and not _type_matches(value, expected_type):
        errors.append(f"{path}: expected {expected_type}, got {type(value).__name__}")
        return
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: expected constant {schema['const']!r}, got {value!r}")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} is not one of {schema['enum']!r}")

    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: string is shorter than minLength")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(f"{path}: value does not match pattern {schema['pattern']}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: {value} is below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: {value} is above maximum {schema['maximum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: has fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: has more than {schema['maxItems']} items")
        if "items" in schema:
            for index, item in enumerate(value):
                _schema_walk(item, schema["items"], registry, f"{path}[{index}]", errors)
    if isinstance(value, dict):
        required = schema.get("required", [])
        for name in required:
            if name not in value:
                errors.append(f"{path}.{name}: required property is missing")
        properties = schema.get("properties", {})
        for name, item in value.items():
            if name in properties:
                _schema_walk(item, properties[name], registry, f"{path}.{name}", errors)
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{name}: undeclared property")
            elif isinstance(schema.get("additionalProperties"), dict):
                _schema_walk(item, schema["additionalProperties"], registry, f"{path}.{name}", errors)


def schema_errors(value: dict, artifact_kind: str, registry: dict) -> list[str]:
    schema = registry.get("artifactSchemas", {}).get(artifact_kind)
    if schema is None:
        return [f"$: unknown artifact schema {artifact_kind}"]
    errors: list[str] = []
    _schema_walk(value, schema, registry, "$", errors)
    return errors


def _standalone_schema_errors(value: dict, schema: dict) -> list[str]:
    errors: list[str] = []
    _schema_walk(value, schema, schema, "$", errors)
    return errors


def _index(items: list[dict], field: str, errors: list[str], label: str) -> dict[str, dict]:
    result = {}
    for item in items:
        identifier = item.get(field)
        if identifier in result:
            errors.append(f"duplicate {label} identifier: {identifier}")
        result[identifier] = item
    return result


def _check_ref(reference: str, known: dict | set, label: str, errors: list[str]) -> None:
    if reference not in known:
        errors.append(f"unknown {label} reference: {reference}")


def _semantic_errors(artifacts: dict[str, dict]) -> list[str]:
    errors: list[str] = []
    scope = artifacts["source-scope.yaml"]
    frontend = artifacts["extracted-source-candidates.yaml"]
    audit = artifacts["audit-surface-candidates.yaml"]
    reconciliation = artifacts["candidate-reconciliation.yaml"]
    adjudications = artifacts["manual-adjudications.yaml"]
    graph = artifacts["source-semantic-graph.yaml"]
    path_artifact = artifacts["scenario-paths.yaml"]
    review_queue = artifacts["review-queue.yaml"]

    lifecycle = "PENDING_INDEPENDENT_REVIEW"
    for filename, value in artifacts.items():
        if value.get("lifecycleStatus") != lifecycle:
            errors.append(f"{filename}: lifecycle must remain {lifecycle}")
        if value.get("projectRef") != scope.get("projectRef"):
            errors.append(f"{filename}: projectRef differs from scope")
    for filename in ("extracted-source-candidates.yaml", "audit-surface-candidates.yaml", "source-semantic-graph.yaml"):
        if artifacts[filename].get("sourceSnapshot") != scope.get("sourceSnapshot"):
            errors.append(f"{filename}: sourceSnapshot differs from scope")

    roots = _index(scope["roots"], "operationRef", errors, "root operation")
    candidates = _index(frontend["candidates"], "stableId", errors, "frontend candidate")
    audit_candidates = _index(audit["candidates"], "auditId", errors, "audit candidate")
    reviews = _index(review_queue["items"], "reviewRef", errors, "review")
    adjudication_index = _index(adjudications["items"], "adjudicationId", errors, "adjudication")

    by_candidate: dict[str, dict] = {}
    for item in adjudications["items"]:
        candidate_ref = item["candidateRef"]
        if candidate_ref in by_candidate:
            errors.append(f"candidate adjudicated more than once: {candidate_ref}")
        by_candidate[candidate_ref] = item
        _check_ref(candidate_ref, candidates, "frontend candidate", errors)
        if item["disposition"] == "INCLUDED" and not item["sourceEvidence"]:
            errors.append(f"included candidate lacks sourceEvidence: {candidate_ref}")
        if item["disposition"] == "UNRESOLVED_IN_REVIEW_QUEUE":
            _check_ref(item.get("reviewQueueRef", ""), reviews, "review", errors)
    if set(by_candidate) != set(candidates):
        errors.append("frontend adjudication is not total")

    reconciliation_refs = []
    for item in reconciliation["items"]:
        audit_ref = item["auditCandidateRef"]
        reconciliation_refs.append(audit_ref)
        _check_ref(audit_ref, audit_candidates, "audit candidate", errors)
        for reference in item["frontendCandidateRefs"]:
            _check_ref(reference, candidates, "frontend candidate", errors)
        if item["resolution"] == "FRONTEND_MATCH" and not item["frontendCandidateRefs"]:
            errors.append(f"empty frontend reconciliation: {audit_ref}")
        if item["resolution"] in {"MANUAL_INCLUDED", "MANUAL_EXCLUDED"}:
            _check_ref(item.get("adjudicationRef", ""), adjudication_index, "adjudication", errors)
        if item["resolution"] == "REVIEW_QUEUE":
            _check_ref(item.get("reviewQueueRef", ""), reviews, "review", errors)
    if len(reconciliation_refs) != len(set(reconciliation_refs)) or set(reconciliation_refs) != set(audit_candidates):
        errors.append("audit reconciliation is not total and one-to-one")

    operations = _index(graph["operations"], "operationRef", errors, "operation")
    nodes = _index(graph["nodes"], "nodeRef", errors, "node")
    edges = _index(graph["edges"], "edgeRef", errors, "edge")
    values = _index(graph["values"], "valueRef", errors, "value")
    conditions = _index(graph["conditions"], "conditionRef", errors, "condition")
    reads = _index(graph["reads"], "readRef", errors, "read")
    writes = _index(graph["writes"], "writeRef", errors, "write")
    pre_states = _index(graph["preStateProofs"], "preStateProofRef", errors, "pre-state proof")
    flows = _index(graph["valueFlows"], "valueFlowRef", errors, "value flow")
    interactions = _index(graph["interactions"], "interactionRef", errors, "interaction")
    transactions = _index(graph["transactionRegions"], "transactionRef", errors, "transaction")
    loops = _index(graph["loops"], "loopRef", errors, "loop")
    exits = _index(graph["exits"], "exitRef", errors, "exit")

    if set(operations) != set(roots):
        errors.append("graph operations do not exactly match scoped roots")
    for operation_ref, operation in operations.items():
        if operation["kind"] != roots[operation_ref]["kind"]:
            errors.append(f"{operation_ref}: operation kind differs from scope")
        _check_ref(operation["entryNodeRef"], nodes, "entry node", errors)
        for reference in operation["nodeRefs"]:
            _check_ref(reference, nodes, "operation node", errors)
            if reference in nodes and nodes[reference]["operationRef"] != operation_ref:
                errors.append(f"{operation_ref}: owns node from another operation: {reference}")
        for reference in operation["edgeRefs"]:
            _check_ref(reference, edges, "operation edge", errors)

    for node in nodes.values():
        _check_ref(node["operationRef"], operations, "operation", errors)
        for reference in node["inputValueRefs"] + node["outputValueRefs"]:
            _check_ref(reference, values, "node value", errors)
        for reference in node["reviewQueueRefs"]:
            _check_ref(reference, reviews, "review", errors)
        if node["proofStatus"] == "UNRESOLVED" and not node["reviewQueueRefs"]:
            errors.append(f"unresolved node lacks Review Queue reference: {node['nodeRef']}")

    for edge in edges.values():
        _check_ref(edge["operationRef"], operations, "operation", errors)
        _check_ref(edge["fromNodeRef"], nodes, "edge source node", errors)
        _check_ref(edge["toNodeRef"], nodes, "edge target node", errors)
        if edge.get("conditionRef"):
            _check_ref(edge["conditionRef"], conditions, "edge condition", errors)
        if edge["kind"] == "CALL":
            for required in ("callerCallsite", "calleeDeclaration", "dispatchStatus", "returnContinuationRef"):
                if required not in edge:
                    errors.append(f"{edge['edgeRef']}: CALL edge missing {required}")
            if edge.get("returnContinuationRef"):
                _check_ref(edge["returnContinuationRef"], nodes, "return continuation node", errors)
            if edge.get("dispatchStatus") != "EXACT" and not edge.get("reviewQueueRefs"):
                errors.append(f"{edge['edgeRef']}: non-exact CALL lacks Review Queue reference")

    for condition in conditions.values():
        _check_ref(condition["operationRef"], operations, "operation", errors)
        for reference in condition["valueRefs"]:
            _check_ref(reference, values, "condition value", errors)
        for reference in condition["parentConditionRefs"]:
            _check_ref(reference, conditions, "parent condition", errors)
        for reference in condition["reviewQueueRefs"]:
            _check_ref(reference, reviews, "review", errors)
        if condition["proofStatus"] == "UNRESOLVED" and not condition["reviewQueueRefs"]:
            errors.append(f"unresolved condition lacks Review Queue reference: {condition['conditionRef']}")

    for read in reads.values():
        _check_ref(read["operationRef"], operations, "operation", errors)
        _check_ref(read["nodeRef"], nodes, "read node", errors)
        _check_ref(read["valueRef"], values, "read value", errors)
        for reference in read["providesPreStateFor"]:
            _check_ref(reference, writes, "write pre-state target", errors)

    for write in writes.values():
        _check_ref(write["operationRef"], operations, "operation", errors)
        _check_ref(write["nodeRef"], nodes, "write node", errors)
        if write["fromValueRef"]:
            _check_ref(write["fromValueRef"], values, "write from value", errors)
        _check_ref(write["toValueRef"], values, "write to value", errors)
        for reference in write["preStateProofRefs"]:
            _check_ref(reference, pre_states, "pre-state proof", errors)
        if write.get("valueFlowRef"):
            _check_ref(write["valueFlowRef"], flows, "write value flow", errors)

    source_collections = {
        "READ": reads,
        "GUARD": conditions,
        "SOURCE_DEFAULT": values,
        "PREVIOUS_WRITE": writes,
    }
    for proof in pre_states.values():
        _check_ref(proof["operationRef"], operations, "operation", errors)
        _check_ref(proof["sourceRef"], source_collections[proof["sourceKind"]], "pre-state source", errors)
        _check_ref(proof["valueRef"], values, "pre-state value", errors)

    for flow in flows.values():
        _check_ref(flow["operationRef"], operations, "operation", errors)
        _check_ref(flow["sourceValueRef"], values, "value-flow source", errors)
        _check_ref(flow["sinkValueRef"], values, "value-flow sink", errors)
        for step in flow["transformSteps"]:
            _check_ref(step["nodeRef"], nodes, "value-flow transform node", errors)
        for reference in flow["evidenceRefs"]:
            _check_ref(reference, nodes, "value-flow evidence node", errors)
        evidence_nodes = [nodes[ref] for ref in flow["evidenceRefs"] if ref in nodes]
        source_seen = any(
            flow["sourceValueRef"] in item["inputValueRefs"] + item["outputValueRefs"]
            for item in evidence_nodes
        )
        sink_seen = any(
            flow["sinkValueRef"] in item["inputValueRefs"] + item["outputValueRefs"]
            for item in evidence_nodes
        )
        if not source_seen or not sink_seen:
            errors.append(f"{flow['valueFlowRef']}: evidence does not contain source and sink values")
        for reference in flow["reviewQueueRefs"]:
            _check_ref(reference, reviews, "review", errors)
        if flow["proofStatus"] == "UNRESOLVED" and not flow["reviewQueueRefs"]:
            errors.append(f"unresolved value flow lacks Review Queue reference: {flow['valueFlowRef']}")

    for interaction in interactions.values():
        _check_ref(interaction["operationRef"], operations, "operation", errors)
        _check_ref(interaction["nodeRef"], nodes, "interaction node", errors)
        for field in ("requestValueFlowRefs", "responseValueFlowRefs", "correlationValueFlowRefs"):
            for reference in interaction[field]:
                _check_ref(reference, flows, f"interaction {field}", errors)
        for reference in interaction["reviewQueueRefs"]:
            _check_ref(reference, reviews, "review", errors)
        if interaction["proofStatus"] == "UNRESOLVED" and not interaction["reviewQueueRefs"]:
            errors.append(f"unresolved interaction lacks Review Queue reference: {interaction['interactionRef']}")

    for transaction in transactions.values():
        _check_ref(transaction["operationRef"], operations, "operation", errors)
        _check_ref(transaction["entryNodeRef"], nodes, "transaction entry node", errors)
        for reference in transaction["exitNodeRefs"] + transaction["nodeRefs"]:
            _check_ref(reference, nodes, "transaction node", errors)
        for reference in transaction["reviewQueueRefs"]:
            _check_ref(reference, reviews, "review", errors)
        if transaction["evidenceLevel"] == "UNRESOLVED" and not transaction["reviewQueueRefs"]:
            errors.append(f"unresolved transaction lacks Review Queue reference: {transaction['transactionRef']}")

    for loop in loops.values():
        _check_ref(loop["operationRef"], operations, "operation", errors)
        _check_ref(loop["startNodeRef"], nodes, "loop start node", errors)
        _check_ref(loop["endNodeRef"], nodes, "loop end node", errors)
        _check_ref(loop["collectionValueRef"], values, "loop collection value", errors)
        _check_ref(loop["itemValueRef"], values, "loop item value", errors)

    for exit_item in exits.values():
        _check_ref(exit_item["operationRef"], operations, "operation", errors)
        _check_ref(exit_item["nodeRef"], nodes, "exit node", errors)
        if exit_item.get("transactionRef"):
            _check_ref(exit_item["transactionRef"], transactions, "exit transaction", errors)
        for reference in exit_item["externalEffectRefs"]:
            _check_ref(reference, interactions, "external effect", errors)
        for reference in exit_item["reviewQueueRefs"]:
            _check_ref(reference, reviews, "review", errors)
        if exit_item["kind"] == "RETHROW" and exit_item["localDisposition"] in {"COMMITTED", "PARTIAL_COMMIT"}:
            transaction = transactions.get(exit_item.get("transactionRef"))
            if transaction is None or transaction["propagation"] != "REQUIRES_NEW":
                errors.append(
                    f"{exit_item['exitRef']}: rethrow claims local commit without an independent commit boundary"
                )

    coverage = graph["candidateCoverage"]
    expected_coverage = {
        "includedCandidateRefs": sorted(
            item["candidateRef"] for item in adjudications["items"] if item["disposition"] == "INCLUDED"
        ),
        "excludedCandidateRefs": sorted(
            item["candidateRef"]
            for item in adjudications["items"]
            if item["disposition"] == "EXCLUDED_WITH_SOURCE_REASON"
        ),
        "queuedCandidateRefs": sorted(
            item["candidateRef"]
            for item in adjudications["items"]
            if item["disposition"] == "UNRESOLVED_IN_REVIEW_QUEUE"
        ),
    }
    for name, expected in expected_coverage.items():
        if sorted(coverage[name]) != expected:
            errors.append(f"candidateCoverage.{name} differs from adjudications")

    paths = _index(path_artifact["paths"], "pathRef", errors, "path")
    operation_paths: dict[str, list[dict]] = {key: [] for key in operations}
    for path in paths.values():
        operation_ref = path["operationRef"]
        _check_ref(operation_ref, operations, "path operation", errors)
        operation_paths.setdefault(operation_ref, []).append(path)
        operation_node_refs = set(operations.get(operation_ref, {}).get("nodeRefs", []))
        for reference in path["nodeRefs"]:
            _check_ref(reference, nodes, "path node", errors)
            if operation_node_refs and reference not in operation_node_refs:
                errors.append(f"{path['pathRef']}: node belongs to another operation: {reference}")
        for reference in path["edgeRefs"]:
            _check_ref(reference, edges, "path edge", errors)
        assignments: dict[str, str] = {}
        for assignment in path["conditionAssignments"]:
            reference = assignment["conditionRef"]
            _check_ref(reference, conditions, "path condition", errors)
            if reference in assignments and assignments[reference] != assignment["value"]:
                errors.append(f"{path['pathRef']}: contradictory assignments for {reference}")
            assignments[reference] = assignment["value"]
        for reference in list(assignments):
            condition = conditions.get(reference)
            if condition:
                for parent in condition["parentConditionRefs"]:
                    if parent not in assignments:
                        errors.append(f"{path['pathRef']}: condition {reference} lacks parent assignment {parent}")
        for field, known in (
            ("readRefs", reads), ("writeRefs", writes), ("interactionRefs", interactions),
            ("valueFlowRefs", flows), ("transactionRefs", transactions),
        ):
            for reference in path[field]:
                _check_ref(reference, known, f"path {field}", errors)
        _check_ref(path["exitRef"], exits, "path exit", errors)
        if path["exitRef"] in exits:
            exit_item = exits[path["exitRef"]]
            if path["transactionDisposition"] != exit_item["localDisposition"]:
                errors.append(f"{path['pathRef']}: disposition differs from exit")
        for loop_ref in path["loopBindings"]:
            _check_ref(loop_ref, loops, "path loop", errors)
        for reference in path["reviewQueueRefs"]:
            _check_ref(reference, reviews, "review", errors)
        position = {reference: index for index, reference in enumerate(path["nodeRefs"])}
        for flow_ref in path["valueFlowRefs"]:
            flow = flows.get(flow_ref)
            if not flow:
                continue
            required_nodes = [step["nodeRef"] for step in flow["transformSteps"]] + flow["evidenceRefs"]
            missing = [reference for reference in required_nodes if reference not in position]
            if missing:
                errors.append(f"{path['pathRef']}: value flow {flow_ref} evidence not on path: {missing}")
            ordered = [position[reference] for reference in flow["evidenceRefs"] if reference in position]
            if ordered != sorted(ordered):
                errors.append(f"{path['pathRef']}: value flow {flow_ref} reverses source-to-sink direction")
        if path["transactionDisposition"] == "ROLLED_BACK":
            for write_ref in path["writeRefs"]:
                write = writes.get(write_ref)
                if write and write["visibility"] == "LOCAL_TRANSACTIONAL" and "LOCAL_TRANSACTION" not in write["rollbackScope"]:
                    errors.append(f"{path['pathRef']}: rolled-back local write lacks rollback scope: {write_ref}")

    for operation_ref, operation in operations.items():
        if not operation_paths.get(operation_ref):
            errors.append(f"{operation_ref}: has no scenario path")
        operation_nodes = set(operation["nodeRefs"])
        operation_edges = [
            edge for edge in edges.values()
            if edge["operationRef"] == operation_ref and edge["fromNodeRef"] in operation_nodes
        ]
        adjacency: dict[str, set[str]] = {}
        for edge in operation_edges:
            adjacency.setdefault(edge["fromNodeRef"], set()).add(edge["toNodeRef"])
        reached = {operation["entryNodeRef"]}
        pending = [operation["entryNodeRef"]]
        while pending:
            current = pending.pop()
            for target in adjacency.get(current, set()):
                if target not in reached:
                    reached.add(target)
                    pending.append(target)
        missing = operation_nodes - reached
        if missing:
            errors.append(f"{operation_ref}: shared graph is disconnected; unreachable={sorted(missing)}")

    for loop_ref in loops:
        bindings = {
            path["loopBindings"].get(loop_ref)
            for path in paths.values()
            if loop_ref in path["loopBindings"]
        }
        required = {"ZERO_ITERATIONS", "FIRST", "MIDDLE", "LAST"}
        if not required.issubset(bindings):
            errors.append(f"{loop_ref}: missing loop path coverage {sorted(required - bindings)}")

    stats = frontend["statistics"]
    if stats["candidateCount"] != len(frontend["candidates"]):
        errors.append("frontend candidate statistics mismatch")
    if audit["statistics"]["candidateCount"] != len(audit["candidates"]):
        errors.append("audit candidate statistics mismatch")
    if reconciliation["statistics"]["auditCount"] != len(audit["candidates"]):
        errors.append("reconciliation statistics mismatch")
    if path_artifact["statistics"]["pathCount"] != len(path_artifact["paths"]):
        errors.append("path statistics mismatch")
    return errors


def canonical_bundle_hash(pilot_dir: str | Path) -> str:
    pilot = Path(pilot_dir)
    digest = hashlib.sha256()
    for filename in sorted(ARTIFACT_FILES):
        value = _load(pilot / filename)
        canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        digest.update(filename.encode("utf-8"))
        digest.update(b"\0")
        digest.update(canonical.encode("utf-8"))
        digest.update(b"\n")
    return digest.hexdigest()


def validate_bundle(
    pilot_dir: str | Path,
    schema_path: str | Path,
    attestation_path: str | Path | None = None,
) -> dict:
    pilot = Path(pilot_dir).resolve()
    registry = _load(Path(schema_path))
    artifacts = {}
    errors: list[str] = []
    schema_error_count = 0
    for filename, kind in ARTIFACT_FILES.items():
        path = pilot / filename
        if not path.exists():
            errors.append(f"{filename}: artifact is missing")
            schema_error_count += 1
            continue
        value = _load(path)
        artifacts[filename] = value
        found = schema_errors(value, kind, registry)
        schema_error_count += len(found)
        errors.extend(f"{filename}: {error}" for error in found)
    semantic_errors = []
    if schema_error_count == 0:
        semantic_errors = _semantic_errors(artifacts)
        errors.extend(semantic_errors)

    bundle_hash = canonical_bundle_hash(pilot) if len(artifacts) == len(ARTIFACT_FILES) else None
    author_validation = "PASS" if not errors else "FAIL"
    release_errors: list[str] = []
    release_eligible = False
    if attestation_path is None:
        release_errors.append("external attestation is absent")
    else:
        attestation_path = Path(attestation_path).resolve()
        try:
            attestation_path.relative_to(pilot)
            release_errors.append("external attestation must be outside the authored bundle")
        except ValueError:
            pass
        if not release_errors:
            attestation_schema_path = Path(schema_path).with_name("source-semantic-review-attestation-v1.yaml")
            if not attestation_schema_path.exists():
                release_errors.append("external attestation schema is missing")
            else:
                attestation = _load(attestation_path)
                attestation_schema = _load(attestation_schema_path)
                release_errors.extend(
                    f"external attestation: {error}"
                    for error in _standalone_schema_errors(attestation, attestation_schema)
                )
                if attestation.get("canonicalBundleHash") != bundle_hash:
                    release_errors.append("external attestation bundle hash mismatch")
                report = pilot / "validation-report.md"
                report_hash = hashlib.sha256(report.read_bytes()).hexdigest() if report.exists() else None
                if attestation.get("validationReportHash") != report_hash:
                    release_errors.append("external attestation validation-report hash mismatch")
                if attestation.get("verdict") != "APPROVED":
                    release_errors.append("external attestation verdict is not APPROVED")
    if artifacts.get("review-queue.yaml", {}).get("items"):
        release_errors.append("Review Queue is not cleared")
    if errors:
        release_errors.append("author validation did not pass")
    release_eligible = not release_errors
    return {
        "schemaErrorCount": schema_error_count,
        "semanticErrorCount": len(semantic_errors),
        "errors": errors,
        "authorValidation": author_validation,
        "canonicalBundleHash": bundle_hash,
        "releaseEligible": release_eligible,
        "releaseStatus": "RELEASE_ELIGIBLE" if release_eligible else "PENDING_INDEPENDENT_REVIEW",
        "releaseErrors": release_errors,
    }


def _report(result: dict) -> str:
    lines = [
        "# Source Semantic Graph V2 validation report",
        "",
        f"- Author validation: \`{result['authorValidation']}\`",
        f"- Schema errors: {result['schemaErrorCount']}",
        f"- Semantic errors: {result['semanticErrorCount']}",
        f"- Canonical bundle hash: \`{result['canonicalBundleHash']}\`",
        f"- Release eligible: \`{str(result['releaseEligible']).lower()}\`",
        f"- Release status: \`{result['releaseStatus']}\`",
        "",
        "## Validation errors",
        "",
    ]
    lines.extend(f"- {error}" for error in result["errors"])
    if not result["errors"]:
        lines.append("- None.")
    lines.extend(["", "## Release-gate reasons", ""])
    lines.extend(f"- {error}" for error in result["releaseErrors"])
    if not result["releaseErrors"]:
        lines.append("- None.")
    lines.extend([
        "",
        "This report is reproducible construction evidence. It is not an independent review attestation.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot-dir", type=Path, required=True)
    parser.add_argument("--schema", type=Path, required=True)
    parser.add_argument("--attestation", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    result = validate_bundle(args.pilot_dir, args.schema, args.attestation)
    if args.report:
        args.report.write_text(_report(result), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["authorValidation"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
