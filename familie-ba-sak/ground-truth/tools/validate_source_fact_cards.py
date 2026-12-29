#!/usr/bin/env python3
"""Validate source-backed calibration cards and preview Behavior assembly.

The cards are intentionally upstream of the Ground Truth 2.4 annotation files.
They capture source facts, branch partitions, observable effects, and ordering
without claiming that a complete annotation batch has been produced.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from source_analysis import source_model


PLACEHOLDER_STATES = {
    "ANY",
    "UNKNOWN",
    "UNSPECIFIED",
    "SOURCE_DEPENDENT",
    "SOURCE_CONSTRAINED",
    "CURRENT_STATE",
    "REQUESTED_STATE",
    "CURRENT_FRIST",
    "REQUESTED_FRIST",
    "CURRENT_ÅRSAK",
    "REQUESTED_ÅRSAK",
}
OUTCOME_KINDS = {"SUCCESS", "BUSINESS_FAILURE", "TECHNICAL_FAILURE", "RECOVERED", "PARTIAL_FAILURE", "NO_OP"}
EFFECT_KINDS = {"MUTATION", "INTERACTION", "TASK", "EVENT", "LOG", "RETURN", "VALIDATION"}
MUTATION_MECHANISMS = {
    "CONSTRUCTOR_AND_SAVE",
    "FIELD_ASSIGNMENT_AND_SAVE",
    "JPA_DIRTY_CHECKING",
    "PERSISTENT_COLLECTION_CHANGE",
    "REPOSITORY_SAVE",
    "REPOSITORY_DELETE",
}
CARD_STATUSES = {"SOURCE_VERIFIED", "PARTIALLY_VERIFIED"}
GENERIC_RESULT = re.compile(r"^(call|request|interaction|operation) (succeeds|fails|successful|failed)$", re.I)
PLACEHOLDER_STATE_PATTERN = re.compile(r"(?:^SOURCE_|^CONCRETE_|^DERIVED_|_OR_)")


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, location: str, message: str) -> None:
        self.errors.append(f"{location}: {message}")

    def warning(self, location: str, message: str) -> None:
        self.warnings.append(f"{location}: {message}")


def load_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("card document must be a mapping")
    return value


def source_slice(project_root: Path, location: str, result: ValidationResult, field: str) -> str | None:
    match = re.fullmatch(r"(src/.+?):(\d+)(?:-(\d+))?", str(location))
    if not match:
        result.error(field, "sourceLocation must be src/path:start[-end]")
        return None
    path = project_root / match.group(1)
    if not path.is_file():
        result.error(field, f"source path does not exist: {match.group(1)}")
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    start = int(match.group(2))
    end = int(match.group(3) or start)
    if start < 1 or end < start or end > len(lines):
        result.error(field, f"invalid line range {start}-{end}; file has {len(lines)} lines")
        return None
    return "\n".join(lines[start - 1 : end])


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def is_placeholder_state(value: Any) -> bool:
    return value in PLACEHOLDER_STATES or (isinstance(value, str) and bool(PLACEHOLDER_STATE_PATTERN.search(value)))


def validate_anchor(project_root: Path, model: Any, anchor: Any, result: ValidationResult, location: str) -> None:
    if not isinstance(anchor, str) or "#" not in anchor:
        result.error(location, "evidence must use src/path#symbol")
        return
    path_text, _symbol = anchor.split("#", 1)
    if not path_text.startswith("src/") or not (project_root / path_text).is_file():
        result.error(location, f"evidence path does not exist: {path_text}")
        return
    class_match = model.classes.get(_symbol)
    source_text = (project_root / path_text).read_text(encoding="utf-8")
    bodyless_class_pattern = rf"(?m)^\s*(?:(?:data|sealed|enum|open|abstract)\s+)*class\s+{re.escape(_symbol)}\b"
    class_is_anchored = (class_match is not None and class_match.path == path_text) or bool(
        re.search(bodyless_class_pattern, source_text)
    )
    if not model.declarations_for_evidence(anchor) and not class_is_anchored:
        result.error(location, f"symbol is not source-locatable: {anchor}")


def anchor_source_segment(project_root: Path, model: Any, anchor: str) -> str:
    path_text, symbol = anchor.split("#", 1)
    text = (project_root / path_text).read_text(encoding="utf-8")
    class_match = model.classes.get(symbol)
    if class_match is not None and class_match.path == path_text:
        return text[class_match.start : class_match.end + 1]
    bodyless_match = re.search(
        rf"(?m)^\s*(?:(?:data|sealed|enum|open|abstract)\s+)*class\s+{re.escape(symbol)}\b",
        text,
    )
    if bodyless_match:
        next_declaration = re.search(
            r"(?m)^\s*(?:(?:data|sealed|enum|open|abstract)\s+)*(?:class|interface|object)\s+",
            text[bodyless_match.end() :],
        )
        end = bodyless_match.end() + next_declaration.start() if next_declaration else len(text)
        return text[bodyless_match.start() : end]
    declarations = model.declarations_for_evidence(anchor)
    if declarations:
        declaration = declarations[0]
        return f"{declaration.header}\n{declaration.body}"
    return ""


def validate_source_assertion(project_root: Path, value: Any, result: ValidationResult, location: str) -> None:
    if not isinstance(value, dict):
        result.error(location, "must be a mapping")
        return
    expression = value.get("expression")
    source_location = value.get("sourceLocation")
    if not isinstance(expression, str) or not expression.strip():
        result.error(f"{location}.expression", "must be non-empty")
        return
    source = source_slice(project_root, source_location, result, f"{location}.sourceLocation")
    if source is not None and normalize_space(expression) not in normalize_space(source):
        result.error(location, f"expression is not present at {source_location}: {expression!r}")


def all_effects(card: dict[str, Any]) -> dict[str, dict[str, Any]]:
    effects: dict[str, dict[str, Any]] = {}
    for effect in card.get("effects", []):
        if isinstance(effect, dict) and isinstance(effect.get("id"), str):
            effects[effect["id"]] = effect
    return effects


def validate_card(project_root: Path, model: Any, card: dict[str, Any], result: ValidationResult, index: int) -> None:
    base = f"cards[{index}]"
    card_id = card.get("id")
    if not isinstance(card_id, str) or not card_id:
        result.error(f"{base}.id", "must be non-empty")
    if card.get("status") not in CARD_STATUSES:
        result.error(f"{base}.status", f"must be one of {sorted(CARD_STATUSES)}")
    operation_roots = card.get("operationRoots")
    if not isinstance(operation_roots, list) or not operation_roots:
        result.error(f"{base}.operationRoots", "must be a non-empty list")
        operation_roots = []
    root_evidence: set[str] = set()
    for root_index, root in enumerate(operation_roots):
        location = f"{base}.operationRoots[{root_index}]"
        if not isinstance(root, dict):
            result.error(location, "must be a mapping")
            continue
        evidence = root.get("evidence")
        validate_anchor(project_root, model, evidence, result, f"{location}.evidence")
        if isinstance(evidence, str):
            root_evidence.add(evidence)

    for path_index, call_path in enumerate(card.get("callPaths", [])):
        location = f"{base}.callPaths[{path_index}]"
        nodes = call_path.get("nodes") if isinstance(call_path, dict) else None
        if not isinstance(nodes, list) or len(nodes) < 2:
            result.error(f"{location}.nodes", "must contain at least two source symbols")
            continue
        for node_index, node in enumerate(nodes):
            validate_anchor(project_root, model, node, result, f"{location}.nodes[{node_index}]")
        if nodes[0] not in root_evidence and call_path.get("kind") == "ENTRYPOINT":
            result.error(location, "ENTRYPOINT call path must start at an operation root")
        for edge_index, (caller, callee) in enumerate(zip(nodes, nodes[1:])):
            if not model.edge_exists(caller, callee):
                result.error(f"{location}.nodes[{edge_index}]", f"source call edge is not proven: {caller} -> {callee}")

    branches = card.get("branches")
    if not isinstance(branches, list) or not branches:
        result.error(f"{base}.branches", "must be a non-empty list")
        branches = []
    branch_ids: set[str] = set()
    for branch_index, branch in enumerate(branches):
        location = f"{base}.branches[{branch_index}]"
        if not isinstance(branch, dict):
            result.error(location, "must be a mapping")
            continue
        branch_id = branch.get("id")
        if not isinstance(branch_id, str) or not branch_id:
            result.error(f"{location}.id", "must be non-empty")
        elif branch_id in branch_ids:
            result.error(f"{location}.id", f"duplicate branch id {branch_id}")
        else:
            branch_ids.add(branch_id)
        validate_source_assertion(project_root, branch.get("sourceCondition"), result, f"{location}.sourceCondition")
        outcome = branch.get("outcome")
        if outcome not in OUTCOME_KINDS:
            result.error(f"{location}.outcome", f"must be one of {sorted(OUTCOME_KINDS)}")

    effects = all_effects(card)
    if not effects:
        result.error(f"{base}.effects", "must contain source-backed effects")
    if len(effects) != len(card.get("effects", [])):
        result.error(f"{base}.effects", "effect ids must be present and unique")
    for effect_index, effect in enumerate(card.get("effects", [])):
        location = f"{base}.effects[{effect_index}]"
        kind = effect.get("kind") if isinstance(effect, dict) else None
        if kind not in EFFECT_KINDS:
            result.error(f"{location}.kind", f"must be one of {sorted(EFFECT_KINDS)}")
            continue
        evidence = effect.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            result.error(f"{location}.evidence", "must be a non-empty list")
        else:
            for evidence_index, anchor in enumerate(evidence):
                validate_anchor(project_root, model, anchor, result, f"{location}.evidence[{evidence_index}]")
        assertion = effect.get("sourceAssertion")
        if assertion is not None:
            validate_source_assertion(project_root, assertion, result, f"{location}.sourceAssertion")
        if kind == "MUTATION":
            if effect.get("mechanism") not in MUTATION_MECHANISMS:
                result.error(f"{location}.mechanism", f"must be one of {sorted(MUTATION_MECHANISMS)}")
            before_present = "stateBefore" in effect
            before_values_present = "stateBeforeValues" in effect
            after_present = "stateAfter" in effect
            value_flow = effect.get("valueFlow")
            transition_shapes = sum((before_present and after_present, before_values_present and after_present, value_flow is not None))
            if transition_shapes != 1:
                result.error(
                    location,
                    "mutation must use exactly one transition shape: stateBefore/stateAfter, stateBeforeValues/stateAfter, or valueFlow",
                )
            if before_present and after_present:
                before, after = effect.get("stateBefore"), effect.get("stateAfter")
                if is_placeholder_state(before) or is_placeholder_state(after):
                    result.error(location, f"relational/wildcard state is forbidden: {before!r} -> {after!r}")
                if before == after:
                    result.error(location, "mutation stateBefore and stateAfter must differ")
            if before_values_present and after_present:
                before_values, after = effect.get("stateBeforeValues"), effect.get("stateAfter")
                if not isinstance(before_values, list) or not before_values:
                    result.error(f"{location}.stateBeforeValues", "must be a non-empty concrete list")
                elif any(is_placeholder_state(value) for value in before_values) or is_placeholder_state(after):
                    result.error(location, "stateBeforeValues/stateAfter cannot contain relational or wildcard values")
                elif after in before_values:
                    result.error(location, "stateBeforeValues must exclude the post-state; split or remove the no-change path")
            if value_flow is not None:
                if not isinstance(value_flow, dict):
                    result.error(f"{location}.valueFlow", "must be a mapping")
                else:
                    evidence_segments = [
                        anchor_source_segment(project_root, model, anchor)
                        for anchor in evidence
                        if isinstance(anchor, str) and "#" in anchor
                    ] if isinstance(evidence, list) else []
                    for field_name in ("sourceBeforeExpression", "sourceAfterExpression"):
                        expression = value_flow.get(field_name)
                        if not isinstance(expression, str) or not expression.strip():
                            result.error(f"{location}.valueFlow.{field_name}", "must be a non-empty source expression")
                        elif not any(normalize_space(expression) in normalize_space(segment) for segment in evidence_segments):
                            result.error(
                                f"{location}.valueFlow.{field_name}",
                                f"expression is not present in the mutation evidence: {expression!r}",
                            )
        if kind in {"INTERACTION", "TASK", "EVENT"}:
            result_info = effect.get("locallyObservableResult")
            if not isinstance(result_info, dict):
                result.error(f"{location}.locallyObservableResult", "must describe concrete success and failure")
            else:
                for field_name in ("success", "failure"):
                    text = result_info.get(field_name)
                    if not isinstance(text, str) or not text.strip() or GENERIC_RESULT.fullmatch(text.strip()):
                        result.error(f"{location}.locallyObservableResult.{field_name}", "must be concrete and source-specific")
            if kind == "TASK":
                task_type = effect.get("taskType")
                task_type_assertion = effect.get("taskTypeAssertion")
                if not isinstance(task_type, str) or not task_type:
                    result.error(f"{location}.taskType", "must be non-empty")
                validate_source_assertion(project_root, task_type_assertion, result, f"{location}.taskTypeAssertion")
                if isinstance(task_type_assertion, dict):
                    expression = str(task_type_assertion.get("expression", ""))
                    if isinstance(task_type, str) and task_type not in expression:
                        result.error(f"{location}.taskTypeAssertion", "must contain the exact taskType literal")

    sequence = card.get("sequence", [])
    sequence_orders: list[int] = []
    for sequence_index, item in enumerate(sequence):
        location = f"{base}.sequence[{sequence_index}]"
        if not isinstance(item, dict):
            result.error(location, "must be a mapping")
            continue
        effect_ref = item.get("effectRef")
        if effect_ref not in effects:
            result.error(f"{location}.effectRef", f"unknown effect {effect_ref!r}")
        order = item.get("order")
        if not isinstance(order, int) or order < 1:
            result.error(f"{location}.order", "must be a positive integer")
        else:
            sequence_orders.append(order)
    if sequence_orders and sequence_orders != sorted(sequence_orders):
        result.error(f"{base}.sequence", "items must appear in source execution order")

    assembly = card.get("assembly", {})
    if not isinstance(assembly, dict):
        result.error(f"{base}.assembly", "must be a mapping")
        assembly = {}
    scenario_partitions = assembly.get("requiredScenarioPartitions", [])
    if not isinstance(scenario_partitions, list) or not scenario_partitions:
        result.error(f"{base}.assembly.requiredScenarioPartitions", "must be a non-empty list")
        scenario_partitions = []
    covered_branches: set[str] = set()
    partition_outcomes: set[str] = set()
    partition_ids: set[str] = set()
    for partition_index, partition in enumerate(scenario_partitions):
        location = f"{base}.assembly.requiredScenarioPartitions[{partition_index}]"
        partition_id = partition.get("id") if isinstance(partition, dict) else None
        if not isinstance(partition_id, str) or not partition_id:
            result.error(f"{location}.id", "must be non-empty")
        elif partition_id in partition_ids:
            result.error(f"{location}.id", f"duplicate scenario partition id {partition_id}")
        else:
            partition_ids.add(partition_id)
        refs = partition.get("branchRefs", []) if isinstance(partition, dict) else []
        effect_refs = partition.get("effectRefs", []) if isinstance(partition, dict) else []
        if not refs:
            result.error(f"{location}.branchRefs", "must be non-empty")
        for ref in refs:
            if ref not in branch_ids:
                result.error(f"{location}.branchRefs", f"unknown branch {ref!r}")
            covered_branches.add(ref)
        for ref in effect_refs:
            if ref not in effects:
                result.error(f"{location}.effectRefs", f"unknown effect {ref!r}")
        outcome = partition.get("outcome") if isinstance(partition, dict) else None
        if outcome not in OUTCOME_KINDS:
            result.error(f"{location}.outcome", f"must be one of {sorted(OUTCOME_KINDS)}")
        else:
            partition_outcomes.add(outcome)
    missing_branches = branch_ids - covered_branches
    if missing_branches:
        result.error(f"{base}.assembly", f"branches not assigned to scenario partitions: {sorted(missing_branches)}")
    branch_outcomes = {branch.get("outcome") for branch in branches if isinstance(branch, dict)}
    if not branch_outcomes <= partition_outcomes:
        result.error(f"{base}.assembly", f"scenario partitions omit outcome classes: {sorted(branch_outcomes - partition_outcomes)}")

    behavior_targets = assembly.get("behaviorTargets")
    if not isinstance(behavior_targets, dict) or not behavior_targets:
        result.error(f"{base}.assembly.behaviorTargets", "must map each independent Behavior target to scenario partition ids")
    else:
        assigned_partitions: set[str] = set()
        for target, target_partition_ids in behavior_targets.items():
            location = f"{base}.assembly.behaviorTargets[{target!r}]"
            if not isinstance(target, str) or not target:
                result.error(location, "Behavior target must be a non-empty string")
            if not isinstance(target_partition_ids, list) or not target_partition_ids:
                result.error(location, "must contain at least one scenario partition id")
                continue
            for partition_id in target_partition_ids:
                if partition_id not in partition_ids:
                    result.error(location, f"unknown scenario partition {partition_id!r}")
                if partition_id in assigned_partitions:
                    result.error(location, f"scenario partition is assigned to more than one Behavior: {partition_id!r}")
                assigned_partitions.add(partition_id)
        if assigned_partitions != partition_ids:
            result.error(
                f"{base}.assembly.behaviorTargets",
                f"must assign every scenario partition exactly once; missing={sorted(partition_ids - assigned_partitions)}",
            )

    unresolved = card.get("unresolved", [])
    if card.get("status") == "SOURCE_VERIFIED" and unresolved:
        result.error(f"{base}.unresolved", "SOURCE_VERIFIED card cannot contain unresolved facts")


def validate_document(document: dict[str, Any], project_root: Path) -> ValidationResult:
    result = ValidationResult()
    model = source_model(str(project_root.resolve()))
    if str(document.get("schemaVersion")) != "1.0":
        result.error("schemaVersion", "must be '1.0'")
    if document.get("artifactKind") != "SOURCE_FACT_CARD_CALIBRATION_SET":
        result.error("artifactKind", "must be SOURCE_FACT_CARD_CALIBRATION_SET")
    if document.get("releaseGate") != "NOT_GROUND_TRUTH":
        result.error("releaseGate", "calibration artifacts must be gated as NOT_GROUND_TRUTH")
    aggregate_calibrations = document.get("aggregateCalibrations")
    if not isinstance(aggregate_calibrations, list) or not aggregate_calibrations:
        result.error("aggregateCalibrations", "must be a non-empty list with identity and state domains")
    else:
        aggregate_ids: set[str] = set()
        for aggregate_index, aggregate in enumerate(aggregate_calibrations):
            location = f"aggregateCalibrations[{aggregate_index}]"
            if not isinstance(aggregate, dict):
                result.error(location, "must be a mapping")
                continue
            aggregate_ref = aggregate.get("aggregateRef")
            if not isinstance(aggregate_ref, str) or not aggregate_ref:
                result.error(f"{location}.aggregateRef", "must be non-empty")
            elif aggregate_ref in aggregate_ids:
                result.error(f"{location}.aggregateRef", f"duplicate aggregateRef {aggregate_ref}")
            else:
                aggregate_ids.add(aggregate_ref)
            if not isinstance(aggregate.get("identity"), str) or not aggregate.get("identity"):
                result.error(f"{location}.identity", "must name the source-backed identity field")
            validate_anchor(project_root, model, aggregate.get("identityEvidence"), result, f"{location}.identityEvidence")
            dimensions = aggregate.get("stateDimensions")
            if not isinstance(dimensions, list) or not dimensions:
                result.error(f"{location}.stateDimensions", "must be a non-empty list")
                continue
            dimension_ids: set[str] = set()
            for dimension_index, dimension in enumerate(dimensions):
                dim_location = f"{location}.stateDimensions[{dimension_index}]"
                name = dimension.get("name") if isinstance(dimension, dict) else None
                values = dimension.get("domainValues") if isinstance(dimension, dict) else None
                if not isinstance(name, str) or not name:
                    result.error(f"{dim_location}.name", "must be non-empty")
                elif name in dimension_ids:
                    result.error(f"{dim_location}.name", f"duplicate dimension {name}")
                else:
                    dimension_ids.add(name)
                if not isinstance(values, list) or not values:
                    result.error(f"{dim_location}.domainValues", "must be an explicit non-empty finite domain")
                elif any(value in PLACEHOLDER_STATES for value in values):
                    result.error(f"{dim_location}.domainValues", "cannot contain wildcard or relational placeholders")
                domain_evidence = dimension.get("domainEvidence")
                validate_anchor(project_root, model, domain_evidence, result, f"{dim_location}.domainEvidence")
                if isinstance(domain_evidence, str) and "#" in domain_evidence and isinstance(values, list):
                    segment = anchor_source_segment(project_root, model, domain_evidence)
                    for value in values:
                        if isinstance(value, str) and not re.search(rf"\b{re.escape(value)}\b", segment):
                            result.error(
                                f"{dim_location}.domainValues",
                                f"value {value!r} is not declared in {domain_evidence}",
                            )
    cards = document.get("cards")
    if not isinstance(cards, list) or not cards:
        result.error("cards", "must be a non-empty list")
        return result
    ids: set[str] = set()
    for index, card in enumerate(cards):
        if not isinstance(card, dict):
            result.error(f"cards[{index}]", "must be a mapping")
            continue
        card_id = card.get("id")
        if isinstance(card_id, str):
            if card_id in ids:
                result.error(f"cards[{index}].id", f"duplicate card id {card_id}")
            ids.add(card_id)
        validate_card(project_root, model, card, result, index)
    return result


def assembly_preview(document: dict[str, Any]) -> dict[str, Any]:
    behavior_index: dict[str, dict[str, Any]] = {}
    for card in document.get("cards", []):
        assembly = card.get("assembly", {})
        partitions = {item.get("id"): item for item in assembly.get("requiredScenarioPartitions", [])}
        for behavior_target, partition_ids in assembly.get("behaviorTargets", {}).items():
            behavior = behavior_index.setdefault(
                behavior_target,
                {"behaviorTarget": behavior_target, "sourceFactCardRefs": [], "scenarios": []},
            )
            if card.get("id") not in behavior["sourceFactCardRefs"]:
                behavior["sourceFactCardRefs"].append(card.get("id"))
            for partition_id in partition_ids:
                item = partitions[partition_id]
                behavior["scenarios"].append(
                    {
                        "id": item.get("id"),
                        "outcome": item.get("outcome"),
                        "branchRefs": item.get("branchRefs", []),
                        "effectRefs": item.get("effectRefs", []),
                    }
                )
    behaviors = list(behavior_index.values())
    for behavior in behaviors:
        scenarios = behavior["scenarios"]
        behavior["scenarioCount"] = len(scenarios)
        behavior["scenarioOutcomeCounts"] = {
            outcome: sum(1 for item in scenarios if item.get("outcome") == outcome)
            for outcome in sorted(OUTCOME_KINDS)
            if any(item.get("outcome") == outcome for item in scenarios)
        }
    return {
        "artifactKind": "BEHAVIOR_ASSEMBLY_PREVIEW",
        "releaseGate": "NOT_GROUND_TRUTH",
        "sourceRevision": document.get("sourceRevision"),
        "behaviors": behaviors,
        "totals": {
            "cards": len(document.get("cards", [])),
            "behaviorTargets": len(behaviors),
            "requiredScenarios": sum(item["scenarioCount"] for item in behaviors),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cards", type=Path)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--preview", action="store_true", help="print the non-Ground-Truth assembly preview")
    parser.add_argument("--json", action="store_true", help="emit validation result as JSON")
    args = parser.parse_args()

    try:
        document = load_yaml(args.cards)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    result = validate_document(document, args.project_root)
    if args.json:
        print(json.dumps({"errors": result.errors, "warnings": result.warnings}, ensure_ascii=False, indent=2))
    else:
        print(f"Source Fact Card validation: {len(result.errors)} errors, {len(result.warnings)} warnings")
        for message in result.errors:
            print(f"ERROR {message}")
        for message in result.warnings:
            print(f"WARNING {message}")
    if args.preview and not result.errors:
        print(yaml.safe_dump(assembly_preview(document), allow_unicode=True, sort_keys=False, width=140))
    return 1 if result.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
