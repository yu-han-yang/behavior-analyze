#!/usr/bin/env python3
"""Compile the state-chain readable DSL bundle into canonical DSL 2.0."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

try:
    import yaml  # type: ignore
except ImportError as exc:  # pragma: no cover - environment diagnostic
    raise SystemExit("PyYAML is required to compile readable DSL.") from exc

from profile_validation import PROFILE_TO_ASPECT, STANDARD_PROFILES


STEP_KINDS = {
    "observe": "INVOKE",
    "invoke": "INVOKE",
    "require": "VALIDATE",
    "transition": "STATE_CHANGE",
    "action": "ACTION",
    "publish": "PUBLISH_EVENT",
    "consume": "CONSUME_EVENT",
    "createTask": "CREATE_TASK",
    "wait": "WAIT",
    "applyRule": "APPLY_RULE",
    "humanTask": "HUMAN_TASK",
    "callBehavior": "CALL_BEHAVIOR",
    "compensate": "COMPENSATE",
    "return": "RETURN",
}


def load_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def require_map(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a mapping")
    return value


def require_list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    return value


def is_src_path(value: str) -> bool:
    normalized = value.rstrip("/")
    return normalized == "src" or normalized.startswith("src/")


def read_bundle(path: Path) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any], list[dict[str, Any]]]:
    if path.is_file():
        root = require_map(load_yaml(path), str(path))
        behaviors_raw = root.get("behaviors", [])
        behaviors = [require_map(item, f"{path}:behaviors") for item in require_list(behaviors_raw, "behaviors")]
        evidence = [require_map(item, "evidence") for item in require_list(root.get("evidence", []), "evidence")]
        assessment = require_map(root.get("modelAssessment", {}), "modelAssessment")
        profile_documents = [require_map(item, "profileDocuments") for item in require_list(root.get("profileDocuments", []), "profileDocuments")]
        return root, behaviors, evidence, assessment, profile_documents

    index_path = path / "index.yaml"
    if not index_path.is_file():
        raise ValueError(f"readable bundle requires {index_path}")
    root = require_map(load_yaml(index_path), str(index_path))

    behaviors: list[dict[str, Any]] = []
    behavior_dir = path / "behaviors"
    for behavior_path in sorted(behavior_dir.glob("*.yaml")) if behavior_dir.is_dir() else []:
        document = require_map(load_yaml(behavior_path), str(behavior_path))
        behavior = document.get("behavior", document)
        behaviors.append(require_map(behavior, str(behavior_path)))

    evidence_path = path / "evidence.yaml"
    evidence_document = require_map(load_yaml(evidence_path), str(evidence_path)) if evidence_path.is_file() else {}
    evidence = [require_map(item, "evidence") for item in require_list(evidence_document.get("evidence", []), "evidence")]

    assessment_path = path / "assessment.yaml"
    assessment_document = require_map(load_yaml(assessment_path), str(assessment_path)) if assessment_path.is_file() else {}
    assessment = require_map(assessment_document.get("modelAssessment", assessment_document), "modelAssessment")

    profile_documents: list[dict[str, Any]] = []
    profile_dir = path / "profiles"
    for profile_path in sorted(profile_dir.glob("*.yaml")) if profile_dir.is_dir() else []:
        profile_documents.append(require_map(load_yaml(profile_path), str(profile_path)))

    return root, behaviors, evidence, assessment, profile_documents


def compile_step(raw_step: Any, index: int, fallback_evidence: list[str]) -> tuple[dict[str, Any], str | None]:
    step = require_map(raw_step, f"chain[{index}]")
    semantic_keys = [key for key in STEP_KINDS if key in step]
    if len(semantic_keys) != 1:
        raise ValueError(f"chain[{index}] must contain exactly one semantic step key, found {semantic_keys}")
    semantic = semantic_keys[0]
    payload_raw = step[semantic]
    payload = payload_raw if isinstance(payload_raw, dict) else {"value": payload_raw}
    node_id = str(step.get("id") or f"s{index + 1}-{semantic}")
    evidence = step.get("evidence", fallback_evidence)
    evidence_refs = [str(item) for item in require_list(evidence, f"chain[{index}].evidence")]
    if not evidence_refs:
        raise ValueError(f"chain[{index}] requires evidence or behavior-level fallback evidence")

    node: dict[str, Any] = {"id": node_id, "kind": STEP_KINDS[semantic]}
    transition_ref: str | None = None

    if semantic in {"observe", "invoke", "publish", "consume", "createTask"}:
        if payload.get("operation"):
            node["operationRef"] = payload["operation"]
        if payload.get("interaction"):
            node["interactionRef"] = payload["interaction"]
        description = payload.get("purpose") or payload.get("event") or payload.get("description")
        if description:
            node["action"] = description
    elif semantic == "require":
        node["condition"] = payload.get("condition") or payload.get("value")
        if payload.get("aggregate"):
            node["aggregateRef"] = payload["aggregate"]
        if payload.get("invariant"):
            node["invariantRef"] = payload["invariant"]
    elif semantic == "transition":
        transition_ref = payload.get("ref")
        if not transition_ref:
            raise ValueError(f"chain[{index}].transition.ref is required")
        node["transitionRef"] = transition_ref
        node["aggregateRef"] = payload.get("aggregate")
        if not node["aggregateRef"]:
            raise ValueError(f"chain[{index}].transition.aggregate is required")
        if payload.get("operation"):
            node["operationRef"] = payload["operation"]
        if payload.get("interaction"):
            node["interactionRef"] = payload["interaction"]
        if payload.get("effect"):
            node["action"] = payload["effect"]
        if payload.get("to"):
            node["effects"] = [f"{payload['aggregate']}={payload['to']}"]
        node["stateBefore"] = payload.get("from")
        node["stateAfter"] = payload.get("to")
    elif semantic == "action":
        node["action"] = payload.get("description") or payload.get("value")
    elif semantic == "wait":
        node["condition"] = payload.get("condition") or payload.get("value")
    elif semantic == "applyRule":
        node["ruleRef"] = payload.get("rule") or payload.get("value")
    elif semantic == "humanTask":
        node["humanTaskRef"] = payload.get("task") or payload.get("value")
    elif semantic == "callBehavior":
        node["behaviorRef"] = payload.get("behavior") or payload.get("value")
    elif semantic == "compensate":
        node["compensationForNodeRef"] = payload.get("forStep")
        if payload.get("interaction"):
            node["interactionRef"] = payload["interaction"]
        if payload.get("operation"):
            node["operationRef"] = payload["operation"]
    elif semantic == "return":
        node["outcomeRef"] = payload.get("outcome") or payload.get("value")

    node["evidenceRefs"] = evidence_refs
    return node, transition_ref


def compile_chain(raw_chain: Any, fallback_evidence: list[str]) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[str]]:
    chain = require_list(raw_chain, "chain")
    if not chain:
        raise ValueError("behavior path chain must not be empty")
    nodes: list[dict[str, Any]] = []
    transitions: list[str] = []
    for index, raw_step in enumerate(chain):
        node, transition_ref = compile_step(raw_step, index, fallback_evidence)
        if any(existing["id"] == node["id"] for existing in nodes):
            raise ValueError(f"duplicate step ID {node['id']!r} in one path")
        nodes.append(node)
        if transition_ref:
            transitions.append(transition_ref)
    edges = [
        {"from": nodes[index]["id"], "to": nodes[index + 1]["id"], "kind": "SEQUENCE"}
        for index in range(len(nodes) - 1)
    ]
    return nodes, edges, transitions


def compile_outcome(raw: Any, fallback_evidence: list[str]) -> dict[str, Any]:
    outcome = require_map(raw, "outcome")
    compiled: dict[str, Any] = {
        "id": outcome["id"],
        "kind": outcome["kind"],
        "scenarioRefs": [str(item) for item in require_list(outcome.get("paths", []), "outcome.paths")],
        "result": outcome["result"],
        "observable": outcome["observable"],
        "aggregateStates": require_map(outcome.get("finalState", {}), "outcome.finalState"),
        "evidenceRefs": [str(item) for item in require_list(outcome.get("evidence", fallback_evidence), "outcome.evidence")],
    }
    if outcome.get("failure"):
        failure = require_map(outcome["failure"], "outcome.failure")
        compiled["failure"] = {
            "failingNodeRef": failure["failingStep"],
            "sourceDiscriminator": failure["discriminator"],
            "violatedRule": failure["violatedRule"],
            "condition": failure["condition"],
        }
    if outcome.get("residualState"):
        compiled["residualState"] = outcome["residualState"]
    return compiled


def compile_behavior(raw: dict[str, Any]) -> dict[str, Any]:
    behavior = raw.get("behavior", raw)
    behavior = require_map(behavior, "behavior")
    fallback_evidence = [str(item) for item in require_list(behavior.get("evidence", []), "behavior.evidence")]
    if not fallback_evidence:
        raise ValueError(f"behavior {behavior.get('id')!r} requires evidence")

    trigger_raw = behavior.get("trigger")
    trigger = trigger_raw if isinstance(trigger_raw, dict) else {"kind": "OPERATION", "operationRef": trigger_raw}
    if "operation" in trigger:
        trigger = {"kind": trigger.get("kind", "OPERATION"), "operationRef": trigger["operation"]}

    outcomes = [compile_outcome(item, fallback_evidence) for item in require_list(behavior.get("outcomes", []), "behavior.outcomes")]
    outcome_by_path: dict[str, str] = {}
    for outcome in outcomes:
        for path in outcome["scenarioRefs"]:
            if path in outcome_by_path:
                raise ValueError(f"path {path!r} maps to multiple outcomes")
            outcome_by_path[path] = outcome["id"]

    main_nodes, main_edges, main_transitions = compile_chain(behavior.get("chain"), fallback_evidence)
    scenarios: list[dict[str, Any]] = [{
        "id": "main",
        "name": "Main state-transition path",
        "type": "MAIN",
        "entryNode": main_nodes[0]["id"],
        "nodes": main_nodes,
        "edges": main_edges,
    }]
    state_paths: list[dict[str, Any]] = [{
        "scenarioRef": "main",
        "transitionRefs": main_transitions,
        "outcomeRef": outcome_by_path.get("main"),
    }]

    for alternative in require_list(behavior.get("alternatives", []), "behavior.alternatives"):
        alt = require_map(alternative, "alternative")
        alt_id = str(alt["id"])
        nodes, edges, transition_refs = compile_chain(alt.get("chain"), fallback_evidence)
        scenario_type = alt.get("type")
        if not scenario_type:
            outcome_id = outcome_by_path.get(alt_id)
            outcome_kind = next((item["kind"] for item in outcomes if item["id"] == outcome_id), "")
            scenario_type = "FAILURE" if outcome_kind in {"PARTIAL_FAILURE", "BUSINESS_FAILURE", "COMPENSATED"} else "ALTERNATIVE"
        scenario: dict[str, Any] = {
            "id": alt_id,
            "name": alt.get("name", alt_id),
            "type": scenario_type,
            "entryNode": nodes[0]["id"],
            "nodes": nodes,
            "edges": edges,
        }
        if alt.get("when"):
            scenario["preconditions"] = [alt["when"]]
        scenarios.append(scenario)
        state_paths.append({
            "scenarioRef": alt_id,
            "transitionRefs": transition_refs,
            "outcomeRef": outcome_by_path.get(alt_id),
        })

    for path in state_paths:
        if not path["outcomeRef"]:
            raise ValueError(f"behavior {behavior.get('id')!r} path {path['scenarioRef']!r} has no outcome")
    if not any(path["transitionRefs"] for path in state_paths):
        raise ValueError(f"behavior {behavior.get('id')!r} has no state transition; keep it as an Operation")

    compiled: dict[str, Any] = {
        "id": behavior["id"],
        "name": behavior["name"],
        "goal": behavior["goal"],
        "trigger": trigger,
        "serviceScope": behavior.get("services", []),
        "aggregateScope": behavior.get("aggregates", []),
        "stateChain": {
            "initial": require_map(behavior.get("initialState", {}), "behavior.initialState"),
            "paths": state_paths,
        },
        "scenarios": scenarios,
        "outcomes": outcomes,
        "evidenceRefs": fallback_evidence,
        "confidence": behavior.get("confidence", "MEDIUM"),
    }

    if behavior.get("preconditions"):
        compiled["preconditions"] = []
        for raw_precondition in require_list(behavior["preconditions"], "behavior.preconditions"):
            precondition = require_map(raw_precondition, "precondition").copy()
            precondition["evidenceRefs"] = precondition.pop("evidence", fallback_evidence)
            compiled["preconditions"].append(precondition)
    if behavior.get("bindings"):
        compiled["bindings"] = []
        for raw_binding in require_list(behavior["bindings"], "behavior.bindings"):
            binding = require_map(raw_binding, "binding").copy()
            binding["evidenceRefs"] = binding.pop("evidence", fallback_evidence)
            compiled["bindings"].append(binding)
    if behavior.get("invariants"):
        compiled["invariantRefs"] = behavior["invariants"]

    profile_refs = require_map(behavior.get("profileRefs", {}), "behavior.profileRefs")
    for key, value in profile_refs.items():
        compiled[key] = value
    return compiled


def default_assessment(enabled_profiles: list[str], profile_evidence: dict[str, list[str]]) -> dict[str, Any]:
    coverage = []
    for profile in STANDARD_PROFILES:
        if profile in enabled_profiles:
            coverage.append({
                "profile": profile,
                "status": "ENABLED",
                "reason": "The readable bundle contains a source-backed profile document.",
                "evidenceRefs": profile_evidence.get(profile, []),
            })
        else:
            coverage.append({
                "profile": profile,
                "status": "UNKNOWN",
                "reason": "The profile was not assessed from the allowed src-only evidence in this bundle.",
                "evidenceRefs": [],
            })
    return {
        "profileCoverage": coverage,
        "concerns": [],
        "unmodeledContent": [],
        "unsupportedExpectedCapabilities": [],
        "unresolvedQuestions": [],
    }


def collect_evidence_refs(value: Any) -> set[str]:
    refs: set[str] = set()
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "evidenceRefs" and isinstance(child, list):
                refs.update(str(item) for item in child)
            else:
                refs.update(collect_evidence_refs(child))
    elif isinstance(value, list):
        for child in value:
            refs.update(collect_evidence_refs(child))
    return refs


def compile_bundle(path: Path) -> dict[str, Any]:
    root, behavior_documents, evidence, assessment, profile_documents = read_bundle(path)
    if str(root.get("readableDslVersion")) != "1.0":
        raise ValueError("readableDslVersion must be \"1.0\"")

    model = require_map(root.get("model"), "model")
    source_scope = require_map(root.get("sourceScope"), "sourceScope")
    if source_scope.get("root") != "src":
        raise ValueError("sourceScope.root must be exactly 'src'")
    included = [str(item) for item in require_list(source_scope.get("included", ["src"]), "sourceScope.included")]
    excluded = [str(item) for item in require_list(source_scope.get("excluded", []), "sourceScope.excluded")]
    invalid_paths = [item for item in included if not is_src_path(item)]
    if invalid_paths:
        raise ValueError(f"sourceScope.included contains paths outside src: {invalid_paths}")

    catalog = require_map(root.get("catalog"), "catalog")
    aspects: dict[str, Any] = {}
    enabled_profiles: list[str] = []
    profile_evidence: dict[str, list[str]] = {}
    for document in profile_documents:
        profile = document.get("profile")
        if profile not in PROFILE_TO_ASPECT:
            raise ValueError(f"unknown profile document {profile!r}")
        aspect_key = document.get("aspectKey", PROFILE_TO_ASPECT[profile])
        if aspect_key != PROFILE_TO_ASPECT[profile]:
            raise ValueError(f"profile {profile!r} must use aspectKey {PROFILE_TO_ASPECT[profile]!r}")
        if aspect_key in aspects:
            raise ValueError(f"duplicate aspect document {aspect_key!r}")
        content = require_map(document.get("content"), f"profile {profile}")
        aspects[aspect_key] = content
        enabled_profiles.append(profile)
        profile_evidence[profile] = sorted(collect_evidence_refs(content))

    compiled_behaviors = [compile_behavior(document) for document in behavior_documents]
    if not compiled_behaviors:
        raise ValueError("readable bundle contains no behavior files")

    model_assessment = assessment or default_assessment(enabled_profiles, profile_evidence)
    compiled = {
        "dslVersion": "2.0",
        "profiles": ["core", *enabled_profiles],
        "model": model,
        "analysisScope": {
            "repositories": [model.get("name", model.get("id", "src-model"))],
            "includedPaths": included,
            "excludedPaths": excluded,
            "entrypointKinds": source_scope.get("entrypointKinds", []),
            "inputs": ["source:src"],
            "missingInputs": [],
            "assumptions": source_scope.get("assumptions", []),
        },
        "services": require_list(catalog.get("services", []), "catalog.services"),
        "contracts": require_list(catalog.get("contracts", []), "catalog.contracts"),
        "aggregates": require_list(catalog.get("aggregates", []), "catalog.aggregates"),
        "interactions": require_list(catalog.get("interactions", []), "catalog.interactions"),
        "behaviors": compiled_behaviors,
        "evidence": evidence,
        "aspects": aspects,
        "modelAssessment": model_assessment,
    }
    return compiled


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compile state-chain readable DSL to canonical DSL 2.0.")
    parser.add_argument("input", type=Path, help="Readable YAML file or bundle directory")
    parser.add_argument("--output", default="-", help="Output YAML path or '-' for stdout")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        compiled = compile_bundle(args.input)
        rendered = yaml.safe_dump(compiled, sort_keys=False, allow_unicode=True, width=120)
        if args.output == "-":
            sys.stdout.write(rendered)
        else:
            Path(args.output).write_text(rendered, encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
