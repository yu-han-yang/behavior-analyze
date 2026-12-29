#!/usr/bin/env python3
"""Validate a complete independently annotated Business Behavior Ground Truth batch."""

from __future__ import annotations

import argparse
import copy
import difflib
import itertools
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from source_analysis import source_model


SCHEMA_VERSION = "2.4"
FORBIDDEN_STATES = {
    "ANY",
    "UNKNOWN",
    "UNSPECIFIED",
    "SOURCE_DEPENDENT",
    "SOURCE_CONSTRAINED",
}
SCENARIO_KINDS = {"MAIN", "ALTERNATIVE", "FAILURE", "RECOVERY"}
OUTCOME_KINDS = {
    "SUCCESS",
    "ACCEPTED",
    "BUSINESS_FAILURE",
    "PARTIAL_FAILURE",
    "RECOVERED",
    "COMPENSATED",
}
OTHER_STEP_KINDS = {
    "READ",
    "VALIDATE",
    "DECISION",
    "ACTION",
    "CONSUME_EVENT",
    "WAIT",
    "RETURN",
}
INTERACTION_STEP_KINDS = {"INTERACTION", "CREATE_TASK", "PUBLISH_EVENT"}
OPERATION_CLASSIFICATIONS = {
    "BEHAVIOR_TRIGGER",
    "SUPPORTING_OPERATION",
    "PURE_READ",
    "TECHNICAL_ONLY",
    "UNKNOWN_CONFIRMED",
}
OPERATION_DISPOSITIONS = {
    "DIRECT_BEHAVIOR",
    "MERGED_INTO",
    "EXCLUDED",
    "NOT_APPLICABLE",
    "UNRESOLVED",
}
MUTATION_DISPOSITIONS = {"INCLUDED", "EXCLUDED", "UNRESOLVED"}
INTERACTION_USAGE_DISPOSITIONS = {
    "REFERENCED_BY_BEHAVIOR",
    "SUPPORTING_ONLY",
    "EXCLUDED",
    "UNRESOLVED",
}
CORRELATION_DISPOSITIONS = {"BOUND", "NO_EXPLICIT_BINDING", "UNRESOLVED"}
TRANSPORTS = {"REST", "GRAPHQL", "RPC", "KAFKA", "PERSISTENT_TASK", "IN_PROCESS_EVENT"}
OPERATION_REASON_CODES = {
    "PURE_READ",
    "TECHNICAL_ONLY",
    "REMOTE_ONLY_NO_LOCAL_TRANSITION",
    "MERGED_WITH_ANOTHER_ENTRYPOINT",
    "ROLLED_BACK_BEFORE_OBSERVABLE_COMMIT",
    "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE",
    "NO_PERSISTED_BUSINESS_STATE",
    "DUPLICATE_ENTRYPOINT",
    "INSUFFICIENT_EVIDENCE",
}
MUTATION_REASON_CODES = {
    "NON_BUSINESS_WRITE",
    "ROLLED_BACK_BEFORE_OBSERVABLE_COMMIT",
    "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE",
    "NO_PERSISTED_BUSINESS_STATE",
    "DUPLICATE_MUTATION",
    "REMOTE_AUTHORITY_ONLY",
    "INSUFFICIENT_EVIDENCE",
}
BRANCH_DISPOSITIONS = {"SCENARIO", "EXCLUDED", "UNRESOLVED"}
TRIGGER_ROLES = {"PRIMARY", "ALTERNATIVE_ENTRYPOINT"}
REVIEW_STATUSES = {"UNREVIEWED", "VERIFIED", "GOLD"}
REACHABILITY_DISPOSITIONS = {"PROVEN", "NO_ENTRYPOINT_PATH", "UNRESOLVED"}
SOURCE_CONDITION_KINDS = {"PREDICATE", "ELSE", "EARLY_RETURN", "THROW", "UNCONDITIONAL"}
COMMIT_DISPOSITIONS = {"COMMITTED", "NO_CHANGE", "ROLLED_BACK", "PARTIAL_COMMIT", "ASYNC_ACCEPTED"}
PRE_STATE_PROOF_KINDS = {"GUARD", "QUERY_RESULT", "CONSTRUCTOR_DEFAULT", "INVARIANT", "UNGUARDED_FINITE_DOMAIN"}
BEHAVIOR_OMISSION_REASON_CODES = {
    "TECHNICAL_OBSERVABILITY",
    "AUTHORIZATION_OR_AUDIT_ONLY",
    "DUPLICATE_ATOMIC_BOUNDARY",
    "NON_BUSINESS_PERSISTENCE",
    "ROLLED_BACK_BEFORE_OBSERVABLE_COMMIT",
    "OUTSIDE_BEHAVIOR_BOUNDARY",
}
TERMINAL_EFFECT_KINDS = {
    "READ_ONLY",
    "REMOTE_ONLY",
    "ROLLED_BACK",
    "NON_BUSINESS_PERSISTENCE",
    "NO_PERSISTENCE",
    "REQUEST_DERIVED_WRITE",
}
ATOMIC_OPERATION_CONJUNCTION = re.compile(r"(?:\band/or\b|\bor\b|\beller\b|,\s*(?:or|eller)\b)", re.IGNORECASE)
SOURCE_LOCATION_PATTERN = re.compile(r"^(src/[^:#]+):(\d+)(?:-(\d+))?$")
GENERATED_MARKER_PATTERN = re.compile(
    r"(?:\bsource[_ -]?fact[_ -]?\d+\b|\bhandler vocabulary\b|\bterminal vocabulary\b|\bentry vocabulary\b)",
    re.IGNORECASE,
)
PLACEHOLDER_SOURCE_CONDITION = re.compile(r"^(?:scenario|guard|branch|condition)\s+arm\b", re.IGNORECASE)
ANNOTATION_STATUS_PATTERN = re.compile(r"^(?:IN_PROGRESS|UNREVIEWED_COMPLETE|VERIFIED|GOLD|ANNOTATOR_[A-Z0-9_]+_UNREVIEWED_COMPLETE)$")
NORMALIZED_TEMPLATE_SIMILARITY = 0.85
MAX_DOMINANT_EXCLUSION_REASON_SHARE = 0.70
GENERIC_OPERATION_REASON_FRAGMENTS = (
    "performs request-dependent writes, remote effects, task orchestration, or a wider branch-dependent flow",
    "request-dependent writes, remote effects, task orchestration",
)
GENERIC_OBSERVABLE_PREFIXES = (
    "the caller observes successful completion or accepted persistence",
    "the caller observes an exception, failed response, or task retry/failure",
)
GENERIC_OBSERVABLE_EXACT = {
    "returns normally to the local caller",
    "propagates or handles a call failure locally",
}
SYNTHETIC_TARGET_SERVICE = re.compile(r"(?:^this-remote-authority$|-remote-authority$)", re.IGNORECASE)
GENERIC_CLIENT_OPERATIONS = {
    "call",
    "exchange",
    "execute",
    "getforentity",
    "postforentity",
    "put",
}
GENERIC_PERSISTENT_TASK_OPERATIONS = {"createtask", "persist", "save"}
FORBIDDEN_EVIDENCE_PARTS = (
    "/.codex/skills/",
    "business-behavior/",
    "generated/full.dsl",
    "extract_business_behavior",
    "analyze_business_behavior",
    "business-behavior-coverage-prompt",
)
CIRCULAR_EXCLUSION_PATTERN = re.compile(
    r"(?:\b(?:excluded|included|classification|disposition)\b\s*(?:because|therefore|so)|"
    r"\b(?:not\s+(?:a\s+)?behavior|no\s+(?:included\s+)?mutation)\b[\s\S]{0,100}\b(?:because|since|excluded|included)\b|"
    r"\b(?:validator|census)\b[\s\S]{0,80}\b(?:requires|says|accepts|rejects)\b|"
    r"(?:已排除|不是行为|没有已纳入变更)[\s\S]{0,80}(?:因为|所以|已排除))",
    re.IGNORECASE,
)
IDENTIFIER_FIELD_PATTERN = re.compile(
    r"\b((?:[A-Za-z_À-ž][\wÀ-ž]*)?(?:id|ident(?:er|set)?|uuid|key|nummer)|fagsak|behandling|oppdrag|journalpost)\s*=",
    re.IGNORECASE,
)
EFFECT_SCOPES = {"LOCAL_STATE", "CROSS_SERVICE"}


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    counts: dict[str, Any] = field(default_factory=dict)

    def add(self, location: str, message: str) -> None:
        self.errors.append(f"{location}: {message}")

    def warn(self, location: str, message: str) -> None:
        self.warnings.append(f"{location}: {message}")


def non_empty_string(value: Any, location: str, result: ValidationResult) -> str | None:
    if not isinstance(value, str) or not value.strip():
        result.add(location, "must be a non-empty string")
        return None
    return value.strip()


def string_list(value: Any, location: str, result: ValidationResult, *, non_empty: bool = True) -> list[str]:
    if not isinstance(value, list) or (non_empty and not value):
        requirement = "a non-empty list" if non_empty else "a list"
        result.add(location, f"must be {requirement}")
        return []
    output: list[str] = []
    for index, item in enumerate(value):
        parsed = non_empty_string(item, f"{location}[{index}]", result)
        if parsed is not None:
            output.append(parsed)
    return output


def source_fact_list(value: Any, location: str, result: ValidationResult) -> list[str]:
    facts = string_list(value, location, result)
    for index, fact in enumerate(facts):
        if len(fact.strip()) < 12:
            result.add(f"{location}[{index}]", "must state a concrete source fact rather than a label")
    return facts


def validate_reason_code(
    value: Any,
    allowed: set[str],
    location: str,
    result: ValidationResult,
    *,
    unresolved: bool = False,
) -> str | None:
    reason_code = non_empty_string(value, location, result)
    if reason_code is not None and reason_code not in allowed:
        result.add(location, f"must be one of {sorted(allowed)}")
    if unresolved and reason_code != "INSUFFICIENT_EVIDENCE":
        result.add(location, "UNRESOLVED requires reasonCode INSUFFICIENT_EVIDENCE")
    if not unresolved and reason_code == "INSUFFICIENT_EVIDENCE":
        result.add(location, "INSUFFICIENT_EVIDENCE may only be used with UNRESOLVED")
    return reason_code


def concrete_state(value: Any, location: str, result: ValidationResult) -> str | None:
    state = non_empty_string(value, location, result)
    if state is None:
        return None
    normalized = state.upper()
    if normalized in FORBIDDEN_STATES or normalized.startswith("SOURCE_"):
        result.add(location, f"wildcard or unresolved state {state!r} is forbidden in a verified transition")
        return None
    if "*" in state:
        result.add(location, f"wildcard state {state!r} is forbidden in a verified transition")
        return None
    return state


def validate_non_circular_exclusion_text(value: Any, location: str, result: ValidationResult) -> None:
    texts = value if isinstance(value, list) else [value]
    for index, text in enumerate(texts):
        if isinstance(text, str) and CIRCULAR_EXCLUSION_PATTERN.search(text):
            suffix = f"[{index}]" if isinstance(value, list) else ""
            result.add(f"{location}{suffix}", "circular annotation-language justification is forbidden; cite executable source facts")


def normalize_state_token(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def source_expression_supports_state(state: str, expression: Any, proof_kind: str | None, *, post_state: bool) -> bool:
    if not isinstance(expression, str) or not expression.strip():
        return False
    normalized_state = normalize_state_token(state)
    normalized_expression = normalize_state_token(expression)
    if normalized_state and normalized_state in normalized_expression:
        return True
    upper = state.upper()
    expression_lower = expression.lower()
    if upper == "ACTIVE":
        if proof_kind == "QUERY_RESULT" and any(token in expression_lower for token in ("aktiv", "active", "current", "gjeldende")):
            return True
        return bool(re.search(r"\b(?:aktiv|active)\b[\s\S]{0,40}(?:=\s*true|aktiv|active)", expression_lower))
    if upper == "INACTIVE":
        return bool(re.search(r"\b(?:aktiv|active)\b[\s\S]{0,40}=\s*false", expression_lower))
    if upper in {"NON_EXISTENT", "NOT_CREATED"}:
        return (
            proof_kind == "CONSTRUCTOR_DEFAULT"
            or (proof_kind == "GUARD" and "null" in expression_lower)
            or any(token in expression_lower for token in ("save(", "persist(", "taskrepository"))
        )
    if upper in {"PERSISTED", "CREATED", "PRESENT"}:
        return post_state and bool(re.search(r"\.(?:save|saveandflush|persist|insert)\s*\(", expression_lower))
    if upper in {"DELETED", "REMOVED", "NON_EXISTENT"} and post_state:
        return bool(re.search(r"\.(?:delete|deletebyid|remove)\s*\(", expression_lower))
    if upper.startswith("CURRENT_"):
        return proof_kind in {"QUERY_RESULT", "INVARIANT"}
    if upper.startswith("REQUESTED_"):
        return post_state and bool(re.search(r"=\s*[A-Za-z_À-ž][\wÀ-ž.]*", expression))
    if upper == "RECORDED":
        return post_state and "=" in expression and "null" not in expression_lower
    if upper == "NOT_RECORDED":
        return not post_state and "null" in expression_lower
    return False


def validate_source_backed_state(
    state: Any,
    expression: Any,
    proof_kind: str | None,
    location: str,
    result: ValidationResult,
    *,
    post_state: bool,
) -> None:
    if isinstance(state, str) and not source_expression_supports_state(state, expression, proof_kind, post_state=post_state):
        result.add(location, f"state value {state!r} is not supported by the anchored source expression")


def evidence_source_text(value: Any, project_root: Path | None, source_cache: dict[Path, str]) -> str:
    if project_root is None or not isinstance(value, list):
        return ""
    segments: list[str] = []
    model = source_model(str(project_root.resolve()))
    for evidence in value:
        if isinstance(evidence, str):
            declarations = model.declarations_for_evidence(evidence)
            if declarations:
                segments.extend(f"{declaration.header}\n{declaration.body}" for declaration in declarations)
            else:
                segment = evidence_symbol_segment(evidence, project_root, source_cache)
                if segment:
                    segments.append(segment)
    return "\n".join(segments)


def validate_correlation_binding(
    binding: dict[str, Any],
    location: str,
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
) -> None:
    require_fields(binding, ("localField", "targetField", "semanticKey", "evidence"), location, result)
    local_field = non_empty_string(binding.get("localField"), f"{location}.localField", result)
    target_field = non_empty_string(binding.get("targetField"), f"{location}.targetField", result)
    non_empty_string(binding.get("semanticKey"), f"{location}.semanticKey", result)
    validate_evidence(binding.get("evidence"), f"{location}.evidence", result, project_root, source_cache)
    source_text = evidence_source_text(binding.get("evidence"), project_root, source_cache)
    if not source_text or not local_field or not target_field:
        return
    local_leaf = local_field.split(".")[-1]
    target_leaf = target_field.split(".")[-1]
    if not re.search(rf"\b{re.escape(local_leaf)}\b", source_text):
        result.add(f"{location}.localField", f"leaf field {local_leaf!r} is absent from binding evidence")
    if not re.search(rf"\b{re.escape(target_leaf)}\b", source_text):
        result.add(f"{location}.targetField", f"leaf field {target_leaf!r} is absent from binding evidence")
    direct_flow = re.search(
        rf"\b{re.escape(target_leaf)}\b\s*=\s*[\s\S]{{0,160}}?\b{re.escape(local_leaf)}\b",
        source_text,
    )
    if local_leaf != target_leaf and direct_flow is None:
        result.add(location, "binding evidence does not show the declared local-to-target value flow")


PLACEHOLDER_PATTERN = re.compile(r"\{([A-Za-z][A-Za-z0-9_]*)\}")


def normalize_template_text(value: str) -> str:
    """Remove record-specific identifiers before comparing generated prose."""
    normalized = re.sub(r"src/[^\s,;]+#[^\s,;]+", " <evidence> ", value)
    normalized = re.sub(r"`[^`]+`|\"[^\"]+\"|'[^']+'", " <quoted> ", normalized)
    normalized = re.sub(r"\b(?:op|sm|oi|gt)[.-][A-Za-z0-9_.-]+\b", " <id> ", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"\b[A-Za-z_À-ž][\wÀ-ž]*(?:\.[A-Za-z_À-ž][\wÀ-ž]*)+\b", " <symbol> ", normalized)
    normalized = re.sub(r"\b\d+\b", " <number> ", normalized)
    return " ".join(normalized.lower().split())


def report_similar_templates(
    records: list[tuple[str, str]],
    location: str,
    label: str,
    result: ValidationResult,
) -> None:
    if len(records) < 3:
        return
    normalized = [(record_id, normalize_template_text(text)) for record_id, text in records if text.strip()]
    parent = list(range(len(normalized)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            parent[right_root] = left_root

    for left in range(len(normalized)):
        for right in range(left + 1, len(normalized)):
            left_text, right_text = normalized[left][1], normalized[right][1]
            if min(len(left_text), len(right_text)) < 40:
                continue
            ratio = difflib.SequenceMatcher(
                None,
                left_text.split(),
                right_text.split(),
                autojunk=False,
            ).ratio()
            if ratio > NORMALIZED_TEMPLATE_SIMILARITY:
                union(left, right)
    groups: dict[int, list[str]] = defaultdict(list)
    for index, (record_id, _text) in enumerate(normalized):
        groups[find(index)].append(record_id)
    for record_ids in groups.values():
        if len(record_ids) >= 3:
            preview = record_ids[:6]
            suffix = "..." if len(record_ids) > len(preview) else ""
            result.warn(
                location,
                f"{len(record_ids)} {label} records have normalized text similarity above {NORMALIZED_TEMPLATE_SIMILARITY:.2f} "
                f"for {preview}{suffix}; review whether the shared wording reflects a genuinely homogeneous source pattern",
            )


def substitute_template_value(
    value: Any,
    parameters: dict[str, str],
    location: str,
    result: ValidationResult,
) -> Any:
    if isinstance(value, str):
        substituted = value
        for parameter_name, parameter_value in parameters.items():
            substituted = substituted.replace(f"{{{parameter_name}}}", parameter_value)
        unresolved = sorted(set(PLACEHOLDER_PATTERN.findall(substituted)))
        if unresolved:
            result.add(location, f"unresolved Scenario Template placeholders {unresolved}")
        return substituted
    if isinstance(value, list):
        return [substitute_template_value(item, parameters, f"{location}[{index}]", result) for index, item in enumerate(value)]
    if isinstance(value, dict):
        output: dict[Any, Any] = {}
        for key, item in value.items():
            substituted_key = substitute_template_value(key, parameters, f"{location}.<key>", result) if isinstance(key, str) else key
            if substituted_key in output:
                result.add(location, f"Scenario Template expansion creates duplicate key {substituted_key!r}")
            output[substituted_key] = substitute_template_value(item, parameters, f"{location}.{substituted_key}", result)
        return output
    return copy.deepcopy(value)


def expand_scenario_templates(
    value: Any,
    root: str,
    result: ValidationResult,
) -> tuple[list[tuple[dict[str, Any], str, str]], set[str]]:
    if value is None:
        return [], set()
    if not isinstance(value, list):
        result.add(f"{root}.scenarioTemplates", "must be a list")
        return [], set()
    expanded: list[tuple[dict[str, Any], str, str]] = []
    template_ids: set[str] = set()
    for template_index, template in enumerate(value):
        template_location = f"{root}.scenarioTemplates[{template_index}]"
        if not isinstance(template, dict):
            result.add(template_location, "must be a mapping")
            continue
        require_fields(template, ("id", "scenario"), template_location, result)
        template_id = non_empty_string(template.get("id"), f"{template_location}.id", result)
        if template_id is None:
            continue
        if template_id in template_ids:
            result.add(f"{template_location}.id", f"duplicate Scenario Template id {template_id!r}")
        template_ids.add(template_id)
        parameters_value = template.get("parameters")
        cases_value = template.get("cases")
        if (parameters_value is None) == (cases_value is None):
            result.add(template_location, "must contain exactly one of parameters or cases")
            continue
        expansions: list[dict[str, str]] = []
        if parameters_value is not None:
            if not isinstance(parameters_value, dict) or not parameters_value:
                result.add(f"{template_location}.parameters", "must be a non-empty mapping")
                continue
            parameter_names: list[str] = []
            parameter_values: list[list[str]] = []
            for parameter_name, descriptor in parameters_value.items():
                parameter_location = f"{template_location}.parameters.{parameter_name}"
                if not isinstance(parameter_name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", parameter_name):
                    result.add(parameter_location, "parameter name must match [A-Za-z][A-Za-z0-9_]*")
                    continue
                if not isinstance(descriptor, dict):
                    result.add(parameter_location, "must be a mapping containing values")
                    continue
                values = string_list(descriptor.get("values"), f"{parameter_location}.values", result)
                concrete_values: list[str] = []
                for value_index, parameter_value in enumerate(values):
                    concrete = concrete_state(parameter_value, f"{parameter_location}.values[{value_index}]", result)
                    if concrete is not None:
                        concrete_values.append(concrete)
                if len(concrete_values) != len(set(concrete_values)):
                    result.add(f"{parameter_location}.values", "must contain unique values")
                if concrete_values:
                    parameter_names.append(parameter_name)
                    parameter_values.append(concrete_values)
            if parameter_names:
                expansions = [dict(zip(parameter_names, combination, strict=True)) for combination in itertools.product(*parameter_values)]
        else:
            if not isinstance(cases_value, list) or not cases_value:
                result.add(f"{template_location}.cases", "must be a non-empty list")
                continue
            expected_keys: set[str] | None = None
            seen_case_ids: set[str] = set()
            for case_index, case in enumerate(cases_value):
                case_location = f"{template_location}.cases[{case_index}]"
                if not isinstance(case, dict):
                    result.add(case_location, "must be a mapping")
                    continue
                case_id = non_empty_string(case.get("caseId"), f"{case_location}.caseId", result)
                if case_id is not None:
                    if case_id in seen_case_ids:
                        result.add(f"{case_location}.caseId", f"duplicate caseId {case_id!r}")
                    seen_case_ids.add(case_id)
                keys = {str(key) for key in case}
                if expected_keys is None:
                    expected_keys = keys
                elif keys != expected_keys:
                    result.add(case_location, f"case keys {sorted(keys)} do not equal first case keys {sorted(expected_keys)}")
                parsed_case: dict[str, str] = {}
                for key, case_value in case.items():
                    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", key):
                        result.add(f"{case_location}.{key}", "case key must match [A-Za-z][A-Za-z0-9_]*")
                        continue
                    parsed = non_empty_string(case_value, f"{case_location}.{key}", result)
                    if parsed is not None:
                        parsed_case[key] = parsed
                if parsed_case:
                    expansions.append(parsed_case)
        scenario_template = template.get("scenario")
        if not isinstance(scenario_template, dict):
            result.add(f"{template_location}.scenario", "must be a mapping")
            continue
        if not expansions:
            continue
        for expansion_index, bindings in enumerate(expansions):
            expansion_location = f"{template_location}.expanded[{expansion_index}]"
            scenario = substitute_template_value(scenario_template, bindings, expansion_location, result)
            if isinstance(scenario, dict):
                expanded.append((scenario, expansion_location, template_id))
    return expanded, template_ids


def find_project_root(annotation_dir: Path) -> Path | None:
    for candidate in (annotation_dir, *annotation_dir.parents):
        if (candidate / "src").is_dir() and (candidate / "ground-truth").is_dir():
            return candidate
    return None


def validate_evidence(
    value: Any,
    location: str,
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
    *,
    non_empty: bool = True,
) -> None:
    evidence = string_list(value, location, result, non_empty=non_empty)
    for index, item in enumerate(evidence):
        item_location = f"{location}[{index}]"
        normalized = item.replace("\\", "/")
        if any(part.lower() in normalized.lower() for part in FORBIDDEN_EVIDENCE_PARTS):
            result.add(item_location, "references a forbidden evaluation artifact")
        if "#" not in normalized:
            result.add(item_location, "must use src/relative/path#symbol format")
            continue
        source_path, symbol = normalized.split("#", 1)
        if not source_path.startswith("src/"):
            result.add(item_location, "must be rooted below src/")
        if not symbol.strip():
            result.add(item_location, "symbol after # is required")
        if project_root is None or not source_path.startswith("src/"):
            continue
        absolute_source = project_root / source_path
        if not absolute_source.is_file():
            result.add(item_location, f"source file does not exist: {source_path}")
            continue
        try:
            source_text = source_cache.setdefault(absolute_source, absolute_source.read_text(encoding="utf-8"))
        except (OSError, UnicodeError) as exc:
            result.add(item_location, f"cannot read source file: {exc}")
            continue
        leaf_symbol = symbol.strip().split(".")[-1].split("(")[0]
        if leaf_symbol and leaf_symbol not in source_text:
            result.add(item_location, f"symbol {symbol!r} was not found in {source_path}")


def evidence_path_and_symbol(value: str) -> tuple[str, str] | None:
    normalized = value.replace("\\", "/")
    if "#" not in normalized:
        return None
    source_path, symbol = normalized.split("#", 1)
    return source_path, symbol.strip()


def evidence_symbol_segment(value: str, project_root: Path, source_cache: dict[Path, str]) -> str | None:
    parsed = evidence_path_and_symbol(value)
    if parsed is None:
        return None
    source_path, symbol = parsed
    absolute_source = project_root / source_path
    if not absolute_source.is_file():
        return None
    try:
        source_text = source_cache.setdefault(absolute_source, absolute_source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        return None
    leaf_symbol = symbol.split(".")[-1].split("(")[0].strip("` ")
    if not leaf_symbol:
        return None
    declaration = re.search(
        rf"(?m)^\s*(?:(?:public|private|protected|internal|open|final|override|suspend|operator|inline|tailrec)\s+)*"
        rf"(?:fun|class|object|interface)\s+`?{re.escape(leaf_symbol)}`?\b",
        source_text,
    )
    start = declaration.start() if declaration else source_text.find(leaf_symbol)
    if start < 0:
        return None
    next_declaration = re.search(
        r"(?m)^\s*(?:(?:public|private|protected|internal|open|final|override|suspend|operator|inline|tailrec)\s+)*(?:fun|class|object|interface)\s+",
        source_text[start + max(1, len(leaf_symbol)) :],
    )
    end = start + max(1, len(leaf_symbol)) + next_declaration.start() if next_declaration else len(source_text)
    segment = source_text[start:end]
    first_line = next((line for line in segment.splitlines() if line.strip()), "")
    indent = first_line[: len(first_line) - len(first_line.lstrip())]
    if "{" in segment:
        closing = re.search(rf"(?m)^{re.escape(indent)}\}}\s*$", segment[segment.find("{") + 1 :])
        if closing is not None:
            body_offset = segment.find("{") + 1
            segment = segment[: body_offset + closing.end()]
    else:
        next_annotation = re.search(rf"(?m)^{re.escape(indent)}@", segment[len(first_line) :])
        if next_annotation is not None:
            segment = segment[: len(first_line) + next_annotation.start()]
    return segment


@lru_cache(maxsize=8)
def source_declaration_graph(project_root_text: str) -> tuple[tuple[str, str, tuple[str, ...]], ...]:
    """Build a conservative source-level symbol graph for negative reachability proofs.

    The graph intentionally over-approximates overloaded calls.  A negative
    NO_ENTRYPOINT_PATH claim is valid only when no plausible source path exists;
    ambiguity therefore requires review instead of silently accepting the claim.
    """
    project_root = Path(project_root_text)
    records: list[tuple[str, str, tuple[str, ...]]] = []
    kotlin_declaration = re.compile(
        r"(?m)^\s*(?:(?:public|private|protected|internal|open|final|override|suspend|operator|inline|tailrec)\s+)*"
        r"fun\s+(?:<[^>]+>\s*)?(?:[A-Za-z_][\w<>?.]*\.)?`?([A-Za-z_][\w]*)`?\s*\("
    )
    java_declaration = re.compile(
        r"(?m)^\s*(?:(?:public|private|protected|static|final|synchronized|abstract|native|default|strictfp)\s+)*"
        r"(?:<[^>]+>\s*)?[A-Za-z_$][\w.$<>?, \[\]]*\s+([A-Za-z_$][\w$]*)\s*\([^;{}]*\)\s*"
        r"(?:throws\s+[^{}]+)?\{"
    )
    call_pattern = re.compile(r"(?<!\bfun\s)(?:\.|\b)`?([A-Za-z_][\w]*)`?\s*\(")
    for source_path in sorted((project_root / "src").rglob("*")):
        if source_path.suffix not in {".kt", ".java"} or not source_path.is_file():
            continue
        try:
            source_text = source_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        declaration_pattern = kotlin_declaration if source_path.suffix == ".kt" else java_declaration
        declarations = list(declaration_pattern.finditer(source_text))
        relative_path = source_path.relative_to(project_root).as_posix()
        for index, declaration in enumerate(declarations):
            leaf = declaration.group(1)
            end = declarations[index + 1].start() if index + 1 < len(declarations) else len(source_text)
            segment = source_text[declaration.start() : end]
            calls = tuple(sorted({match.group(1) for match in call_pattern.finditer(segment)} - {leaf}))
            records.append((relative_path, leaf, calls))
    return tuple(records)


def transitive_source_path(
    operation_evidence: Any,
    candidate_evidence: str,
    project_root: Path,
    source_cache: dict[Path, str],
) -> list[str] | None:
    """Return a plausible Operation-to-candidate path, including indirect calls."""
    starts = [item for item in operation_evidence if isinstance(item, str)] if isinstance(operation_evidence, list) else []
    path = source_model(str(project_root.resolve())).path(starts, candidate_evidence)
    if path:
        return path
    parsed_candidate = evidence_path_and_symbol(candidate_evidence)
    candidate_leaf = parsed_candidate[1].split(".")[-1].split("(")[0].strip("` ") if parsed_candidate else ""
    model = source_model(str(project_root.resolve()))
    for start in starts:
        segment = "\n".join(declaration.body for declaration in model.declarations_for_evidence(start))
        if segment and candidate_leaf and re.search(rf"\b{re.escape(candidate_leaf)}\s*\(", segment):
            return [start, candidate_evidence]
    return None


def validate_excluded_pre_state_search(
    value: Any,
    location: str,
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
) -> None:
    if not isinstance(value, dict):
        result.add(location, "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE requires a structured preStateSearch")
        return
    fields = (
        "guardEvidence",
        "queryEvidence",
        "constructorEvidence",
        "invariantEvidence",
        "finiteDomainEvidence",
        "callerEvidence",
        "reason",
    )
    require_fields(value, fields, location, result)
    total_evidence = 0
    for field_name in fields[:-1]:
        field_value = value.get(field_name)
        parsed = string_list(field_value, f"{location}.{field_name}", result, non_empty=False)
        total_evidence += len(parsed)
        validate_evidence(
            field_value,
            f"{location}.{field_name}",
            result,
            project_root,
            source_cache,
            non_empty=False,
        )
    if total_evidence == 0:
        result.add(location, "must cite at least one inspected guard, query, constructor, invariant, finite-domain, or caller source")
    if not isinstance(value.get("callerEvidence"), list) or not value.get("callerEvidence"):
        result.add(f"{location}.callerEvidence", "must identify the reachable caller path inspected before excluding the pre-state")
    non_empty_string(value.get("reason"), f"{location}.reason", result)


def validate_exclusion_terminal_continuation(
    exclusion_path: Any,
    location: str,
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
) -> None:
    """Reject an Operation exclusion that stops at a technical guard despite downstream calls."""
    if project_root is None or not isinstance(exclusion_path, dict):
        return
    call_path = exclusion_path.get("callPath")
    if not isinstance(call_path, list) or len(call_path) < 2:
        return
    parsed_terminal = evidence_path_and_symbol(call_path[-1]) if isinstance(call_path[-1], str) else None
    terminal_leaf = parsed_terminal[1].split(".")[-1].split("(")[0].strip("` ") if parsed_terminal else ""
    if not re.match(
        r"^(?:verify|validateAccess|verifiser|validerTilgang|validerHarTilgang|sjekkTilgang|erLeder|isLeader)",
        terminal_leaf,
        re.IGNORECASE,
    ):
        return
    source_condition = exclusion_path.get("sourceCondition")
    if not isinstance(source_condition, dict) or source_condition.get("kind") != "UNCONDITIONAL":
        return
    caller = call_path[-2]
    caller_segment = evidence_symbol_segment(caller, project_root, source_cache) if isinstance(caller, str) else None
    if not caller_segment:
        return
    terminal_call = re.search(rf"\b{re.escape(terminal_leaf)}\s*\(", caller_segment)
    if terminal_call is None:
        return
    downstream_calls = {
        called
        for called in re.findall(r"(?:\.|\b)`?([A-Za-z_]\w*)`?\s*\(", caller_segment[terminal_call.end() :])
        if called not in {"if", "for", "when", "while", "catch", "return", "throw"}
    }
    if downstream_calls:
        result.add(
            f"{location}.terminalEffect",
            f"technical guard {terminal_leaf!r} is not the Operation terminal; the caller contains downstream calls {sorted(downstream_calls)[:8]}",
        )


def has_active_query_prestate(
    source_evidence: Any,
    project_root: Path | None,
    source_cache: dict[Path, str],
) -> bool:
    """Detect the narrow, source-proven ACTIVE -> INACTIVE pattern missed by v5."""
    if project_root is None or not isinstance(source_evidence, list):
        return False
    for evidence in source_evidence:
        if not isinstance(evidence, str):
            continue
        segment = evidence_symbol_segment(evidence, project_root, source_cache)
        if not segment:
            continue
        for variable, _field in re.findall(r"\b([A-Za-z_]\w*)\.(aktiv|active)\s*=\s*false\b", segment, re.IGNORECASE):
            query_assignment = re.compile(
                rf"(?:\b(?:val|var)\s+{re.escape(variable)}(?:\s*:[^=\n]+)?|"
                rf"\b[\w<>?,.]+\s+{re.escape(variable)})\s*=\s*[\s\S]{{0,400}}?"
                rf"(?:aktiv|active)\w*\s*\(",
                re.IGNORECASE,
            )
            if query_assignment.search(segment):
                return True
    return False


def validate_source_condition(
    value: Any,
    location: str,
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
    branch_evidence: Any,
) -> None:
    if not isinstance(value, dict):
        result.add(location, "must be a mapping with kind, expression, and sourceLocation; scenario labels are not source predicates")
        return
    require_fields(value, ("kind", "expression", "sourceLocation"), location, result)
    kind = value.get("kind")
    if kind not in SOURCE_CONDITION_KINDS:
        result.add(f"{location}.kind", f"must be one of {sorted(SOURCE_CONDITION_KINDS)}")
    expression = non_empty_string(value.get("expression"), f"{location}.expression", result)
    if expression:
        if PLACEHOLDER_SOURCE_CONDITION.search(expression):
            result.add(f"{location}.expression", "generated scenario/guard/branch arm labels are forbidden; copy the actual source predicate")
        if GENERATED_MARKER_PATTERN.search(expression):
            result.add(f"{location}.expression", "generated source-fact/vocabulary markers are forbidden")
    source_location = non_empty_string(value.get("sourceLocation"), f"{location}.sourceLocation", result)
    if source_location is None:
        return
    match = SOURCE_LOCATION_PATTERN.fullmatch(source_location)
    if match is None:
        result.add(f"{location}.sourceLocation", "must use src/relative/path.ext:startLine-endLine format")
        return
    source_path, start_text, end_text = match.groups()
    start_line = int(start_text)
    end_line = int(end_text or start_text)
    if end_line < start_line or end_line - start_line > 20:
        result.add(f"{location}.sourceLocation", "must identify a forward source range of at most 21 lines")
        return
    evidence_paths = {
        parsed[0]
        for item in branch_evidence if isinstance(item, str)
        for parsed in [evidence_path_and_symbol(item)]
        if parsed is not None
    } if isinstance(branch_evidence, list) else set()
    if evidence_paths and source_path not in evidence_paths:
        result.add(f"{location}.sourceLocation", "path must overlap the branch evidence path")
    if project_root is None:
        return
    absolute_source = project_root / source_path
    if not absolute_source.is_file():
        result.add(f"{location}.sourceLocation", f"source file does not exist: {source_path}")
        return
    try:
        source_text = source_cache.setdefault(absolute_source, absolute_source.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        result.add(f"{location}.sourceLocation", f"cannot read source file: {exc}")
        return
    lines = source_text.splitlines()
    if start_line < 1 or end_line > len(lines):
        result.add(f"{location}.sourceLocation", f"line range is outside source file with {len(lines)} lines")
        return
    if expression:
        excerpt = "\n".join(lines[start_line - 1 : end_line])
        normalize = lambda text: re.sub(r"\s+", "", text).strip(";{}")
        normalized_expression = normalize(expression)
        normalized_excerpt = normalize(excerpt)
        if normalized_expression and normalized_expression not in normalized_excerpt:
            result.add(
                f"{location}.expression",
                f"is not present at {source_location!r} after whitespace normalization",
            )


def validate_pre_state_proof(
    value: Any,
    state_before: Any,
    location: str,
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        result.add(location, "must be a structured source proof, not free-form prose")
        return None
    require_fields(value, ("kind", "expression", "sourceLocation", "evidence", "coveredStates"), location, result)
    proof_kind = value.get("kind")
    if proof_kind not in PRE_STATE_PROOF_KINDS:
        result.add(f"{location}.kind", f"must be one of {sorted(PRE_STATE_PROOF_KINDS)}")
    proof_evidence = value.get("evidence")
    validate_evidence(proof_evidence, f"{location}.evidence", result, project_root, source_cache)
    validate_source_condition(
        {
            "kind": "UNCONDITIONAL",
            "expression": value.get("expression"),
            "sourceLocation": value.get("sourceLocation"),
        },
        f"{location}.sourceAnchor",
        result,
        project_root,
        source_cache,
        proof_evidence,
    )
    covered_states_raw = string_list(value.get("coveredStates"), f"{location}.coveredStates", result)
    covered_states = [
        state for index, raw in enumerate(covered_states_raw)
        if (state := concrete_state(raw, f"{location}.coveredStates[{index}]", result)) is not None
    ]
    if len(covered_states) != len(set(covered_states)):
        result.add(f"{location}.coveredStates", "must contain unique states")
    if isinstance(state_before, str) and state_before not in covered_states:
        result.add(f"{location}.coveredStates", f"must contain stateBefore {state_before!r}")
    if proof_kind != "UNGUARDED_FINITE_DOMAIN":
        if isinstance(state_before, str) and set(covered_states) != {state_before}:
            result.add(f"{location}.coveredStates", "a guarded/default/invariant proof must cover exactly the declared stateBefore")
        return None

    require_fields(value, ("domainId", "domainValues", "domainEvidence", "excludedDomainValues"), location, result)
    domain_id = non_empty_string(value.get("domainId"), f"{location}.domainId", result)
    domain_values_raw = string_list(value.get("domainValues"), f"{location}.domainValues", result)
    domain_values = [
        state for index, raw in enumerate(domain_values_raw)
        if (state := concrete_state(raw, f"{location}.domainValues[{index}]", result)) is not None
    ]
    if len(domain_values) != len(set(domain_values)):
        result.add(f"{location}.domainValues", "must contain unique concrete states")
    if isinstance(state_before, str) and set(covered_states) != {state_before}:
        result.add(
            f"{location}.coveredStates",
            "each UNGUARDED_FINITE_DOMAIN record must cover exactly its declared stateBefore; "
            "the validator closes the complete domain across sibling Mutation records and explicit exclusions",
        )
    validate_evidence(value.get("domainEvidence"), f"{location}.domainEvidence", result, project_root, source_cache)
    excluded_value = value.get("excludedDomainValues")
    excluded_states: set[str] = set()
    if not isinstance(excluded_value, list):
        result.add(f"{location}.excludedDomainValues", "must be a list")
        excluded_value = []
    for index, excluded in enumerate(excluded_value):
        excluded_location = f"{location}.excludedDomainValues[{index}]"
        if not isinstance(excluded, dict):
            result.add(excluded_location, "must be a mapping")
            continue
        require_fields(excluded, ("state", "reason", "evidence"), excluded_location, result)
        state = concrete_state(excluded.get("state"), f"{excluded_location}.state", result)
        if state:
            if state in excluded_states:
                result.add(f"{excluded_location}.state", f"duplicate excluded domain state {state!r}")
            excluded_states.add(state)
            if state not in domain_values:
                result.add(f"{excluded_location}.state", "must be present in domainValues")
        non_empty_string(excluded.get("reason"), f"{excluded_location}.reason", result)
        validate_evidence(excluded.get("evidence"), f"{excluded_location}.evidence", result, project_root, source_cache)
    return {
        "domainId": domain_id,
        "domainValues": set(domain_values),
        "excludedStates": excluded_states,
    }


def validate_no_entrypoint_proof(
    value: Any,
    location: str,
    result: ValidationResult,
    operations: dict[str, dict[str, Any]],
    terminal_evidence: Any,
    project_root: Path | None,
    source_cache: dict[Path, str],
) -> None:
    if not isinstance(value, dict):
        result.add(location, "NO_ENTRYPOINT_PATH requires a structured noEntrypointProof")
        return
    require_fields(value, ("candidateEvidence", "searchedOperationKinds", "reason"), location, result)
    candidate_evidence = string_list(value.get("candidateEvidence"), f"{location}.candidateEvidence", result)
    validate_evidence(candidate_evidence, f"{location}.candidateEvidence", result, project_root, source_cache)
    terminal_set = {str(item) for item in terminal_evidence if isinstance(item, str)} if isinstance(terminal_evidence, list) else set()
    if terminal_set and not terminal_set.intersection(candidate_evidence):
        result.add(f"{location}.candidateEvidence", "must overlap the claimed Mutation or Interaction sourceEvidence")
    searched_kinds = string_list(value.get("searchedOperationKinds"), f"{location}.searchedOperationKinds", result)
    operation_kinds = {str(item.get("kind")) for item in operations.values() if isinstance(item.get("kind"), str)}
    if set(searched_kinds) != operation_kinds:
        missing_kinds = sorted(operation_kinds - set(searched_kinds))
        extra_kinds = sorted(set(searched_kinds) - operation_kinds)
        result.add(
            f"{location}.searchedOperationKinds",
            f"must exactly cover all Operation kinds in the census; missing={missing_kinds}, extra={extra_kinds}",
        )
    non_empty_string(value.get("reason"), f"{location}.reason", result)
    if project_root is None:
        return
    searched_entry_evidence: list[str] = []
    evidence_owner: dict[str, str] = {}
    for operation_id, operation in operations.items():
        if operation.get("kind") not in searched_kinds:
            continue
        for operation_evidence in operation.get("sourceEvidence", []):
            if isinstance(operation_evidence, str):
                searched_entry_evidence.append(operation_evidence)
                evidence_owner.setdefault(operation_evidence, operation_id)
    for candidate in candidate_evidence:
        path = transitive_source_path(searched_entry_evidence, candidate, project_root, source_cache)
        if path:
            operation_id = evidence_owner.get(path[0], "searched Operation")
            path_kind = "direct reference" if len(path) <= 2 else "transitive source path"
            result.add(
                location,
                f"NO_ENTRYPOINT_PATH is contradicted by {path_kind} from Operation {operation_id!r}: {' -> '.join(path)}",
            )
            break


def validate_behavior_omissions(
    value: Any,
    effect_operation_refs: list[str],
    location: str,
    result: ValidationResult,
    operations: dict[str, dict[str, Any]],
    project_root: Path | None,
    source_cache: dict[Path, str],
) -> None:
    if not isinstance(value, list):
        result.add(location, "must be a list")
        return
    seen_behaviors: set[str] = set()
    for index, omission in enumerate(value):
        omission_location = f"{location}[{index}]"
        if not isinstance(omission, dict):
            result.add(omission_location, "must be a mapping")
            continue
        require_fields(
            omission,
            ("behaviorRef", "operationRefs", "reasonCode", "sourceFacts", "reason", "evidence"),
            omission_location,
            result,
        )
        behavior_ref = non_empty_string(omission.get("behaviorRef"), f"{omission_location}.behaviorRef", result)
        if behavior_ref:
            if behavior_ref in seen_behaviors:
                result.add(f"{omission_location}.behaviorRef", f"duplicate omission for Behavior {behavior_ref!r}")
            seen_behaviors.add(behavior_ref)
        operation_refs = string_list(omission.get("operationRefs"), f"{omission_location}.operationRefs", result)
        unknown_effect_refs = sorted(set(operation_refs) - set(effect_operation_refs))
        if unknown_effect_refs:
            result.add(f"{omission_location}.operationRefs", f"references Operations not proven reachable for this effect: {unknown_effect_refs}")
        for operation_ref in operation_refs:
            if operation_ref not in operations:
                result.add(f"{omission_location}.operationRefs", f"unknown Operation reference {operation_ref!r}")
        reason_code = non_empty_string(omission.get("reasonCode"), f"{omission_location}.reasonCode", result)
        if reason_code and reason_code not in BEHAVIOR_OMISSION_REASON_CODES:
            result.add(f"{omission_location}.reasonCode", f"must be one of {sorted(BEHAVIOR_OMISSION_REASON_CODES)}")
        source_fact_list(omission.get("sourceFacts"), f"{omission_location}.sourceFacts", result)
        non_empty_string(omission.get("reason"), f"{omission_location}.reason", result)
        validate_evidence(omission.get("evidence"), f"{omission_location}.evidence", result, project_root, source_cache)


def validate_reachability_records(
    records: Any,
    declared_operation_refs: list[str],
    disposition: Any,
    location: str,
    result: ValidationResult,
    operations: dict[str, dict[str, Any]],
    terminal_evidence: Any,
    project_root: Path | None,
    source_cache: dict[Path, str],
    allow_unresolved: bool,
) -> None:
    parent_location = location.rsplit(".", 1)[0] if "." in location else location
    if location.endswith(".operationReachability"):
        disposition_location = f"{parent_location}.reachabilityDisposition"
    elif location.endswith(".callerReachability"):
        disposition_location = f"{parent_location}.callerReachabilityDisposition"
    else:
        disposition_location = f"{location}.disposition"
    if disposition not in REACHABILITY_DISPOSITIONS:
        result.add(disposition_location, f"must be one of {sorted(REACHABILITY_DISPOSITIONS)}")
    if not isinstance(records, list):
        result.add(location, "must be a list")
        records = []
    if disposition == "UNRESOLVED" and not allow_unresolved:
        result.add(disposition_location, "UNRESOLVED reachability is forbidden in a verified annotation batch")
    if disposition == "NO_ENTRYPOINT_PATH":
        if declared_operation_refs:
            result.add(location, "NO_ENTRYPOINT_PATH requires an empty Operation reference list")
        if records:
            result.add(location, "NO_ENTRYPOINT_PATH requires an empty reachability list")
        return
    if disposition != "PROVEN":
        return
    if not declared_operation_refs:
        result.add(location, "PROVEN reachability requires at least one Operation reference")
    terminal_set = {str(item) for item in terminal_evidence if isinstance(item, str)} if isinstance(terminal_evidence, list) else set()
    seen_refs: list[str] = []
    for index, record in enumerate(records):
        record_location = f"{location}[{index}]"
        if not isinstance(record, dict):
            result.add(record_location, "must be a mapping")
            continue
        require_fields(record, ("operationRef", "callPath"), record_location, result)
        operation_ref = non_empty_string(record.get("operationRef"), f"{record_location}.operationRef", result)
        if operation_ref:
            seen_refs.append(operation_ref)
            if operation_ref not in declared_operation_refs:
                result.add(f"{record_location}.operationRef", "is not present in the declared Operation reference list")
        call_path = string_list(record.get("callPath"), f"{record_location}.callPath", result)
        validate_evidence(call_path, f"{record_location}.callPath", result, project_root, source_cache)
        operation = operations.get(operation_ref) if operation_ref else None
        operation_evidence = {
            str(item) for item in operation.get("sourceEvidence", []) if isinstance(item, str)
        } if isinstance(operation, dict) and isinstance(operation.get("sourceEvidence"), list) else set()
        if call_path and operation_evidence and call_path[0] not in operation_evidence:
            result.add(f"{record_location}.callPath", "first item must overlap sourceEvidence of the referenced Operation")
        if call_path and terminal_set and call_path[-1] not in terminal_set:
            result.add(f"{record_location}.callPath", "last item must overlap sourceEvidence of the claimed Mutation or Interaction")
        if project_root is not None:
            model = source_model(str(project_root.resolve()))
            for edge_index, (caller, callee) in enumerate(zip(call_path, call_path[1:])):
                parsed_callee = evidence_path_and_symbol(callee)
                callee_leaf = parsed_callee[1].split(".")[-1].split("(")[0].strip("` ") if parsed_callee else ""
                caller_segment = evidence_symbol_segment(caller, project_root, source_cache)
                syntactic_call = bool(
                    caller_segment
                    and callee_leaf
                    and re.search(rf"\b{re.escape(callee_leaf)}\s*\(", caller_segment)
                )
                if callee_leaf and not model.edge_exists(caller, callee) and not syntactic_call:
                    result.add(
                        f"{record_location}.callPath[{edge_index + 1}]",
                        f"callee symbol {callee_leaf!r} is not type/signature-resolved from preceding caller symbol",
                    )
    if Counter(seen_refs) != Counter(declared_operation_refs):
        result.add(location, "must contain exactly one reachability record for every declared Operation reference")


def require_schema(document: Any, source_name: str, root_field: str, result: ValidationResult) -> list[dict[str, Any]]:
    if not isinstance(document, dict):
        result.add(source_name, "document must be a mapping")
        return []
    if str(document.get("schemaVersion")) != SCHEMA_VERSION:
        result.add(f"{source_name}.schemaVersion", f"must equal {SCHEMA_VERSION!r}")
    non_empty_string(document.get("projectRef"), f"{source_name}.projectRef", result)
    annotation_status = non_empty_string(document.get("annotationStatus"), f"{source_name}.annotationStatus", result)
    if annotation_status and not ANNOTATION_STATUS_PATTERN.fullmatch(annotation_status):
        result.add(f"{source_name}.annotationStatus", "must be IN_PROGRESS, UNREVIEWED_COMPLETE, VERIFIED, GOLD, or ANNOTATOR_<ID>_UNREVIEWED_COMPLETE")
    items = document.get(root_field)
    if not isinstance(items, list):
        result.add(f"{source_name}.{root_field}", "must be a list")
        return []
    parsed: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            result.add(f"{source_name}.{root_field}[{index}]", "must be a mapping")
        else:
            parsed.append(item)
    return parsed


def unique_index(items: list[dict[str, Any]], source_name: str, result: ValidationResult) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(items):
        location = f"{source_name}[{index}]"
        item_id = non_empty_string(item.get("id"), f"{location}.id", result)
        if item_id is None:
            continue
        if item_id in indexed:
            result.add(f"{location}.id", f"duplicate id {item_id!r}")
        else:
            indexed[item_id] = item
    return indexed


def require_fields(item: dict[str, Any], fields: tuple[str, ...], location: str, result: ValidationResult) -> None:
    for field_name in fields:
        if field_name not in item:
            result.add(f"{location}.{field_name}", "required field is missing")


def validate_item_review(item: dict[str, Any], location: str, result: ValidationResult) -> None:
    review_status = non_empty_string(item.get("reviewStatus"), f"{location}.reviewStatus", result)
    if review_status is not None and review_status not in REVIEW_STATUSES:
        result.add(f"{location}.reviewStatus", f"must be one of {sorted(REVIEW_STATUSES)}")
        return
    if review_status in {"VERIFIED", "GOLD"}:
        reviewed_by = string_list(item.get("reviewedBy"), f"{location}.reviewedBy", result)
        string_list(item.get("reviewEvidence"), f"{location}.reviewEvidence", result)
        if review_status == "GOLD" and len(set(reviewed_by)) < 2:
            result.add(f"{location}.reviewedBy", "GOLD requires at least two distinct independent reviewers")


def validate_operations(
    document: Any,
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
    allow_unresolved: bool,
) -> dict[str, dict[str, Any]]:
    source_name = "operations.yaml.operations"
    items = require_schema(document, "operations.yaml", "operations", result)
    operations = unique_index(items, source_name, result)
    required = (
        "id",
        "kind",
        "classification",
        "classificationReason",
        "businessStateChange",
        "behaviorDisposition",
        "sourceEvidence",
        "reviewStatus",
    )
    adjudication_reasons: dict[str, list[str]] = defaultdict(list)
    adjudication_texts: list[tuple[str, str]] = []
    excluded_reason_codes: Counter[str] = Counter()
    for index, item in enumerate(items):
        location = f"{source_name}[{index}]"
        require_fields(item, required, location, result)
        non_empty_string(item.get("kind"), f"{location}.kind", result)
        classification = item.get("classification")
        if classification not in OPERATION_CLASSIFICATIONS:
            result.add(f"{location}.classification", f"must be one of {sorted(OPERATION_CLASSIFICATIONS)}")
        classification_reason = non_empty_string(item.get("classificationReason"), f"{location}.classificationReason", result)
        if classification_reason and any(fragment in classification_reason.lower() for fragment in GENERIC_OPERATION_REASON_FRAGMENTS):
            result.add(f"{location}.classificationReason", "generic multi-purpose classification template is forbidden")
        if classification_reason and GENERATED_MARKER_PATTERN.search(classification_reason):
            result.add(f"{location}.classificationReason", "generated source-fact/vocabulary markers are forbidden")
        if not isinstance(item.get("businessStateChange"), bool):
            result.add(f"{location}.businessStateChange", "must be a boolean")
        business_state_change = item.get("businessStateChange")
        disposition = item.get("behaviorDisposition")
        if not isinstance(disposition, dict):
            result.add(f"{location}.behaviorDisposition", "must be a mapping")
        else:
            kind = disposition.get("kind")
            if "callChainEvidence" in disposition:
                result.add(
                    f"{location}.behaviorDisposition.callChainEvidence",
                    "legacy parallel call-chain field is forbidden; use exclusionPaths.callPath as the single authority",
                )
            if kind not in OPERATION_DISPOSITIONS:
                result.add(f"{location}.behaviorDisposition.kind", f"must be one of {sorted(OPERATION_DISPOSITIONS)}")
            refs = string_list(disposition.get("behaviorRefs"), f"{location}.behaviorDisposition.behaviorRefs", result, non_empty=False)
            reason = non_empty_string(disposition.get("reason"), f"{location}.behaviorDisposition.reason", result)
            if kind in {"DIRECT_BEHAVIOR", "MERGED_INTO"} and not refs:
                result.add(f"{location}.behaviorDisposition.behaviorRefs", f"{kind} requires at least one Behavior reference")
            if kind in {"EXCLUDED", "NOT_APPLICABLE"} and refs:
                result.add(f"{location}.behaviorDisposition.behaviorRefs", f"{kind} must not reference a Behavior")
            if kind in {"EXCLUDED", "NOT_APPLICABLE"}:
                reason_code = validate_reason_code(
                    disposition.get("reasonCode"),
                    OPERATION_REASON_CODES,
                    f"{location}.behaviorDisposition.reasonCode",
                    result,
                )
                source_facts = source_fact_list(disposition.get("sourceFacts"), f"{location}.behaviorDisposition.sourceFacts", result)
                validate_non_circular_exclusion_text(classification_reason, f"{location}.classificationReason", result)
                validate_non_circular_exclusion_text(reason, f"{location}.behaviorDisposition.reason", result)
                validate_non_circular_exclusion_text(source_facts, f"{location}.behaviorDisposition.sourceFacts", result)
                combined_adjudication = " ".join([classification_reason or "", reason or "", *source_facts])
                if GENERATED_MARKER_PATTERN.search(combined_adjudication):
                    result.add(f"{location}.behaviorDisposition", "generated source-fact/vocabulary markers are forbidden")
                if reason:
                    adjudication_reasons[reason.strip().lower()].append(str(item.get("id", location)))
                    adjudication_texts.append(
                        (
                            str(item.get("id", location)),
                            combined_adjudication,
                        )
                    )
                    if any(fragment in reason.lower() for fragment in GENERIC_OPERATION_REASON_FRAGMENTS):
                        result.add(f"{location}.behaviorDisposition.reason", "generic multi-purpose exclusion template is forbidden")
                if kind == "EXCLUDED" and reason_code not in {"PURE_READ", "TECHNICAL_ONLY"}:
                    if reason_code:
                        excluded_reason_codes[reason_code] += 1
                    non_empty_string(disposition.get("preStateAnalysis"), f"{location}.behaviorDisposition.preStateAnalysis", result)
                    non_empty_string(disposition.get("postStateAnalysis"), f"{location}.behaviorDisposition.postStateAnalysis", result)
                    exclusion_paths = disposition.get("exclusionPaths")
                    if not isinstance(exclusion_paths, list) or not exclusion_paths:
                        result.add(f"{location}.behaviorDisposition.exclusionPaths", "must be a non-empty list for a non-read EXCLUDED Operation")
                    else:
                        seen_exclusion_path_ids: set[str] = set()
                        for path_index, exclusion_path in enumerate(exclusion_paths):
                            path_location = f"{location}.behaviorDisposition.exclusionPaths[{path_index}]"
                            if not isinstance(exclusion_path, dict):
                                result.add(path_location, "must be a mapping")
                                continue
                            require_fields(exclusion_path, ("id", "sourceCondition", "callPath", "terminalEffect"), path_location, result)
                            path_id = non_empty_string(exclusion_path.get("id"), f"{path_location}.id", result)
                            if path_id:
                                if path_id in seen_exclusion_path_ids:
                                    result.add(f"{path_location}.id", f"duplicate exclusion path id {path_id!r}")
                                seen_exclusion_path_ids.add(path_id)
                            validate_source_condition(
                                exclusion_path.get("sourceCondition"),
                                f"{path_location}.sourceCondition",
                                result,
                                project_root,
                                source_cache,
                                exclusion_path.get("callPath"),
                            )
                            terminal_effect = exclusion_path.get("terminalEffect")
                            terminal_evidence: Any = []
                            terminal_kind = None
                            if not isinstance(terminal_effect, dict):
                                result.add(f"{path_location}.terminalEffect", "must be a mapping")
                            else:
                                require_fields(terminal_effect, ("kind", "evidence", "description"), f"{path_location}.terminalEffect", result)
                                terminal_kind = terminal_effect.get("kind")
                                if terminal_kind not in TERMINAL_EFFECT_KINDS:
                                    result.add(f"{path_location}.terminalEffect.kind", f"must be one of {sorted(TERMINAL_EFFECT_KINDS)}")
                                terminal_evidence = terminal_effect.get("evidence")
                                validate_evidence(terminal_evidence, f"{path_location}.terminalEffect.evidence", result, project_root, source_cache)
                                terminal_description = non_empty_string(terminal_effect.get("description"), f"{path_location}.terminalEffect.description", result)
                                if terminal_description and GENERATED_MARKER_PATTERN.search(terminal_description):
                                    result.add(f"{path_location}.terminalEffect.description", "generated source-fact/vocabulary markers are forbidden")
                            validate_reachability_records(
                                [{"operationRef": str(item.get("id", "")), "callPath": exclusion_path.get("callPath")}],
                                [str(item.get("id", ""))],
                                "PROVEN",
                                f"{path_location}.reachability",
                                result,
                                operations,
                                terminal_evidence,
                                project_root,
                                source_cache,
                                allow_unresolved,
                            )
                            validate_exclusion_terminal_continuation(
                                exclusion_path,
                                path_location,
                                result,
                                project_root,
                                source_cache,
                            )
                            if reason_code == "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE" and terminal_kind != "REQUEST_DERIVED_WRITE":
                                result.add(
                                    f"{path_location}.terminalEffect.kind",
                                    "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE requires a concrete REQUEST_DERIVED_WRITE terminal effect",
                                )
            if kind == "UNRESOLVED":
                validate_reason_code(
                    disposition.get("reasonCode"),
                    OPERATION_REASON_CODES,
                    f"{location}.behaviorDisposition.reasonCode",
                    result,
                    unresolved=True,
                )
            if kind == "UNRESOLVED" and not allow_unresolved:
                result.add(f"{location}.behaviorDisposition.kind", "UNRESOLVED is forbidden in a verified annotation batch")
            if classification == "BEHAVIOR_TRIGGER" and kind == "NOT_APPLICABLE":
                result.add(f"{location}.behaviorDisposition.kind", "a BEHAVIOR_TRIGGER cannot be NOT_APPLICABLE")
            if classification == "PURE_READ":
                if business_state_change is not False or kind != "NOT_APPLICABLE" or disposition.get("reasonCode") != "PURE_READ":
                    result.add(location, "PURE_READ requires businessStateChange=false, NOT_APPLICABLE, and reasonCode PURE_READ")
            if classification == "TECHNICAL_ONLY":
                if business_state_change is not False or kind != "NOT_APPLICABLE" or disposition.get("reasonCode") != "TECHNICAL_ONLY":
                    result.add(location, "TECHNICAL_ONLY requires businessStateChange=false, NOT_APPLICABLE, and reasonCode TECHNICAL_ONLY")
            if kind in {"DIRECT_BEHAVIOR", "MERGED_INTO"}:
                effect_scope = item.get("effectScope", "LOCAL_STATE")
                if effect_scope not in EFFECT_SCOPES:
                    result.add(f"{location}.effectScope", f"must be one of {sorted(EFFECT_SCOPES)}")
                if classification != "BEHAVIOR_TRIGGER":
                    result.add(location, f"{kind} requires classification BEHAVIOR_TRIGGER")
                if business_state_change is not True and effect_scope != "CROSS_SERVICE":
                    result.add(location, f"{kind} with no local business state change requires effectScope CROSS_SERVICE")
            if classification == "BEHAVIOR_TRIGGER" and business_state_change is not True and item.get("effectScope") != "CROSS_SERVICE":
                result.add(f"{location}.businessStateChange", "BEHAVIOR_TRIGGER without local state requires effectScope CROSS_SERVICE")
            if kind == "NOT_APPLICABLE" and disposition.get("reasonCode") not in {"PURE_READ", "TECHNICAL_ONLY"}:
                result.add(f"{location}.behaviorDisposition.reasonCode", "NOT_APPLICABLE is reserved for PURE_READ or TECHNICAL_ONLY")
            if disposition.get("reasonCode") == "PURE_READ" and (classification != "PURE_READ" or kind != "NOT_APPLICABLE"):
                result.add(location, "reasonCode PURE_READ requires classification PURE_READ and disposition NOT_APPLICABLE")
            if disposition.get("reasonCode") == "TECHNICAL_ONLY" and (classification != "TECHNICAL_ONLY" or kind != "NOT_APPLICABLE"):
                result.add(location, "reasonCode TECHNICAL_ONLY requires classification TECHNICAL_ONLY and disposition NOT_APPLICABLE")
        validate_evidence(item.get("sourceEvidence"), f"{location}.sourceEvidence", result, project_root, source_cache)
        validate_item_review(item, location, result)
    for normalized_reason, operation_ids in adjudication_reasons.items():
        if len(operation_ids) >= 3:
            preview = operation_ids[:5]
            suffix = "..." if len(operation_ids) > len(preview) else ""
            result.warn(
                "operations.yaml.operations",
                f"{len(operation_ids)} adjudications reuse the same reason for {preview}{suffix}; confirm this is a genuinely homogeneous source pattern: {normalized_reason!r}",
            )
    report_similar_templates(adjudication_texts, source_name, "Operation adjudication", result)
    total_excluded = sum(excluded_reason_codes.values())
    if total_excluded >= 10:
        reason_code, count = excluded_reason_codes.most_common(1)[0]
        share = count / total_excluded
        if share > MAX_DOMINANT_EXCLUSION_REASON_SHARE:
            result.warn(
                source_name,
                f"reasonCode {reason_code!r} dominates {count}/{total_excluded} non-read exclusions ({share:.1%}); review the concentration, but do not reject a genuinely homogeneous service solely by ratio",
            )
    return operations


def validate_mutations(
    document: Any,
    operations: dict[str, dict[str, Any]],
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
    allow_unresolved: bool,
    census_ids: set[str] | None,
) -> dict[str, dict[str, Any]]:
    source_name = "state-mutations.yaml.stateMutations"
    items = require_schema(document, "state-mutations.yaml", "stateMutations", result)
    mutations = unique_index(items, source_name, result)
    required = (
        "id",
        "aggregateRef",
        "instanceRef",
        "stateDimension",
        "stateBefore",
        "stateAfter",
        "triggeringOperationRefs",
        "reachabilityDisposition",
        "operationReachability",
        "censusRefs",
        "sourceEvidence",
        "groundTruthDisposition",
        "behaviorOmissions",
        "reviewStatus",
    )
    finite_domains: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, item in enumerate(items):
        location = f"{source_name}[{index}]"
        require_fields(item, required, location, result)
        for field_name in ("aggregateRef", "instanceRef", "stateDimension"):
            non_empty_string(item.get(field_name), f"{location}.{field_name}", result)
        operation_refs = string_list(item.get("triggeringOperationRefs"), f"{location}.triggeringOperationRefs", result, non_empty=False)
        for operation_ref in operation_refs:
            if operation_ref not in operations:
                result.add(f"{location}.triggeringOperationRefs", f"unknown Operation reference {operation_ref!r}")
        census_refs = string_list(item.get("censusRefs"), f"{location}.censusRefs", result)
        if len(census_refs) != len(set(census_refs)):
            result.add(f"{location}.censusRefs", "must contain unique State Mutation census references")
        if census_ids is not None:
            for census_ref in census_refs:
                if census_ref not in census_ids:
                    result.add(f"{location}.censusRefs", f"unknown State Mutation census reference {census_ref!r}")
        disposition = item.get("groundTruthDisposition")
        disposition_kind = None
        if not isinstance(disposition, dict):
            result.add(f"{location}.groundTruthDisposition", "must be a mapping")
        else:
            disposition_kind = disposition.get("kind")
            if disposition_kind not in MUTATION_DISPOSITIONS:
                result.add(f"{location}.groundTruthDisposition.kind", f"must be one of {sorted(MUTATION_DISPOSITIONS)}")
            non_empty_string(disposition.get("reason"), f"{location}.groundTruthDisposition.reason", result)
            if disposition_kind == "EXCLUDED":
                reason_code = validate_reason_code(
                    disposition.get("reasonCode"),
                    MUTATION_REASON_CODES,
                    f"{location}.groundTruthDisposition.reasonCode",
                    result,
                )
                source_facts = source_fact_list(disposition.get("sourceFacts"), f"{location}.groundTruthDisposition.sourceFacts", result)
                validate_non_circular_exclusion_text(disposition.get("reason"), f"{location}.groundTruthDisposition.reason", result)
                validate_non_circular_exclusion_text(source_facts, f"{location}.groundTruthDisposition.sourceFacts", result)
                if reason_code == "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE":
                    validate_excluded_pre_state_search(
                        item.get("preStateSearch"),
                        f"{location}.preStateSearch",
                        result,
                        project_root,
                        source_cache,
                    )
                    if has_active_query_prestate(item.get("sourceEvidence"), project_root, source_cache):
                        result.add(
                            f"{location}.groundTruthDisposition.reasonCode",
                            "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE is contradicted by a source query selecting the active instance before deactivation; model QUERY_RESULT preStateProof",
                        )
            if disposition_kind == "UNRESOLVED":
                validate_reason_code(
                    disposition.get("reasonCode"),
                    MUTATION_REASON_CODES,
                    f"{location}.groundTruthDisposition.reasonCode",
                    result,
                    unresolved=True,
                )
            if disposition_kind == "UNRESOLVED" and not allow_unresolved:
                result.add(f"{location}.groundTruthDisposition.kind", "UNRESOLVED is forbidden in a verified annotation batch")
        if disposition_kind == "INCLUDED":
            before = concrete_state(item.get("stateBefore"), f"{location}.stateBefore", result)
            after = concrete_state(item.get("stateAfter"), f"{location}.stateAfter", result)
            if before is not None and after is not None and before == after:
                result.add(location, "INCLUDED mutation must change state")
            domain_proof = validate_pre_state_proof(
                item.get("preStateProof"),
                item.get("stateBefore"),
                f"{location}.preStateProof",
                result,
                project_root,
                source_cache,
            )
            pre_state_proof = item.get("preStateProof")
            if isinstance(pre_state_proof, dict) and before is not None:
                validate_source_backed_state(
                    before,
                    pre_state_proof.get("expression"),
                    pre_state_proof.get("kind"),
                    f"{location}.stateBefore",
                    result,
                    post_state=False,
                )
            if domain_proof and domain_proof.get("domainId"):
                finite_domains[str(domain_proof["domainId"])].append(
                    {
                        "location": location,
                        "stateBefore": item.get("stateBefore"),
                        **domain_proof,
                    }
                )
            post_state_proof = item.get("postStateProof")
            if not isinstance(post_state_proof, dict):
                result.add(f"{location}.postStateProof", "must be a structured source proof, not free-form prose")
            else:
                require_fields(post_state_proof, ("expression", "sourceLocation", "evidence", "provesState"), f"{location}.postStateProof", result)
                proves_state = concrete_state(post_state_proof.get("provesState"), f"{location}.postStateProof.provesState", result)
                if proves_state is not None and proves_state != item.get("stateAfter"):
                    result.add(
                        f"{location}.postStateProof.provesState",
                        f"must equal stateAfter {item.get('stateAfter')!r}",
                    )
                validate_evidence(post_state_proof.get("evidence"), f"{location}.postStateProof.evidence", result, project_root, source_cache)
                validate_source_condition(
                    {
                        "kind": "UNCONDITIONAL",
                        "expression": post_state_proof.get("expression"),
                        "sourceLocation": post_state_proof.get("sourceLocation"),
                    },
                    f"{location}.postStateProof.sourceAnchor",
                    result,
                    project_root,
                    source_cache,
                    post_state_proof.get("evidence"),
                )
                if after is not None:
                    authenticity_expression = post_state_proof.get("expression")
                    authenticity_kind = None
                    if isinstance(pre_state_proof, dict):
                        authenticity_expression = (
                            f"{pre_state_proof.get('expression', '')}\n{authenticity_expression or ''}"
                        )
                        authenticity_kind = pre_state_proof.get("kind")
                    validate_source_backed_state(
                        after,
                        authenticity_expression,
                        authenticity_kind,
                        f"{location}.stateAfter",
                        result,
                        post_state=True,
                    )
        else:
            non_empty_string(item.get("stateBefore"), f"{location}.stateBefore", result)
            non_empty_string(item.get("stateAfter"), f"{location}.stateAfter", result)
        validate_evidence(item.get("sourceEvidence"), f"{location}.sourceEvidence", result, project_root, source_cache)
        reachability_disposition = item.get("reachabilityDisposition")
        validate_reachability_records(
            item.get("operationReachability"),
            operation_refs,
            reachability_disposition,
            f"{location}.operationReachability",
            result,
            operations,
            item.get("sourceEvidence"),
            project_root,
            source_cache,
            allow_unresolved,
        )
        if reachability_disposition == "NO_ENTRYPOINT_PATH" and disposition_kind != "EXCLUDED":
            result.add(f"{location}.reachabilityDisposition", "NO_ENTRYPOINT_PATH is only valid for an EXCLUDED State Mutation")
        if reachability_disposition == "NO_ENTRYPOINT_PATH":
            validate_no_entrypoint_proof(
                item.get("noEntrypointProof"),
                f"{location}.noEntrypointProof",
                result,
                operations,
                item.get("sourceEvidence"),
                project_root,
                source_cache,
            )
        validate_behavior_omissions(
            item.get("behaviorOmissions"),
            operation_refs,
            f"{location}.behaviorOmissions",
            result,
            operations,
            project_root,
            source_cache,
        )
        validate_item_review(item, location, result)
    for domain_id, records in finite_domains.items():
        declared_domains = {frozenset(record["domainValues"]) for record in records}
        if len(declared_domains) != 1:
            result.add(f"state-mutations.yaml.preStateDomains[{domain_id}]", "all mutations in one domainId must declare identical domainValues")
            continue
        domain_values = set(next(iter(declared_domains)))
        modeled_states = {str(record["stateBefore"]) for record in records}
        excluded_states = set().union(*(record["excludedStates"] for record in records))
        overlap = modeled_states & excluded_states
        if overlap:
            result.add(f"state-mutations.yaml.preStateDomains[{domain_id}]", f"states cannot be both modeled and excluded: {sorted(overlap)}")
        missing_states = domain_values - modeled_states - excluded_states
        extra_states = (modeled_states | excluded_states) - domain_values
        if missing_states:
            result.add(f"state-mutations.yaml.preStateDomains[{domain_id}]", f"domain states lack a modeled Mutation or source-backed exclusion: {sorted(missing_states)}")
        if extra_states:
            result.add(f"state-mutations.yaml.preStateDomains[{domain_id}]", f"modeled or excluded states are absent from domainValues: {sorted(extra_states)}")
    return mutations


def validate_interactions(
    document: Any,
    operations: dict[str, dict[str, Any]],
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
    allow_unresolved: bool,
    census_ids: set[str] | None,
) -> dict[str, dict[str, Any]]:
    source_name = "outbound-interactions.yaml.outboundInteractions"
    items = require_schema(document, "outbound-interactions.yaml", "outboundInteractions", result)
    interactions = unique_index(items, source_name, result)
    required = (
        "id",
        "callerServiceRef",
        "callerComponentRef",
        "localClientComponentRef",
        "callerOperationRefs",
        "callerReachabilityDisposition",
        "callerReachability",
        "targetServiceRef",
        "targetIdentityEvidence",
        "transport",
        "operation",
        "correlationDisposition",
        "correlationBindings",
        "locallyObservableResult",
        "remoteAuthorityTreatment",
        "usageDisposition",
        "censusRefs",
        "sourceEvidence",
        "behaviorOmissions",
        "reviewStatus",
    )
    observable_pairs: dict[tuple[str, str], list[str]] = defaultdict(list)
    observable_texts: list[tuple[str, str]] = []
    for index, item in enumerate(items):
        location = f"{source_name}[{index}]"
        require_fields(item, required, location, result)
        interaction_id = item.get("id")
        if isinstance(interaction_id, str) and re.fullmatch(r"oi-\d+", interaction_id.strip(), re.IGNORECASE):
            result.add(f"{location}.id", "sequential synthetic ids are forbidden; use a stable semantic remote-operation id")
        for field_name in ("callerServiceRef", "callerComponentRef", "localClientComponentRef", "targetServiceRef"):
            non_empty_string(item.get(field_name), f"{location}.{field_name}", result)
        local_client = item.get("localClientComponentRef")
        if isinstance(local_client, str) and local_client.strip().lower() == "this":
            result.add(f"{location}.localClientComponentRef", "must name the actual local client, producer, or task wrapper; 'this' is not an identity")
        target_service = item.get("targetServiceRef")
        if isinstance(target_service, str):
            if SYNTHETIC_TARGET_SERVICE.search(target_service.strip()):
                result.add(
                    f"{location}.targetServiceRef",
                    "synthetic *-remote-authority targets are forbidden; use a source-proven deployable service, topic, or queue identity",
                )
            if re.fullmatch(r"[A-ZÀ-Ž][A-Za-zÀ-ž0-9]*(?:Service|Client|Controller)", target_service.strip()):
                result.add(
                    f"{location}.targetServiceRef",
                    "looks like a local class name; use the remote deployable service, topic authority, or persistent-task queue identifier",
                )
            for local_field in ("callerComponentRef", "localClientComponentRef"):
                local_value = item.get(local_field)
                if isinstance(local_value, str) and target_service.strip().lower() == local_value.strip().lower():
                    result.add(f"{location}.targetServiceRef", f"must identify the remote authority, not local {local_field}")
        validate_evidence(
            item.get("targetIdentityEvidence"),
            f"{location}.targetIdentityEvidence",
            result,
            project_root,
            source_cache,
        )
        transport = item.get("transport")
        operation_name = non_empty_string(item.get("operation"), f"{location}.operation", result)
        if operation_name and ATOMIC_OPERATION_CONJUNCTION.search(operation_name):
            result.add(f"{location}.operation", "must name one atomic remote operation; split alternatives into separate Interactions")
        if operation_name and transport in {"REST", "GRAPHQL", "RPC"} and operation_name.strip().lower() in GENERIC_CLIENT_OPERATIONS:
            result.add(
                f"{location}.operation",
                "generic transport method names are forbidden; converge direct transport and wrapper censusRefs on the semantic client operation",
            )
        if transport == "PERSISTENT_TASK":
            task_type = non_empty_string(item.get("taskType"), f"{location}.taskType", result)
            if operation_name and operation_name.strip().lower() in GENERIC_PERSISTENT_TASK_OPERATIONS:
                result.add(f"{location}.operation", "generic save/persist/createTask is not an atomic persistent-task operation; name the task type")
            if task_type and operation_name and task_type.strip().lower() not in operation_name.strip().lower():
                result.add(f"{location}.operation", "must identify the declared taskType rather than a generic repository action")
        target_hint = item.get("targetOperationHint")
        if target_hint is not None:
            parsed_hint = non_empty_string(target_hint, f"{location}.targetOperationHint", result)
            if parsed_hint and ATOMIC_OPERATION_CONJUNCTION.search(parsed_hint):
                result.add(f"{location}.targetOperationHint", "must identify one atomic target operation")
        caller_refs = string_list(item.get("callerOperationRefs"), f"{location}.callerOperationRefs", result, non_empty=False)
        for operation_ref in caller_refs:
            if operation_ref not in operations:
                result.add(f"{location}.callerOperationRefs", f"unknown Operation reference {operation_ref!r}")
        census_refs = string_list(item.get("censusRefs"), f"{location}.censusRefs", result)
        if len(census_refs) != len(set(census_refs)):
            result.add(f"{location}.censusRefs", "must contain unique Outbound Interaction census references")
        if census_ids is not None:
            for census_ref in census_refs:
                if census_ref not in census_ids:
                    result.add(f"{location}.censusRefs", f"unknown Outbound Interaction census reference {census_ref!r}")
        convergence = item.get("callerConvergence")
        if len(caller_refs) > 1:
            if not isinstance(convergence, dict):
                result.add(f"{location}.callerConvergence", "multiple callerOperationRefs require a SAME_CLIENT_OPERATION convergence declaration")
            else:
                if convergence.get("kind") != "SAME_CLIENT_OPERATION":
                    result.add(f"{location}.callerConvergence.kind", "must equal SAME_CLIENT_OPERATION")
                non_empty_string(convergence.get("reason"), f"{location}.callerConvergence.reason", result)
                validate_evidence(
                    convergence.get("sharedEvidence"),
                    f"{location}.callerConvergence.sharedEvidence",
                    result,
                    project_root,
                    source_cache,
                )
        elif convergence is not None:
            result.add(f"{location}.callerConvergence", "is only allowed when more than one caller Operation converges on the same client operation")
        if item.get("transport") not in TRANSPORTS:
            result.add(f"{location}.transport", f"must be one of {sorted(TRANSPORTS)}")
        correlation_kind = item.get("correlationDisposition")
        if correlation_kind not in CORRELATION_DISPOSITIONS:
            result.add(f"{location}.correlationDisposition", f"must be one of {sorted(CORRELATION_DISPOSITIONS)}")
        bindings = item.get("correlationBindings")
        if not isinstance(bindings, list):
            result.add(f"{location}.correlationBindings", "must be a list")
            bindings = []
        for binding_index, binding in enumerate(bindings):
            binding_location = f"{location}.correlationBindings[{binding_index}]"
            if not isinstance(binding, dict):
                result.add(binding_location, "must be a mapping")
                continue
            validate_correlation_binding(binding, binding_location, result, project_root, source_cache)
        if correlation_kind == "BOUND" and not bindings:
            result.add(f"{location}.correlationBindings", "BOUND requires at least one explicit binding")
        if correlation_kind == "NO_EXPLICIT_BINDING" and bindings:
            result.add(f"{location}.correlationBindings", "NO_EXPLICIT_BINDING requires an empty list")
        if correlation_kind == "NO_EXPLICIT_BINDING":
            absence_proof = item.get("correlationAbsenceProof")
            if not isinstance(absence_proof, dict):
                result.add(f"{location}.correlationAbsenceProof", "NO_EXPLICIT_BINDING requires a structured absence proof")
            else:
                require_fields(
                    absence_proof,
                    ("inspectedRequestEvidence", "reason"),
                    f"{location}.correlationAbsenceProof",
                    result,
                )
                validate_evidence(
                    absence_proof.get("inspectedRequestEvidence"),
                    f"{location}.correlationAbsenceProof.inspectedRequestEvidence",
                    result,
                    project_root,
                    source_cache,
                )
                non_empty_string(absence_proof.get("reason"), f"{location}.correlationAbsenceProof.reason", result)
                inspected_text = evidence_source_text(absence_proof.get("inspectedRequestEvidence"), project_root, source_cache)
                identifier_fields = sorted(set(IDENTIFIER_FIELD_PATTERN.findall(inspected_text)))
                if identifier_fields:
                    result.add(
                        f"{location}.correlationDisposition",
                        f"NO_EXPLICIT_BINDING is contradicted by identifier-like request/message fields {identifier_fields[:8]}; record the real value-flow binding",
                    )
        if correlation_kind == "UNRESOLVED" and not allow_unresolved:
            result.add(f"{location}.correlationDisposition", "UNRESOLVED is forbidden in a verified annotation batch")
        observable = item.get("locallyObservableResult")
        if not isinstance(observable, dict):
            result.add(f"{location}.locallyObservableResult", "must be a mapping")
        else:
            require_fields(observable, ("success", "failure", "successEvidence", "failureEvidence"), f"{location}.locallyObservableResult", result)
            success = non_empty_string(observable.get("success"), f"{location}.locallyObservableResult.success", result)
            failure = non_empty_string(observable.get("failure"), f"{location}.locallyObservableResult.failure", result)
            success_normalized = success.strip().lower().rstrip(".") if success else ""
            failure_normalized = failure.strip().lower().rstrip(".") if failure else ""
            if success and (
                any(success.lower().startswith(prefix) for prefix in GENERIC_OBSERVABLE_PREFIXES)
                or success_normalized in GENERIC_OBSERVABLE_EXACT
            ):
                result.add(f"{location}.locallyObservableResult.success", "generic observable-result template is forbidden")
            if failure and (
                any(failure.lower().startswith(prefix) for prefix in GENERIC_OBSERVABLE_PREFIXES)
                or failure_normalized in GENERIC_OBSERVABLE_EXACT
            ):
                result.add(f"{location}.locallyObservableResult.failure", "generic observable-result template is forbidden")
            validate_evidence(
                observable.get("successEvidence"),
                f"{location}.locallyObservableResult.successEvidence",
                result,
                project_root,
                source_cache,
            )
            validate_evidence(
                observable.get("failureEvidence"),
                f"{location}.locallyObservableResult.failureEvidence",
                result,
                project_root,
                source_cache,
            )
            if success and failure:
                observable_pairs[(success.strip().lower(), failure.strip().lower())].append(str(item.get("id", location)))
                observable_texts.append((str(item.get("id", location)), f"{success} {failure}"))
        if item.get("remoteAuthorityTreatment") != "LOCAL_OBSERVATION_ONLY":
            result.add(f"{location}.remoteAuthorityTreatment", "must equal LOCAL_OBSERVATION_ONLY")
        usage = item.get("usageDisposition")
        if not isinstance(usage, dict):
            result.add(f"{location}.usageDisposition", "must be a mapping")
        else:
            usage_kind = usage.get("kind")
            if usage_kind not in INTERACTION_USAGE_DISPOSITIONS:
                result.add(f"{location}.usageDisposition.kind", f"must be one of {sorted(INTERACTION_USAGE_DISPOSITIONS)}")
            behavior_refs = string_list(usage.get("behaviorRefs"), f"{location}.usageDisposition.behaviorRefs", result, non_empty=False)
            non_empty_string(usage.get("reason"), f"{location}.usageDisposition.reason", result)
            if usage_kind == "REFERENCED_BY_BEHAVIOR" and not behavior_refs:
                result.add(f"{location}.usageDisposition.behaviorRefs", "REFERENCED_BY_BEHAVIOR requires at least one Behavior reference")
            if usage_kind in {"SUPPORTING_ONLY", "EXCLUDED"} and behavior_refs:
                result.add(f"{location}.usageDisposition.behaviorRefs", f"{usage_kind} must not reference a Behavior")
            if usage_kind == "UNRESOLVED" and not allow_unresolved:
                result.add(f"{location}.usageDisposition.kind", "UNRESOLVED is forbidden in a verified annotation batch")
        validate_evidence(item.get("sourceEvidence"), f"{location}.sourceEvidence", result, project_root, source_cache)
        reachability_disposition = item.get("callerReachabilityDisposition")
        validate_reachability_records(
            item.get("callerReachability"),
            caller_refs,
            reachability_disposition,
            f"{location}.callerReachability",
            result,
            operations,
            item.get("sourceEvidence"),
            project_root,
            source_cache,
            allow_unresolved,
        )
        usage_kind = usage.get("kind") if isinstance(usage, dict) else None
        if reachability_disposition == "NO_ENTRYPOINT_PATH" and usage_kind not in {"SUPPORTING_ONLY", "EXCLUDED"}:
            result.add(f"{location}.callerReachabilityDisposition", "NO_ENTRYPOINT_PATH requires SUPPORTING_ONLY or EXCLUDED usage")
        if reachability_disposition == "NO_ENTRYPOINT_PATH":
            validate_no_entrypoint_proof(
                item.get("noEntrypointProof"),
                f"{location}.noEntrypointProof",
                result,
                operations,
                item.get("sourceEvidence"),
                project_root,
                source_cache,
            )
        validate_behavior_omissions(
            item.get("behaviorOmissions"),
            caller_refs,
            f"{location}.behaviorOmissions",
            result,
            operations,
            project_root,
            source_cache,
        )
        if len(caller_refs) > 1 and isinstance(convergence, dict):
            shared_evidence = {
                str(entry) for entry in convergence.get("sharedEvidence", []) if isinstance(entry, str)
            } if isinstance(convergence.get("sharedEvidence"), list) else set()
            reachability_records = item.get("callerReachability")
            if isinstance(reachability_records, list):
                for reachability_index, reachability in enumerate(reachability_records):
                    call_path = set(reachability.get("callPath", [])) if isinstance(reachability, dict) and isinstance(reachability.get("callPath"), list) else set()
                    if shared_evidence and not shared_evidence.intersection(call_path):
                        result.add(
                            f"{location}.callerReachability[{reachability_index}].callPath",
                            "must contain callerConvergence.sharedEvidence so all callers demonstrably converge",
                        )
        validate_item_review(item, location, result)
    for _observable_pair, interaction_ids in observable_pairs.items():
        if len(interaction_ids) >= 3:
            preview = interaction_ids[:5]
            suffix = "..." if len(interaction_ids) > len(preview) else ""
            result.warn(
                "outbound-interactions.yaml.outboundInteractions",
                f"{len(interaction_ids)} Interactions reuse the same observable success/failure text for {preview}{suffix}; review whether the shared wording is justified by the same observable-result kind",
            )
    report_similar_templates(observable_texts, source_name, "Interaction observable-result", result)
    return interactions


def validate_state_map(
    value: Any,
    bindings: dict[str, Any],
    location: str,
    result: ValidationResult,
) -> dict[str, str]:
    if not isinstance(value, dict):
        result.add(location, "must be a stateRef-to-concrete-state mapping")
        return {}
    actual_keys = {str(key) for key in value}
    expected_keys = set(bindings)
    if actual_keys != expected_keys:
        missing = sorted(expected_keys - actual_keys)
        extra = sorted(actual_keys - expected_keys)
        if missing:
            result.add(location, f"missing stateRef keys {missing}")
        if extra:
            result.add(location, f"unknown stateRef keys {extra}")
    parsed: dict[str, str] = {}
    for key, state in value.items():
        concrete = concrete_state(state, f"{location}.{key}", result)
        if concrete is not None:
            parsed[str(key)] = concrete
    return parsed


def validate_expected_initial_state(
    value: Any,
    location: str,
    result: ValidationResult,
    *,
    allow_empty: bool = False,
) -> dict[str, set[str]]:
    if not isinstance(value, dict) or (not value and not allow_empty):
        requirement = "a state mapping (empty is allowed for CROSS_SERVICE)" if allow_empty else "a non-empty stateRef-to-state-or-state-list mapping"
        result.add(location, f"must be {requirement}")
        return {}
    parsed: dict[str, set[str]] = {}
    for state_ref, expected_value in value.items():
        values = expected_value if isinstance(expected_value, list) else [expected_value]
        if not values:
            result.add(f"{location}.{state_ref}", "must contain at least one concrete state")
            continue
        concrete_values: set[str] = set()
        for value_index, state in enumerate(values):
            concrete = concrete_state(state, f"{location}.{state_ref}[{value_index}]", result)
            if concrete is not None:
                concrete_values.add(concrete)
        if len(concrete_values) != len(values):
            result.add(f"{location}.{state_ref}", "must contain unique concrete states")
        parsed[str(state_ref)] = concrete_values
    return parsed


def validate_behavior_document(
    document: Any,
    source_name: str,
    operations: dict[str, dict[str, Any]],
    mutations: dict[str, dict[str, Any]],
    interactions: dict[str, dict[str, Any]],
    result: ValidationResult,
    project_root: Path | None,
    source_cache: dict[Path, str],
    mutation_usage: dict[str, set[str]],
    interaction_usage: dict[str, set[str]],
    allow_unresolved: bool,
) -> tuple[str | None, set[str], int, Counter[str], int, int, list[tuple[str, str, str]]]:
    if not isinstance(document, dict):
        result.add(source_name, "document must be a mapping")
        return None, set(), 0, Counter(), 0, 0, []
    if str(document.get("schemaVersion")) != SCHEMA_VERSION:
        result.add(f"{source_name}.schemaVersion", f"must equal {SCHEMA_VERSION!r}")
    document_project_ref = non_empty_string(document.get("projectRef"), f"{source_name}.projectRef", result)
    annotation_status = non_empty_string(document.get("annotationStatus"), f"{source_name}.annotationStatus", result)
    if annotation_status and not ANNOTATION_STATUS_PATTERN.fullmatch(annotation_status):
        result.add(f"{source_name}.annotationStatus", "must be IN_PROGRESS, UNREVIEWED_COMPLETE, VERIFIED, GOLD, or ANNOTATOR_<ID>_UNREVIEWED_COMPLETE")
    behavior = document.get("behavior")
    if not isinstance(behavior, dict):
        result.add(f"{source_name}.behavior", "must be a mapping")
        return None, set(), 0, Counter(), 0, 0, []
    root = f"{source_name}.behavior"
    for field_name in ("id", "projectRef", "name", "goal"):
        non_empty_string(behavior.get(field_name), f"{root}.{field_name}", result)
    if document_project_ref and behavior.get("projectRef") != document_project_ref:
        result.add(f"{root}.projectRef", "must equal the document projectRef")
    behavior_id = behavior.get("id") if isinstance(behavior.get("id"), str) else None
    effect_scope = behavior.get("effectScope", "LOCAL_STATE")
    if effect_scope not in EFFECT_SCOPES:
        result.add(f"{root}.effectScope", f"must be one of {sorted(EFFECT_SCOPES)}")
    trigger_refs: set[str] = set()
    triggers = behavior.get("triggers")
    legacy_trigger = behavior.get("trigger")
    if triggers is not None and legacy_trigger is not None:
        result.add(root, "use either triggers or legacy trigger, not both")
    if isinstance(triggers, list) and triggers:
        primary_count = 0
        for trigger_index, trigger in enumerate(triggers):
            trigger_location = f"{root}.triggers[{trigger_index}]"
            if not isinstance(trigger, dict):
                result.add(trigger_location, "must be a mapping")
                continue
            trigger_ref = non_empty_string(trigger.get("operationRef"), f"{trigger_location}.operationRef", result)
            role = trigger.get("role")
            if role not in TRIGGER_ROLES:
                result.add(f"{trigger_location}.role", f"must be one of {sorted(TRIGGER_ROLES)}")
            if role == "PRIMARY":
                primary_count += 1
            if trigger_ref is not None:
                if trigger_ref in trigger_refs:
                    result.add(f"{trigger_location}.operationRef", f"duplicate trigger Operation {trigger_ref!r}")
                trigger_refs.add(trigger_ref)
                if trigger_ref not in operations:
                    result.add(f"{trigger_location}.operationRef", f"unknown Operation reference {trigger_ref!r}")
            validate_evidence(trigger.get("evidence"), f"{trigger_location}.evidence", result, project_root, source_cache)
        if primary_count != 1:
            result.add(f"{root}.triggers", "must contain exactly one PRIMARY trigger")
    elif triggers is not None:
        result.add(f"{root}.triggers", "must be a non-empty list")
    elif isinstance(legacy_trigger, dict):
        trigger_ref = non_empty_string(legacy_trigger.get("operationRef"), f"{root}.trigger.operationRef", result)
        if trigger_ref is not None:
            trigger_refs.add(trigger_ref)
            if trigger_ref not in operations:
                result.add(f"{root}.trigger.operationRef", f"unknown Operation reference {trigger_ref!r}")
        validate_evidence(legacy_trigger.get("evidence"), f"{root}.trigger.evidence", result, project_root, source_cache)
        result.warn(f"{root}.trigger", "legacy single trigger is accepted for migration; Ground Truth 2.4 should use triggers")
    else:
        result.add(f"{root}.triggers", "must be a non-empty list (or a legacy trigger during migration)")

    scenarios_value = behavior.get("scenarios", [])
    if not isinstance(scenarios_value, list):
        result.add(f"{root}.scenarios", "must be a list")
        scenarios_value = []
    scenario_entries: list[tuple[dict[str, Any], str, str | None]] = []
    for scenario_index, scenario in enumerate(scenarios_value):
        location = f"{root}.scenarios[{scenario_index}]"
        if not isinstance(scenario, dict):
            result.add(location, "must be a mapping")
        else:
            scenario_entries.append((scenario, location, None))
    expanded_templates, template_ids = expand_scenario_templates(behavior.get("scenarioTemplates"), root, result)
    scenario_entries.extend(expanded_templates)
    if not scenario_entries:
        result.add(root, "must contain at least one direct Scenario or expanded Scenario Template")
    logical_scenario_count = len(scenarios_value) + len(template_ids)
    expanded_scenario_count = len(scenario_entries)
    if expanded_scenario_count > 20 and not template_ids:
        result.warn(
            f"{root}.scenarios",
            f"contains {expanded_scenario_count} direct Scenarios; use scenarioTemplates when paths differ only by finite state values",
        )
    seen_scenario_ids: set[str] = set()
    direct_scenario_ids: set[str] = set()
    scenario_fingerprints: list[tuple[str, str, str]] = []
    logical_initial_states: dict[str, list[dict[str, str]]] = defaultdict(list)
    logical_effect_refs: dict[str, dict[str, set[str]]] = defaultdict(
        lambda: {"stateMutationRefs": set(), "interactionRefs": set()}
    )
    behavior_transition_count = 0
    behavior_interaction_count = 0
    scenario_counts: Counter[str] = Counter()

    for scenario, location, template_id in scenario_entries:
        scenario_id = non_empty_string(scenario.get("id"), f"{location}.id", result)
        if scenario_id is not None:
            if scenario_id in seen_scenario_ids:
                result.add(f"{location}.id", f"duplicate scenario id {scenario_id!r}")
            seen_scenario_ids.add(scenario_id)
            if template_id is None:
                direct_scenario_ids.add(scenario_id)
            scenario_for_fingerprint = copy.deepcopy(scenario)
            scenario_for_fingerprint.pop("id", None)
            fingerprint = json.dumps(scenario_for_fingerprint, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            scenario_fingerprints.append((fingerprint, behavior_id or source_name, scenario_id))
        scenario_kind = scenario.get("kind")
        if scenario_kind not in SCENARIO_KINDS:
            result.add(f"{location}.kind", f"must be one of {sorted(SCENARIO_KINDS)}")
        else:
            scenario_counts[scenario_kind] += 1

        bindings = scenario.get("stateBindings")
        if not isinstance(bindings, dict) or (not bindings and effect_scope != "CROSS_SERVICE"):
            result.add(f"{location}.stateBindings", "must be a mapping; it may be empty only for CROSS_SERVICE Behaviors")
            bindings = {}
        seen_binding_identities: dict[tuple[str, str, str], str] = {}
        for state_ref, binding in bindings.items():
            binding_location = f"{location}.stateBindings.{state_ref}"
            if not isinstance(binding, dict):
                result.add(binding_location, "must be a mapping")
                continue
            aggregate_ref = non_empty_string(binding.get("aggregateRef"), f"{binding_location}.aggregateRef", result)
            instance_ref = non_empty_string(binding.get("instanceRef"), f"{binding_location}.instanceRef", result)
            state_dimension = non_empty_string(binding.get("stateDimension"), f"{binding_location}.stateDimension", result)
            if aggregate_ref and instance_ref and state_dimension:
                identity = (aggregate_ref, instance_ref, state_dimension)
                previous = seen_binding_identities.get(identity)
                if previous is not None:
                    result.add(binding_location, f"duplicates state identity already bound by stateRef {previous!r}")
                seen_binding_identities[identity] = str(state_ref)

        initial = validate_state_map(scenario.get("initialState"), bindings, f"{location}.initialState", result)
        final = validate_state_map(scenario.get("finalState"), bindings, f"{location}.finalState", result)
        logical_ref = template_id or scenario_id
        if logical_ref is not None:
            logical_initial_states[logical_ref].append(initial)
        state_cursor = dict(initial)
        transitioned: set[str] = set()
        scenario_transition_count = 0
        semantic_failure_steps = 0
        semantic_success_steps = 0
        seen_step_ids: set[str] = set()
        steps = scenario.get("steps")
        if not isinstance(steps, list) or not steps:
            result.add(f"{location}.steps", "must be a non-empty ordered list")
            steps = []
        for step_index, step in enumerate(steps):
            step_location = f"{location}.steps[{step_index}]"
            if not isinstance(step, dict):
                result.add(step_location, "must be a mapping")
                continue
            step_id = non_empty_string(step.get("id"), f"{step_location}.id", result)
            if step_id is not None:
                if step_id in seen_step_ids:
                    result.add(f"{step_location}.id", f"duplicate step id {step_id!r}")
                seen_step_ids.add(step_id)
            step_kind = step.get("kind")
            if step_kind in {"VALIDATE", "DECISION", "RETURN"}:
                semantic_failure_steps += 1
            if step_kind in {"RETURN", "DECISION", "INTERACTION"}:
                semantic_success_steps += 1
            validate_evidence(step.get("evidence"), f"{step_location}.evidence", result, project_root, source_cache)
            if step_kind == "TRANSITION":
                scenario_transition_count += 1
                behavior_transition_count += 1
                state_ref = non_empty_string(step.get("stateRef"), f"{step_location}.stateRef", result)
                mutation_ref = non_empty_string(step.get("stateMutationRef"), f"{step_location}.stateMutationRef", result)
                from_state = concrete_state(step.get("from"), f"{step_location}.from", result)
                to_state = concrete_state(step.get("to"), f"{step_location}.to", result)
                if state_ref is not None and state_ref not in bindings:
                    result.add(f"{step_location}.stateRef", f"unknown stateRef {state_ref!r}")
                if from_state is not None and to_state is not None and from_state == to_state:
                    result.add(step_location, "from and to are equal; this is not a state transition")
                if state_ref is not None and state_ref in bindings and from_state is not None and to_state is not None:
                    expected = state_cursor.get(state_ref)
                    if expected != from_state:
                        result.add(step_location, f"state discontinuity for {state_ref!r}: expected from={expected!r}, actual from={from_state!r}")
                    state_cursor[state_ref] = to_state
                    transitioned.add(state_ref)
                mutation = mutations.get(mutation_ref) if mutation_ref is not None else None
                if logical_ref is not None and mutation_ref is not None:
                    logical_effect_refs[logical_ref]["stateMutationRefs"].add(mutation_ref)
                if mutation_ref is not None and mutation is None:
                    result.add(f"{step_location}.stateMutationRef", f"unknown State Mutation reference {mutation_ref!r}")
                elif mutation is not None:
                    mutation_usage[mutation_ref].add(behavior_id or source_name)
                    disposition = mutation.get("groundTruthDisposition")
                    if not isinstance(disposition, dict) or disposition.get("kind") != "INCLUDED":
                        result.add(f"{step_location}.stateMutationRef", "referenced State Mutation must have INCLUDED disposition")
                    if state_ref in bindings and isinstance(bindings[state_ref], dict):
                        binding = bindings[state_ref]
                        for binding_field in ("aggregateRef", "instanceRef", "stateDimension"):
                            if binding.get(binding_field) != mutation.get(binding_field):
                                result.add(step_location, f"{binding_field} does not match State Mutation {mutation_ref!r}")
                    if from_state is not None and mutation.get("stateBefore") != from_state:
                        result.add(step_location, f"from does not match State Mutation {mutation_ref!r}")
                    if to_state is not None and mutation.get("stateAfter") != to_state:
                        result.add(step_location, f"to does not match State Mutation {mutation_ref!r}")
                    operation_refs = mutation.get("triggeringOperationRefs")
                    if isinstance(operation_refs, list):
                        missing_trigger_refs = sorted(trigger_refs - set(operation_refs))
                        if missing_trigger_refs:
                            result.add(step_location, f"Behavior triggers {missing_trigger_refs} are absent from State Mutation triggeringOperationRefs")
            elif step_kind in INTERACTION_STEP_KINDS:
                behavior_interaction_count += 1
                interaction_ref = non_empty_string(step.get("interactionRef"), f"{step_location}.interactionRef", result)
                if interaction_ref is not None and interaction_ref not in interactions:
                    result.add(f"{step_location}.interactionRef", f"unknown Interaction reference {interaction_ref!r}")
                elif interaction_ref is not None:
                    if logical_ref is not None:
                        logical_effect_refs[logical_ref]["interactionRefs"].add(interaction_ref)
                    interaction_usage[interaction_ref].add(behavior_id or source_name)
                    interaction = interactions[interaction_ref]
                    caller_refs = interaction.get("callerOperationRefs")
                    if isinstance(caller_refs, list):
                        missing_trigger_refs = sorted(trigger_refs - set(caller_refs))
                        if missing_trigger_refs:
                            result.add(step_location, f"Behavior triggers {missing_trigger_refs} are absent from Interaction callerOperationRefs")
                    step_evidence = {str(entry) for entry in step.get("evidence", []) if isinstance(entry, str)} if isinstance(step.get("evidence"), list) else set()
                    interaction_evidence = {
                        str(entry) for entry in interaction.get("sourceEvidence", []) if isinstance(entry, str)
                    } if isinstance(interaction.get("sourceEvidence"), list) else set()
                    if step_evidence and interaction_evidence and not step_evidence.intersection(interaction_evidence):
                        result.add(
                            f"{step_location}.evidence",
                            f"must overlap sourceEvidence of Interaction {interaction_ref!r}; correlated templates must bind the matching evidence per case",
                        )
            elif step_kind not in OTHER_STEP_KINDS:
                result.add(f"{step_location}.kind", "unsupported step kind")

        outcome = scenario.get("outcome")
        outcome_kind = outcome.get("kind") if isinstance(outcome, dict) else None
        if outcome_kind not in OUTCOME_KINDS:
            result.add(f"{location}.outcome.kind", f"must be one of {sorted(OUTCOME_KINDS)}")
        commit_disposition = outcome.get("commitDisposition") if isinstance(outcome, dict) else None
        if commit_disposition not in COMMIT_DISPOSITIONS:
            result.add(f"{location}.outcome.commitDisposition", f"must be one of {sorted(COMMIT_DISPOSITIONS)}")
        if isinstance(outcome, dict):
            validate_evidence(outcome.get("evidence"), f"{location}.outcome.evidence", result, project_root, source_cache)
        else:
            result.add(f"{location}.outcome", "must be a mapping")
        if outcome_kind in {"SUCCESS", "ACCEPTED"}:
            allowed_commit = {"COMMITTED", "ASYNC_ACCEPTED"} if scenario_transition_count else {"NO_CHANGE", "ASYNC_ACCEPTED"}
            if commit_disposition not in allowed_commit:
                result.add(
                    f"{location}.outcome.commitDisposition",
                    f"{outcome_kind} with {scenario_transition_count} Transition(s) requires one of {sorted(allowed_commit)}",
                )
        elif outcome_kind == "BUSINESS_FAILURE":
            allowed_failure_commit = {"COMMITTED"} if scenario_transition_count else {"ROLLED_BACK", "NO_CHANGE"}
            if commit_disposition not in allowed_failure_commit:
                result.add(
                    f"{location}.outcome.commitDisposition",
                    f"BUSINESS_FAILURE with {scenario_transition_count} Transition(s) requires one of {sorted(allowed_failure_commit)}",
                )
        elif outcome_kind == "PARTIAL_FAILURE" and commit_disposition != "PARTIAL_COMMIT":
            result.add(f"{location}.outcome.commitDisposition", "PARTIAL_FAILURE requires PARTIAL_COMMIT")
        elif outcome_kind in {"RECOVERED", "COMPENSATED"} and commit_disposition not in {"COMMITTED", "PARTIAL_COMMIT"}:
            result.add(f"{location}.outcome.commitDisposition", f"{outcome_kind} requires COMMITTED or PARTIAL_COMMIT")
        validate_evidence(scenario.get("evidence"), f"{location}.evidence", result, project_root, source_cache)

        if scenario_transition_count == 0:
            if initial != final:
                result.add(location, "a zero-Transition Scenario must keep initialState equal to finalState")
            if scenario_kind == "FAILURE":
                if outcome_kind != "BUSINESS_FAILURE":
                    result.add(f"{location}.outcome.kind", "a zero-Transition FAILURE must have outcome BUSINESS_FAILURE")
                if semantic_failure_steps == 0:
                    result.add(f"{location}.steps", "a zero-Transition FAILURE requires a VALIDATE, DECISION, or RETURN step")
            elif scenario_kind in {"MAIN", "ALTERNATIVE"}:
                if outcome_kind not in {"SUCCESS", "ACCEPTED"}:
                    result.add(f"{location}.outcome.kind", "a successful zero-Transition Scenario must have outcome SUCCESS or ACCEPTED")
                if semantic_success_steps == 0:
                    result.add(f"{location}.steps", "a successful zero-Transition Scenario requires a RETURN, DECISION, or INTERACTION step")
            else:
                result.add(f"{location}.kind", "a zero-Transition Scenario must be FAILURE, MAIN, or ALTERNATIVE")

        for state_ref in bindings:
            if state_ref in transitioned:
                if final.get(state_ref) != state_cursor.get(state_ref):
                    result.add(f"{location}.finalState.{state_ref}", f"final state discontinuity: expected {state_cursor.get(state_ref)!r}, actual {final.get(state_ref)!r}")
            elif initial.get(state_ref) != final.get(state_ref):
                result.add(f"{location}.finalState.{state_ref}", "state changed without a TRANSITION")

    overlapping_logical_ids = sorted(direct_scenario_ids & template_ids)
    if overlapping_logical_ids:
        result.add(root, f"direct Scenario ids and Scenario Template ids overlap: {overlapping_logical_ids}")
    logical_scenario_refs = direct_scenario_ids | template_ids
    branch_coverage = behavior.get("branchCoverage")
    covered_scenario_refs: set[str] = set()
    if not isinstance(branch_coverage, list) or not branch_coverage:
        result.add(f"{root}.branchCoverage", "must be a non-empty source-branch ledger")
    else:
        seen_branch_ids: set[str] = set()
        expected_by_scenario_ref: dict[str, tuple[str, str]] = {}
        for branch_index, branch in enumerate(branch_coverage):
            branch_location = f"{root}.branchCoverage[{branch_index}]"
            if not isinstance(branch, dict):
                result.add(branch_location, "must be a mapping")
                continue
            require_fields(
                branch,
                ("id", "condition", "sourceCondition", "expectedInitialState", "effectRefs", "disposition", "scenarioRefs", "evidence"),
                branch_location,
                result,
            )
            branch_id = non_empty_string(branch.get("id"), f"{branch_location}.id", result)
            if branch_id is not None:
                if branch_id in seen_branch_ids:
                    result.add(f"{branch_location}.id", f"duplicate branch id {branch_id!r}")
                seen_branch_ids.add(branch_id)
            non_empty_string(branch.get("condition"), f"{branch_location}.condition", result)
            validate_source_condition(
                branch.get("sourceCondition"),
                f"{branch_location}.sourceCondition",
                result,
                project_root,
                source_cache,
                branch.get("evidence"),
            )
            expected_initial = validate_expected_initial_state(
                branch.get("expectedInitialState"),
                f"{branch_location}.expectedInitialState",
                result,
                allow_empty=effect_scope == "CROSS_SERVICE",
            )
            disposition = branch.get("disposition")
            if disposition not in BRANCH_DISPOSITIONS:
                result.add(f"{branch_location}.disposition", f"must be one of {sorted(BRANCH_DISPOSITIONS)}")
            scenario_refs = string_list(branch.get("scenarioRefs"), f"{branch_location}.scenarioRefs", result, non_empty=False)
            effect_refs_value = branch.get("effectRefs")
            declared_effect_refs: dict[str, set[str]] = {"stateMutationRefs": set(), "interactionRefs": set()}
            if not isinstance(effect_refs_value, dict):
                result.add(f"{branch_location}.effectRefs", "must be a mapping")
            else:
                require_fields(effect_refs_value, ("stateMutationRefs", "interactionRefs"), f"{branch_location}.effectRefs", result)
                for effect_field in ("stateMutationRefs", "interactionRefs"):
                    values = string_list(
                        effect_refs_value.get(effect_field),
                        f"{branch_location}.effectRefs.{effect_field}",
                        result,
                        non_empty=False,
                    )
                    if len(values) != len(set(values)):
                        result.add(f"{branch_location}.effectRefs.{effect_field}", "must contain unique references")
                    declared_effect_refs[effect_field] = set(values)
            if disposition == "SCENARIO":
                if not scenario_refs:
                    result.add(f"{branch_location}.scenarioRefs", "SCENARIO disposition requires at least one logical Scenario reference")
                for scenario_ref in scenario_refs:
                    if scenario_ref not in logical_scenario_refs:
                        result.add(f"{branch_location}.scenarioRefs", f"unknown direct Scenario or Scenario Template reference {scenario_ref!r}")
                    else:
                        covered_scenario_refs.add(scenario_ref)
                        expected_fingerprint = json.dumps(
                            {key: sorted(values) for key, values in expected_initial.items()},
                            ensure_ascii=False,
                            sort_keys=True,
                        )
                        previous_expected = expected_by_scenario_ref.get(scenario_ref)
                        if previous_expected is not None and previous_expected[0] != expected_fingerprint:
                            result.add(
                                f"{branch_location}.scenarioRefs",
                                f"Scenario reference {scenario_ref!r} is reused with different expectedInitialState than branch {previous_expected[1]!r}; split the Scenarios",
                            )
                        expected_by_scenario_ref[scenario_ref] = (expected_fingerprint, branch_id or branch_location)
                        for expanded_initial in logical_initial_states.get(scenario_ref, []):
                            missing_expected = sorted(set(expanded_initial) - set(expected_initial))
                            extra_expected = sorted(set(expected_initial) - set(expanded_initial))
                            if missing_expected:
                                result.add(
                                    f"{branch_location}.expectedInitialState",
                                    f"does not declare Scenario {scenario_ref!r} stateRefs {missing_expected}",
                                )
                            if extra_expected:
                                result.add(
                                    f"{branch_location}.expectedInitialState",
                                    f"declares stateRefs absent from Scenario {scenario_ref!r}: {extra_expected}",
                                )
                            for state_ref, state in expanded_initial.items():
                                allowed = expected_initial.get(state_ref, set())
                                if state not in allowed:
                                    result.add(
                                        f"{branch_location}.expectedInitialState.{state_ref}",
                                        f"does not permit Scenario {scenario_ref!r} initial state {state!r}",
                                    )
                actual_effect_refs = {"stateMutationRefs": set(), "interactionRefs": set()}
                for scenario_ref in scenario_refs:
                    for effect_field in actual_effect_refs:
                        actual_effect_refs[effect_field].update(logical_effect_refs.get(scenario_ref, {}).get(effect_field, set()))
                for effect_field in actual_effect_refs:
                    if declared_effect_refs[effect_field] != actual_effect_refs[effect_field]:
                        result.add(
                            f"{branch_location}.effectRefs.{effect_field}",
                            f"declared refs {sorted(declared_effect_refs[effect_field])} do not equal referenced Scenario refs {sorted(actual_effect_refs[effect_field])}",
                        )
            elif disposition in {"EXCLUDED", "UNRESOLVED"}:
                if scenario_refs:
                    result.add(f"{branch_location}.scenarioRefs", f"{disposition} must not reference a Scenario")
                validate_reason_code(
                    branch.get("reasonCode"),
                    OPERATION_REASON_CODES,
                    f"{branch_location}.reasonCode",
                    result,
                    unresolved=disposition == "UNRESOLVED",
                )
                source_fact_list(branch.get("sourceFacts"), f"{branch_location}.sourceFacts", result)
                non_empty_string(branch.get("reason"), f"{branch_location}.reason", result)
                if disposition == "UNRESOLVED" and not allow_unresolved:
                    result.add(f"{branch_location}.disposition", "UNRESOLVED branch coverage is forbidden in a verified annotation batch")
                if any(declared_effect_refs.values()):
                    result.add(f"{branch_location}.effectRefs", f"{disposition} branch must not declare Scenario effects")
            validate_evidence(branch.get("evidence"), f"{branch_location}.evidence", result, project_root, source_cache)
    uncovered_scenario_refs = sorted(logical_scenario_refs - covered_scenario_refs)
    if uncovered_scenario_refs:
        result.add(f"{root}.branchCoverage", f"does not cover logical Scenario references {uncovered_scenario_refs}")

    if behavior_transition_count == 0 and effect_scope != "CROSS_SERVICE":
        result.add(f"{root}.scenarios", "a Ground Truth Behavior must contain at least one TRANSITION across all Scenarios")
    if effect_scope == "CROSS_SERVICE" and behavior_interaction_count == 0:
        result.add(f"{root}.scenarios", "a CROSS_SERVICE Behavior must contain at least one Interaction step")
    validate_evidence(behavior.get("evidence"), f"{root}.evidence", result, project_root, source_cache)
    review = behavior.get("review")
    if not isinstance(review, dict):
        result.add(f"{root}.review", "must be a mapping")
    else:
        review_status = review.get("status")
        if review_status not in REVIEW_STATUSES:
            result.add(f"{root}.review.status", "must be UNREVIEWED, VERIFIED, or GOLD")
        contamination = review.get("contaminationStatus")
        if contamination not in {"CLEAN", "CONTAMINATED"}:
            result.add(f"{root}.review.contaminationStatus", "must be CLEAN or CONTAMINATED")
        if review_status in {"VERIFIED", "GOLD"}:
            reviewed_by = string_list(review.get("reviewedBy"), f"{root}.review.reviewedBy", result)
            string_list(review.get("reviewEvidence"), f"{root}.review.reviewEvidence", result)
            if review_status == "GOLD" and len(set(reviewed_by)) < 2:
                result.add(f"{root}.review.reviewedBy", "GOLD requires at least two distinct independent reviewers")
        if review_status == "GOLD" and contamination != "CLEAN":
            result.add(f"{root}.review", "a contaminated annotation cannot be GOLD")
    return (
        behavior_id,
        trigger_refs,
        behavior_transition_count,
        scenario_counts,
        logical_scenario_count,
        expanded_scenario_count,
        scenario_fingerprints,
    )


def validate_annotation_documents(
    operations_document: Any,
    mutations_document: Any,
    interactions_document: Any,
    behavior_documents: list[tuple[str, Any]],
    *,
    project_root: Path | None = None,
    census_operation_ids: set[str] | None = None,
    census_state_mutation_ids: set[str] | None = None,
    census_outbound_interaction_ids: set[str] | None = None,
    census_state_mutation_candidates: dict[str, dict[str, Any]] | None = None,
    census_outbound_interaction_candidates: dict[str, dict[str, Any]] | None = None,
    allow_unresolved: bool = False,
) -> ValidationResult:
    result = ValidationResult()
    source_cache: dict[Path, str] = {}
    operations = validate_operations(operations_document, result, project_root, source_cache, allow_unresolved)
    mutations = validate_mutations(
        mutations_document,
        operations,
        result,
        project_root,
        source_cache,
        allow_unresolved,
        census_state_mutation_ids,
    )
    interactions = validate_interactions(
        interactions_document,
        operations,
        result,
        project_root,
        source_cache,
        allow_unresolved,
        census_outbound_interaction_ids,
    )
    validate_census_semantics(
        operations,
        mutations,
        interactions,
        census_state_mutation_candidates,
        census_outbound_interaction_candidates,
        result,
        project_root,
    )
    mutation_usage: dict[str, set[str]] = defaultdict(set)
    interaction_usage: dict[str, set[str]] = defaultdict(set)
    behaviors: dict[str, tuple[set[str], int]] = {}
    scenario_counts: Counter[str] = Counter()
    total_transitions = 0
    total_logical_scenarios = 0
    total_expanded_scenarios = 0
    scenario_fingerprint_usage: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for source_name, document in behavior_documents:
        (
            behavior_id,
            trigger_refs,
            transitions,
            document_scenarios,
            logical_scenarios,
            expanded_scenarios,
            scenario_fingerprints,
        ) = validate_behavior_document(
            document,
            source_name,
            operations,
            mutations,
            interactions,
            result,
            project_root,
            source_cache,
            mutation_usage,
            interaction_usage,
            allow_unresolved,
        )
        total_transitions += transitions
        total_logical_scenarios += logical_scenarios
        total_expanded_scenarios += expanded_scenarios
        scenario_counts.update(document_scenarios)
        for fingerprint, fingerprint_behavior_id, scenario_id in scenario_fingerprints:
            scenario_fingerprint_usage[fingerprint].append((fingerprint_behavior_id, scenario_id))
        if behavior_id is not None:
            if behavior_id in behaviors:
                result.add(f"{source_name}.behavior.id", f"duplicate Behavior id {behavior_id!r}")
            behaviors[behavior_id] = (trigger_refs, transitions)

    duplicate_behavior_pairs: Counter[tuple[str, str]] = Counter()
    for usages in scenario_fingerprint_usage.values():
        behavior_ids_for_fingerprint = sorted({behavior_id for behavior_id, _ in usages})
        for left_index, left_behavior in enumerate(behavior_ids_for_fingerprint):
            for right_behavior in behavior_ids_for_fingerprint[left_index + 1 :]:
                duplicate_behavior_pairs[(left_behavior, right_behavior)] += 1
    for (left_behavior, right_behavior), duplicate_count in duplicate_behavior_pairs.items():
        result.add(
            "behaviors",
            f"{duplicate_count} exact Scenario bodies are duplicated across {left_behavior!r} and {right_behavior!r}; merge equivalent entrypoints with multiple triggers",
        )

    behavior_ids = set(behaviors)
    for operation_id, operation in operations.items():
        disposition = operation.get("behaviorDisposition")
        if not isinstance(disposition, dict):
            continue
        disposition_kind = disposition.get("kind")
        behavior_refs = disposition.get("behaviorRefs")
        if not isinstance(behavior_refs, list):
            continue
        for behavior_ref in behavior_refs:
            if behavior_ref not in behavior_ids:
                result.add(f"operations.yaml.operations[{operation_id}].behaviorDisposition.behaviorRefs", f"unknown Behavior reference {behavior_ref!r}")
        if disposition_kind == "DIRECT_BEHAVIOR":
            for behavior_ref in behavior_refs:
                if behavior_ref in behaviors and operation_id not in behaviors[behavior_ref][0]:
                    result.add(f"operations.yaml.operations[{operation_id}].behaviorDisposition", f"DIRECT_BEHAVIOR {behavior_ref!r} does not declare this Operation as a trigger")

    for behavior_id, (trigger_refs, _) in behaviors.items():
        for trigger_ref in trigger_refs:
            operation = operations.get(trigger_ref)
            if operation is None:
                continue
            disposition = operation.get("behaviorDisposition")
            location = f"behavior[{behavior_id}].triggers[{trigger_ref}]"
            if not isinstance(disposition, dict) or disposition.get("kind") not in {"DIRECT_BEHAVIOR", "MERGED_INTO"}:
                result.add(location, "trigger Operation must have DIRECT_BEHAVIOR or MERGED_INTO disposition")
            elif behavior_id not in disposition.get("behaviorRefs", []):
                result.add(location, "trigger Operation disposition does not reference this Behavior")

    operation_behavior_refs: dict[str, set[str]] = defaultdict(set)
    for operation_id, operation in operations.items():
        disposition = operation.get("behaviorDisposition")
        if not isinstance(disposition, dict) or disposition.get("kind") not in {"DIRECT_BEHAVIOR", "MERGED_INTO"}:
            continue
        for behavior_ref in disposition.get("behaviorRefs", []):
            if isinstance(behavior_ref, str) and behavior_ref in behavior_ids:
                operation_behavior_refs[operation_id].add(behavior_ref)

    def omission_map(effect: dict[str, Any], effect_location: str) -> dict[str, set[str]]:
        output: dict[str, set[str]] = {}
        omissions = effect.get("behaviorOmissions")
        if not isinstance(omissions, list):
            return output
        for index, omission in enumerate(omissions):
            if not isinstance(omission, dict):
                continue
            behavior_ref = omission.get("behaviorRef")
            if not isinstance(behavior_ref, str):
                continue
            operation_refs = {
                str(entry) for entry in omission.get("operationRefs", []) if isinstance(entry, str)
            } if isinstance(omission.get("operationRefs"), list) else set()
            if behavior_ref in output:
                result.add(f"{effect_location}.behaviorOmissions[{index}].behaviorRef", f"duplicate omission for Behavior {behavior_ref!r}")
            output[behavior_ref] = operation_refs
        return output

    def relevant_behavior_operations(effect_operation_refs: Any) -> dict[str, set[str]]:
        relevant: dict[str, set[str]] = defaultdict(set)
        if not isinstance(effect_operation_refs, list):
            return relevant
        for operation_ref in effect_operation_refs:
            if not isinstance(operation_ref, str):
                continue
            for behavior_ref in operation_behavior_refs.get(operation_ref, set()):
                relevant[behavior_ref].add(operation_ref)
        return relevant

    for mutation_id, mutation in mutations.items():
        disposition = mutation.get("groundTruthDisposition")
        disposition_kind = disposition.get("kind") if isinstance(disposition, dict) else None
        used = bool(mutation_usage.get(mutation_id))
        if disposition_kind == "INCLUDED" and not used:
            result.add(f"state-mutations.yaml.stateMutations[{mutation_id}]", "INCLUDED mutation is not referenced by any Behavior TRANSITION")
        if disposition_kind == "EXCLUDED" and used:
            result.add(f"state-mutations.yaml.stateMutations[{mutation_id}]", "EXCLUDED mutation is referenced by a Behavior TRANSITION")
        if disposition_kind == "INCLUDED":
            for operation_ref in mutation.get("triggeringOperationRefs", []):
                operation = operations.get(operation_ref) if isinstance(operation_ref, str) else None
                operation_disposition = operation.get("behaviorDisposition") if isinstance(operation, dict) else None
                if not isinstance(operation_disposition, dict) or operation_disposition.get("kind") not in {"DIRECT_BEHAVIOR", "MERGED_INTO"}:
                    result.add(
                        f"state-mutations.yaml.stateMutations[{mutation_id}].triggeringOperationRefs",
                        f"INCLUDED business mutation cannot originate from excluded Operation {operation_ref!r}; adjudicate the complete entrypoint path as a Behavior trigger",
                    )
        mutation_location = f"state-mutations.yaml.stateMutations[{mutation_id}]"
        relevant = relevant_behavior_operations(mutation.get("triggeringOperationRefs"))
        omissions = omission_map(mutation, mutation_location)
        actual_behaviors = mutation_usage.get(mutation_id, set())
        for behavior_ref, operation_refs in relevant.items():
            if behavior_ref in actual_behaviors:
                if behavior_ref in omissions:
                    result.add(f"{mutation_location}.behaviorOmissions", f"Behavior {behavior_ref!r} both uses and omits this Mutation")
            elif behavior_ref not in omissions:
                result.add(
                    f"{mutation_location}.behaviorOmissions",
                    f"Mutation is proven reachable from Behavior {behavior_ref!r} Operations {sorted(operation_refs)} but is neither a TRANSITION nor explicitly omitted",
                )
            elif omissions[behavior_ref] != operation_refs:
                result.add(
                    f"{mutation_location}.behaviorOmissions[{behavior_ref}]",
                    f"operationRefs {sorted(omissions[behavior_ref])} do not equal relevant Behavior trigger Operations {sorted(operation_refs)}",
                )
        for behavior_ref in sorted(set(omissions) - set(relevant)):
            result.add(f"{mutation_location}.behaviorOmissions", f"omits unrelated or unknown Behavior {behavior_ref!r}")

    for interaction_id, interaction in interactions.items():
        usage = interaction.get("usageDisposition")
        if not isinstance(usage, dict):
            continue
        declared = set(usage.get("behaviorRefs", [])) if isinstance(usage.get("behaviorRefs"), list) else set()
        actual = interaction_usage.get(interaction_id, set())
        if usage.get("kind") == "REFERENCED_BY_BEHAVIOR":
            if declared != actual:
                result.add(
                    f"outbound-interactions.yaml.outboundInteractions[{interaction_id}].usageDisposition.behaviorRefs",
                    f"declared refs {sorted(declared)} do not equal actual refs {sorted(actual)}",
                )
        elif actual:
            result.add(f"outbound-interactions.yaml.outboundInteractions[{interaction_id}]", "Interaction is referenced by a Behavior but usageDisposition is not REFERENCED_BY_BEHAVIOR")
        for behavior_ref in declared:
            if behavior_ref not in behavior_ids:
                result.add(f"outbound-interactions.yaml.outboundInteractions[{interaction_id}].usageDisposition.behaviorRefs", f"unknown Behavior reference {behavior_ref!r}")
        interaction_location = f"outbound-interactions.yaml.outboundInteractions[{interaction_id}]"
        relevant = relevant_behavior_operations(interaction.get("callerOperationRefs"))
        omissions = omission_map(interaction, interaction_location)
        for behavior_ref, operation_refs in relevant.items():
            if behavior_ref in actual:
                if behavior_ref in omissions:
                    result.add(f"{interaction_location}.behaviorOmissions", f"Behavior {behavior_ref!r} both uses and omits this Interaction")
            elif behavior_ref not in omissions:
                result.add(
                    f"{interaction_location}.behaviorOmissions",
                    f"Interaction is proven reachable from Behavior {behavior_ref!r} Operations {sorted(operation_refs)} but is neither a Scenario step nor explicitly omitted",
                )
            elif omissions[behavior_ref] != operation_refs:
                result.add(
                    f"{interaction_location}.behaviorOmissions[{behavior_ref}]",
                    f"operationRefs {sorted(omissions[behavior_ref])} do not equal relevant Behavior trigger Operations {sorted(operation_refs)}",
                )
        for behavior_ref in sorted(set(omissions) - set(relevant)):
            result.add(f"{interaction_location}.behaviorOmissions", f"omits unrelated or unknown Behavior {behavior_ref!r}")

    if census_operation_ids is not None:
        annotation_ids = set(operations)
        missing = sorted(census_operation_ids - annotation_ids)
        extra = sorted(annotation_ids - census_operation_ids)
        if missing:
            result.add("operations.yaml", f"missing Operation census ids: {missing}")
        if extra:
            result.add("operations.yaml", f"contains ids absent from Operation census: {extra}")

    referenced_mutation_census_ids = {
        str(census_ref)
        for mutation in mutations.values()
        for census_ref in (mutation.get("censusRefs") if isinstance(mutation.get("censusRefs"), list) else [])
    }
    referenced_interaction_census_ids = {
        str(census_ref)
        for interaction in interactions.values()
        for census_ref in (interaction.get("censusRefs") if isinstance(interaction.get("censusRefs"), list) else [])
    }
    if census_state_mutation_ids is not None:
        missing = sorted(census_state_mutation_ids - referenced_mutation_census_ids)
        if missing:
            preview = missing[:20]
            suffix = "..." if len(missing) > len(preview) else ""
            result.add(
                "state-mutations.yaml",
                f"{len(missing)} State Mutation census candidates are not adjudicated through censusRefs: {preview}{suffix}",
            )
    if census_outbound_interaction_ids is not None:
        missing = sorted(census_outbound_interaction_ids - referenced_interaction_census_ids)
        if missing:
            preview = missing[:20]
            suffix = "..." if len(missing) > len(preview) else ""
            result.add(
                "outbound-interactions.yaml",
                f"{len(missing)} Outbound Interaction census candidates are not adjudicated through censusRefs: {preview}{suffix}",
            )

    result.counts = {
        "operations": len(operations),
        "operationClassifications": dict(sorted(Counter(item.get("classification") for item in operations.values()).items(), key=lambda pair: str(pair[0]))),
        "operationDispositions": dict(sorted(Counter((item.get("behaviorDisposition") or {}).get("kind") for item in operations.values()).items(), key=lambda pair: str(pair[0]))),
        "stateMutations": len(mutations),
        "stateMutationCensusCandidates": len(census_state_mutation_ids) if census_state_mutation_ids is not None else None,
        "stateMutationCensusCovered": len(referenced_mutation_census_ids & census_state_mutation_ids) if census_state_mutation_ids is not None else None,
        "mutationDispositions": dict(sorted(Counter((item.get("groundTruthDisposition") or {}).get("kind") for item in mutations.values()).items(), key=lambda pair: str(pair[0]))),
        "outboundInteractions": len(interactions),
        "outboundInteractionCensusCandidates": len(census_outbound_interaction_ids) if census_outbound_interaction_ids is not None else None,
        "outboundInteractionCensusCovered": len(referenced_interaction_census_ids & census_outbound_interaction_ids) if census_outbound_interaction_ids is not None else None,
        "interactionUsageDispositions": dict(sorted(Counter((item.get("usageDisposition") or {}).get("kind") for item in interactions.values()).items(), key=lambda pair: str(pair[0]))),
        "behaviors": len(behaviors),
        "logicalScenarios": total_logical_scenarios,
        "expandedScenarios": total_expanded_scenarios,
        "scenarios": sum(scenario_counts.values()),
        "scenarioKinds": dict(sorted(scenario_counts.items())),
        "transitions": total_transitions,
        "errors": len(result.errors),
        "warnings": len(result.warnings),
    }
    return result


def load_yaml(path: Path, result: ValidationResult) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - report YAML and IO failures uniformly
        result.add(str(path), f"cannot parse YAML: {exc}")
        return {}


def load_census_ids(path: Path, root_field: str, result: ValidationResult) -> set[str]:
    document = load_yaml(path, result)
    items = document.get(root_field) if isinstance(document, dict) else None
    if not isinstance(items, list):
        result.add(str(path), f"census must contain a {root_field} list")
        return set()
    ids: set[str] = set()
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item.get("id").strip():
            result.add(f"{path}.{root_field}[{index}]", "must contain a non-empty id")
            continue
        item_id = item["id"].strip()
        if item_id in ids:
            result.add(f"{path}.{root_field}[{index}].id", f"duplicate census id {item_id!r}")
        ids.add(item_id)
    return ids


def load_census_candidates(path: Path, root_field: str, result: ValidationResult) -> dict[str, dict[str, Any]]:
    document = load_yaml(path, result)
    items = document.get(root_field) if isinstance(document, dict) else None
    if not isinstance(items, list):
        result.add(str(path), f"census must contain a {root_field} list")
        return {}
    output: dict[str, dict[str, Any]] = {}
    for index, item in enumerate(items):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"].strip():
            result.add(f"{path}.{root_field}[{index}]", "must contain a non-empty id")
            continue
        if item["id"] in output:
            result.add(f"{path}.{root_field}[{index}].id", f"duplicate census id {item['id']!r}")
        output[item["id"]] = item
    return output


def census_candidate_keys(candidate: dict[str, Any], model: Any) -> set[tuple[str, str, int]]:
    path = candidate.get("evidencePath")
    symbol = candidate.get("symbol")
    if not isinstance(path, str) or not isinstance(symbol, str):
        return set()
    return {declaration.key for declaration in model.declarations_for_evidence(f"{path}#{symbol}")}


def validate_census_semantics(
    operations: dict[str, dict[str, Any]],
    mutations: dict[str, dict[str, Any]],
    interactions: dict[str, dict[str, Any]],
    mutation_candidates: dict[str, dict[str, Any]] | None,
    interaction_candidates: dict[str, dict[str, Any]] | None,
    result: ValidationResult,
    project_root: Path | None,
) -> None:
    if interaction_candidates is not None:
        candidate_owners: dict[str, set[str]] = defaultdict(set)
        for interaction_id, interaction in interactions.items():
            for census_ref in interaction.get("censusRefs", []) if isinstance(interaction.get("censusRefs"), list) else []:
                if isinstance(census_ref, str):
                    candidate_owners[census_ref].add(interaction_id)
        for census_ref, owners in candidate_owners.items():
            if len(owners) > 1:
                result.add("outbound-interactions.yaml", f"census candidate {census_ref!r} is duplicated across Interactions {sorted(owners)}")

        groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for candidate in interaction_candidates.values():
            key = candidate.get("semanticBoundaryKey")
            if isinstance(key, str) and key:
                groups[key].append(candidate)
        for key, candidates in groups.items():
            kinds = {candidate.get("candidateKind") for candidate in candidates}
            if "LOCAL_CLIENT_CALL" not in kinds or not kinds.intersection({"DIRECT_REMOTE_CALL", "MESSAGE_PUBLISH", "IN_PROCESS_EVENT"}):
                continue
            refs = {candidate["id"] for candidate in candidates}
            owners = set().union(*(candidate_owners.get(ref, set()) for ref in refs))
            if len(owners) != 1 or any(not candidate_owners.get(ref) for ref in refs):
                result.add(
                    "outbound-interactions.yaml",
                    f"wrapper and transport candidates in semantic boundary {key!r} must converge into exactly one Interaction; refs={sorted(refs)} owners={sorted(owners)}",
                )

        identities: dict[tuple[str, str, str], list[str]] = defaultdict(list)
        for interaction_id, interaction in interactions.items():
            usage = interaction.get("usageDisposition")
            if isinstance(usage, dict) and usage.get("kind") == "EXCLUDED":
                continue
            identity = (
                str(interaction.get("targetServiceRef", "")).strip().lower(),
                str(interaction.get("transport", "")).strip().lower(),
                str(interaction.get("operation", "")).strip().lower(),
            )
            identities[identity].append(interaction_id)
        for identity, interaction_ids in identities.items():
            if all(identity) and len(interaction_ids) > 1:
                result.add("outbound-interactions.yaml", f"duplicate semantic Interaction identity {identity}: {sorted(interaction_ids)}")

    if project_root is None or mutation_candidates is None or interaction_candidates is None:
        return
    model = source_model(str(project_root.resolve()))
    mutation_keys = {candidate_id: census_candidate_keys(candidate, model) for candidate_id, candidate in mutation_candidates.items()}
    interaction_keys = {candidate_id: census_candidate_keys(candidate, model) for candidate_id, candidate in interaction_candidates.items()}
    mutation_owner: dict[str, dict[str, Any]] = {}
    for mutation in mutations.values():
        for census_ref in mutation.get("censusRefs", []) if isinstance(mutation.get("censusRefs"), list) else []:
            if isinstance(census_ref, str):
                mutation_owner[census_ref] = mutation

    for operation_id, operation in operations.items():
        disposition = operation.get("behaviorDisposition")
        if not isinstance(disposition, dict) or disposition.get("kind") != "EXCLUDED":
            continue
        if disposition.get("reasonCode") in {"PURE_READ", "TECHNICAL_ONLY", "ROLLED_BACK_BEFORE_OBSERVABLE_COMMIT"}:
            continue
        reachable = model.reachable_keys(operation.get("sourceEvidence", []))
        reached_mutations = [
            candidate_id
            for candidate_id, keys in mutation_keys.items()
            if keys & reachable
            and mutation_candidates[candidate_id].get("candidateKind")
            in {"REPOSITORY_WRITE", "PERSISTENT_TASK_WRITE", "IMPLICIT_RECEIVER_STATE_ASSIGNMENT", "PERSISTENT_COLLECTION_MUTATION"}
        ]
        reached_interactions = [
            candidate_id
            for candidate_id, keys in interaction_keys.items()
            if keys & reachable
            and interaction_candidates[candidate_id].get("candidateKind")
            in {"DIRECT_REMOTE_CALL", "MESSAGE_PUBLISH", "PERSISTENT_TASK", "IN_PROCESS_EVENT"}
        ]
        if reached_mutations:
            lifecycle_refs = [
                candidate_id
                for candidate_id in reached_mutations
                if str(mutation_candidates[candidate_id].get("operation", "")).lower()
                in {"save", "saveall", "saveandflush", "persist", "insert", "delete", "deletebyid", "remove"}
            ]
            excluded_refs = [
                candidate_id
                for candidate_id in reached_mutations
                if (mutation_owner.get(candidate_id, {}).get("groundTruthDisposition") or {}).get("kind") == "EXCLUDED"
            ]
            if lifecycle_refs or excluded_refs:
                result.add(
                    f"operations.yaml.operations[{operation_id}].behaviorDisposition",
                    f"excluded Operation reaches persistent mutation candidates {sorted(set(lifecycle_refs + excluded_refs))[:8]}; lifecycle writes and dirty checking require source-backed Behavior adjudication",
                )
        if reached_interactions:
            result.add(
                f"operations.yaml.operations[{operation_id}].behaviorDisposition",
                f"excluded Operation reaches cross-service/task boundary candidates {sorted(reached_interactions)[:8]}; model a CROSS_SERVICE Behavior or prove the boundary is non-business/rolled back",
            )


def load_annotation_directory(annotation_dir: Path, allow_unresolved: bool) -> ValidationResult:
    result = ValidationResult()
    if not annotation_dir.is_dir():
        result.add(str(annotation_dir), "annotation directory does not exist")
        return result
    required_files = {
        "operations": annotation_dir / "operations.yaml",
        "mutations": annotation_dir / "state-mutations.yaml",
        "interactions": annotation_dir / "outbound-interactions.yaml",
    }
    for path in required_files.values():
        if not path.is_file():
            result.add(str(path), "required annotation file is missing")
    behaviors_dir = annotation_dir / "behaviors"
    if not behaviors_dir.is_dir():
        result.add(str(behaviors_dir), "required behaviors directory is missing")
    if result.errors:
        return result

    operations_document = load_yaml(required_files["operations"], result)
    mutations_document = load_yaml(required_files["mutations"], result)
    interactions_document = load_yaml(required_files["interactions"], result)
    behavior_paths = sorted(behaviors_dir.glob("*.yaml")) + sorted(behaviors_dir.glob("*.yml"))
    if not behavior_paths:
        result.add(str(behaviors_dir), "must contain at least one Behavior YAML file")
    behavior_documents = [(str(path), load_yaml(path, result)) for path in behavior_paths]
    if result.errors:
        return result

    project_root = find_project_root(annotation_dir)
    if project_root is None:
        result.add(str(annotation_dir), "cannot locate project root containing src/ and ground-truth/")
        return result
    census_root = annotation_dir.parent.parent / "census"
    census_paths = {
        "operations": (census_root / "operations.yaml", "operations"),
        "stateMutations": (census_root / "state-mutations.yaml", "stateMutationCandidates"),
        "outboundInteractions": (census_root / "outbound-interactions.yaml", "outboundInteractionCandidates"),
    }
    census_sets: dict[str, set[str]] = {}
    census_candidates: dict[str, dict[str, dict[str, Any]]] = {}
    for census_name, (census_path, root_field) in census_paths.items():
        if not census_path.is_file():
            result.add(str(census_path), f"{census_name} census is required for closure validation")
            continue
        loaded_candidates = load_census_candidates(census_path, root_field, result)
        census_candidates[census_name] = loaded_candidates
        census_sets[census_name] = set(loaded_candidates)
    if result.errors:
        return result
    return validate_annotation_documents(
        operations_document,
        mutations_document,
        interactions_document,
        behavior_documents,
        project_root=project_root,
        census_operation_ids=census_sets.get("operations"),
        census_state_mutation_ids=census_sets.get("stateMutations"),
        census_outbound_interaction_ids=census_sets.get("outboundInteractions"),
        census_state_mutation_candidates=census_candidates.get("stateMutations"),
        census_outbound_interaction_candidates=census_candidates.get("outboundInteractions"),
        allow_unresolved=allow_unresolved,
    )


def validation_failed(result: ValidationResult, fail_on_warnings: bool = False) -> bool:
    return bool(result.errors or (fail_on_warnings and result.warnings))


def write_reports(annotation_dir: Path, result: ValidationResult, fail_on_warnings: bool = False) -> None:
    failed = validation_failed(result, fail_on_warnings)
    coverage = {
        "schemaVersion": SCHEMA_VERSION,
        "generatedBy": "ground-truth/tools/validate_ground_truth.py",
        "validationStatus": "FAILED" if failed else "PASSED",
        "counts": result.counts,
        "errors": result.errors,
        "warnings": result.warnings,
    }
    (annotation_dir / "coverage-assessment.yaml").write_text(
        yaml.safe_dump(coverage, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    lines = [
        "# Ground Truth validation report",
        "",
        f"Status: `{'FAILED' if failed else 'PASSED'}`",
        "",
        "## Computed counts",
        "",
        "```yaml",
        yaml.safe_dump(result.counts, allow_unicode=True, sort_keys=False).rstrip(),
        "```",
        "",
        "## Errors",
        "",
    ]
    if result.errors:
        lines.extend(f"- {error}" for error in result.errors)
    else:
        lines.append("- None")
    lines.extend(["", "## Warnings", ""])
    if result.warnings:
        lines.extend(f"- {warning}" for warning in result.warnings)
    else:
        lines.append("- None")
    lines.append("")
    (annotation_dir / "validation-report.md").write_text("\n".join(lines), encoding="utf-8")


def valid_fixture() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], list[tuple[str, Any]]]:
    behavior_id = "gt.example.complete-work"
    operations = {
        "schemaVersion": SCHEMA_VERSION,
        "projectRef": "example",
        "annotationStatus": "IN_PROGRESS",
        "operations": [
            {
                "id": "op.example.complete",
                "kind": "HTTP",
                "classification": "BEHAVIOR_TRIGGER",
                "classificationReason": "The entry completes a source-proven business state change.",
                "businessStateChange": True,
                "behaviorDisposition": {"kind": "DIRECT_BEHAVIOR", "behaviorRefs": [behavior_id], "reason": "Direct trigger."},
                "sourceEvidence": ["src/main/Example.kt#complete"],
                "reviewStatus": "UNREVIEWED",
            },
            {
                "id": "op.example.read",
                "kind": "HTTP",
                "classification": "PURE_READ",
                "classificationReason": "The entry reads and returns without a business mutation.",
                "businessStateChange": False,
                "behaviorDisposition": {
                    "kind": "NOT_APPLICABLE",
                    "behaviorRefs": [],
                    "reasonCode": "PURE_READ",
                    "sourceFacts": ["The read method returns data without saving a business aggregate."],
                    "reason": "The source path is read-only and does not persist business state.",
                },
                "sourceEvidence": ["src/main/Example.kt#read"],
                "reviewStatus": "UNREVIEWED",
            },
            {
                "id": "op.example.remote-only",
                "kind": "SCHEDULED_TASK",
                "classification": "SUPPORTING_OPERATION",
                "classificationReason": "The entry delegates one command to a remote authority and performs no local business write.",
                "businessStateChange": False,
                "behaviorDisposition": {
                    "kind": "EXCLUDED",
                    "behaviorRefs": [],
                    "reasonCode": "REMOTE_ONLY_NO_LOCAL_TRANSITION",
                    "sourceFacts": ["The entry invokes RemoteClient.send and only propagates its acknowledgement."],
                    "reason": "The complete local path has a remote acknowledgement but no persisted local Aggregate change.",
                    "preStateAnalysis": "The path reads request data and no local Aggregate state.",
                    "postStateAnalysis": "The path returns the remote acknowledgement without a local persistence call.",
                    "exclusionPaths": [
                        {
                            "id": "send-remote-command",
                            "sourceCondition": {
                                "kind": "UNCONDITIONAL",
                                "expression": "remoteClient.send(request)",
                                "sourceLocation": "src/main/Example.kt:14",
                            },
                            "callPath": ["src/main/Example.kt#remoteOnly", "src/main/Example.kt#send"],
                            "terminalEffect": {
                                "kind": "REMOTE_ONLY",
                                "evidence": ["src/main/Example.kt#send"],
                                "description": "The caller receives the remote acknowledgement and does not persist local business state.",
                            },
                        }
                    ],
                },
                "sourceEvidence": ["src/main/Example.kt#remoteOnly"],
                "reviewStatus": "UNREVIEWED",
            },
        ],
    }
    mutations = {
        "schemaVersion": SCHEMA_VERSION,
        "projectRef": "example",
        "annotationStatus": "IN_PROGRESS",
        "stateMutations": [
            {
                "id": "sm-complete",
                "aggregateRef": "Treatment",
                "instanceRef": "currentTreatment",
                "stateDimension": "status",
                "stateBefore": "IN_PROGRESS",
                "stateAfter": "DONE",
                "triggeringOperationRefs": ["op.example.complete"],
                "reachabilityDisposition": "PROVEN",
                "operationReachability": [
                    {
                        "operationRef": "op.example.complete",
                        "callPath": ["src/main/Example.kt#complete"],
                    }
                ],
                "censusRefs": ["smc.complete"],
                "sourceEvidence": ["src/main/Example.kt#complete"],
                "preStateProof": {
                    "kind": "GUARD",
                    "expression": "status == IN_PROGRESS",
                    "sourceLocation": "src/main/Example.kt:4",
                    "evidence": ["src/main/Example.kt#complete"],
                    "coveredStates": ["IN_PROGRESS"],
                },
                "postStateProof": {
                    "expression": "status = DONE",
                    "sourceLocation": "src/main/Example.kt:5",
                    "evidence": ["src/main/Example.kt#complete"],
                    "provesState": "DONE",
                },
                "groundTruthDisposition": {"kind": "INCLUDED", "reason": "Concrete persistent status change."},
                "behaviorOmissions": [],
                "reviewStatus": "UNREVIEWED",
            }
        ],
    }
    interactions = {
        "schemaVersion": SCHEMA_VERSION,
        "projectRef": "example",
        "annotationStatus": "IN_PROGRESS",
        "outboundInteractions": [
            {
                "id": "oi-notify",
                "callerServiceRef": "example",
                "callerComponentRef": "CompletionService",
                "localClientComponentRef": "CompletionEventProducer",
                "callerOperationRefs": ["op.example.complete"],
                "callerReachabilityDisposition": "PROVEN",
                "callerReachability": [
                    {
                        "operationRef": "op.example.complete",
                        "callPath": ["src/main/Example.kt#complete", "src/main/Example.kt#publish"],
                    }
                ],
                "targetServiceRef": "notification-service",
                "transport": "KAFKA",
                "operation": "publishCompletion",
                "correlationDisposition": "BOUND",
                "correlationBindings": [
                    {
                        "localField": "status",
                        "targetField": "status",
                        "semanticKey": "treatmentStatus",
                        "evidence": ["src/main/Example.kt#complete"],
                    }
                ],
                "targetIdentityEvidence": ["src/main/Example.kt#publish"],
                "locallyObservableResult": {
                    "success": "The completion publisher returns its publish acknowledgement.",
                    "failure": "The completion publisher throws the publish exception to complete().",
                    "successEvidence": ["src/main/Example.kt#publish"],
                    "failureEvidence": ["src/main/Example.kt#publish"],
                },
                "remoteAuthorityTreatment": "LOCAL_OBSERVATION_ONLY",
                "usageDisposition": {"kind": "REFERENCED_BY_BEHAVIOR", "behaviorRefs": [behavior_id], "reason": "Completion publishes the event."},
                "censusRefs": ["oic.notify"],
                "sourceEvidence": ["src/main/Example.kt#publish"],
                "behaviorOmissions": [],
                "reviewStatus": "UNREVIEWED",
            }
        ],
    }
    behavior = {
        "schemaVersion": SCHEMA_VERSION,
        "projectRef": "example",
        "annotationStatus": "IN_PROGRESS",
        "behavior": {
            "id": behavior_id,
            "projectRef": "example",
            "name": "Complete work",
            "goal": "Complete a treatment and publish the observable completion event.",
            "triggers": [
                {
                    "operationRef": "op.example.complete",
                    "role": "PRIMARY",
                    "evidence": ["src/main/Example.kt#complete"],
                }
            ],
            "scenarios": [
                {
                    "id": "main",
                    "kind": "MAIN",
                    "stateBindings": {"treatment": {"aggregateRef": "Treatment", "instanceRef": "currentTreatment", "stateDimension": "status"}},
                    "initialState": {"treatment": "IN_PROGRESS"},
                    "steps": [
                        {"id": "complete", "kind": "TRANSITION", "stateRef": "treatment", "stateMutationRef": "sm-complete", "from": "IN_PROGRESS", "to": "DONE", "evidence": ["src/main/Example.kt#complete"]},
                        {"id": "publish", "kind": "PUBLISH_EVENT", "interactionRef": "oi-notify", "evidence": ["src/main/Example.kt#publish"]},
                    ],
                    "finalState": {"treatment": "DONE"},
                    "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": ["src/main/Example.kt#complete"]},
                    "evidence": ["src/main/Example.kt#complete"],
                },
                {
                    "id": "already-closed",
                    "kind": "FAILURE",
                    "stateBindings": {"treatment": {"aggregateRef": "Treatment", "instanceRef": "currentTreatment", "stateDimension": "status"}},
                    "initialState": {"treatment": "CLOSED"},
                    "steps": [{"id": "reject", "kind": "VALIDATE", "evidence": ["src/main/Example.kt#validate"]}],
                    "finalState": {"treatment": "CLOSED"},
                    "outcome": {"kind": "BUSINESS_FAILURE", "commitDisposition": "NO_CHANGE", "evidence": ["src/main/Example.kt#validate"]},
                    "evidence": ["src/main/Example.kt#validate"],
                },
                {
                    "id": "already-done",
                    "kind": "ALTERNATIVE",
                    "stateBindings": {"treatment": {"aggregateRef": "Treatment", "instanceRef": "currentTreatment", "stateDimension": "status"}},
                    "initialState": {"treatment": "DONE"},
                    "steps": [{"id": "return-existing", "kind": "RETURN", "evidence": ["src/main/Example.kt#complete"]}],
                    "finalState": {"treatment": "DONE"},
                    "outcome": {"kind": "SUCCESS", "commitDisposition": "NO_CHANGE", "evidence": ["src/main/Example.kt#complete"]},
                    "evidence": ["src/main/Example.kt#complete"],
                },
            ],
            "branchCoverage": [
                {
                    "id": "work-in-progress",
                    "condition": "status == IN_PROGRESS",
                    "sourceCondition": {"kind": "PREDICATE", "expression": "status == IN_PROGRESS", "sourceLocation": "src/main/Example.kt:4"},
                    "expectedInitialState": {"treatment": "IN_PROGRESS"},
                    "effectRefs": {"stateMutationRefs": ["sm-complete"], "interactionRefs": ["oi-notify"]},
                    "disposition": "SCENARIO",
                    "scenarioRefs": ["main"],
                    "evidence": ["src/main/Example.kt#complete"],
                },
                {
                    "id": "work-closed",
                    "condition": "status == CLOSED",
                    "sourceCondition": {"kind": "PREDICATE", "expression": "status == CLOSED", "sourceLocation": "src/main/Example.kt:8"},
                    "expectedInitialState": {"treatment": "CLOSED"},
                    "effectRefs": {"stateMutationRefs": [], "interactionRefs": []},
                    "disposition": "SCENARIO",
                    "scenarioRefs": ["already-closed"],
                    "evidence": ["src/main/Example.kt#validate"],
                },
                {
                    "id": "work-already-done",
                    "condition": "status == DONE",
                    "sourceCondition": {"kind": "PREDICATE", "expression": "status == DONE", "sourceLocation": "src/main/Example.kt:9"},
                    "expectedInitialState": {"treatment": "DONE"},
                    "effectRefs": {"stateMutationRefs": [], "interactionRefs": []},
                    "disposition": "SCENARIO",
                    "scenarioRefs": ["already-done"],
                    "evidence": ["src/main/Example.kt#complete"],
                },
            ],
            "evidence": ["src/main/Example.kt#complete"],
            "review": {"status": "UNREVIEWED", "contaminationStatus": "CLEAN"},
        },
    }
    return operations, mutations, interactions, [("behavior.yaml", behavior)]


def run_self_test() -> int:
    operations, mutations, interactions, behaviors = valid_fixture()
    test_project_root = Path(__file__).resolve().parent / "test-project"
    valid = validate_annotation_documents(
        operations,
        mutations,
        interactions,
        behaviors,
        census_state_mutation_ids={"smc.complete"},
        census_outbound_interaction_ids={"oic.notify"},
    )
    source_anchored_valid = validate_annotation_documents(
        operations,
        mutations,
        interactions,
        behaviors,
        project_root=test_project_root,
    )

    template_behaviors = copy.deepcopy(behaviors)
    template_behavior = template_behaviors[0][1]["behavior"]
    template_behavior["scenarioTemplates"] = [
        {
            "id": "return-existing-variants",
            "cases": [
                {"caseId": "done", "status": "DONE"},
                {"caseId": "archived", "status": "ARCHIVED"},
            ],
            "scenario": {
                "id": "return-{status}",
                "kind": "ALTERNATIVE",
                "stateBindings": {
                    "treatment": {
                        "aggregateRef": "Treatment",
                        "instanceRef": "currentTreatment",
                        "stateDimension": "status",
                    }
                },
                "initialState": {"treatment": "{status}"},
                "steps": [{"id": "return-existing", "kind": "RETURN", "evidence": ["src/main/Example.kt#complete"]}],
                "finalState": {"treatment": "{status}"},
                "outcome": {"kind": "SUCCESS", "commitDisposition": "NO_CHANGE", "evidence": ["src/main/Example.kt#complete"]},
                "evidence": ["src/main/Example.kt#complete"],
            },
        }
    ]
    template_behavior["branchCoverage"].append(
        {
            "id": "other-existing-statuses",
            "condition": "status is one of the enumerated existing states",
            "sourceCondition": {"kind": "PREDICATE", "expression": "status in existingTerminalStates", "sourceLocation": "src/main/Example.kt:10"},
            "expectedInitialState": {"treatment": ["DONE", "ARCHIVED"]},
            "effectRefs": {"stateMutationRefs": [], "interactionRefs": []},
            "disposition": "SCENARIO",
            "scenarioRefs": ["return-existing-variants"],
            "evidence": ["src/main/Example.kt#complete"],
        }
    )
    template_valid = validate_annotation_documents(operations, mutations, interactions, template_behaviors)

    missing_census = validate_annotation_documents(
        operations,
        mutations,
        interactions,
        behaviors,
        census_state_mutation_ids={"smc.complete", "smc.uncovered"},
        census_outbound_interaction_ids={"oic.notify", "oic.uncovered"},
    )

    discontinuous_behaviors = copy.deepcopy(behaviors)
    discontinuous_behaviors[0][1]["behavior"]["scenarios"][0]["steps"][0]["from"] = "OTHER"
    discontinuous = validate_annotation_documents(operations, mutations, interactions, discontinuous_behaviors)

    missing_operation_mutations = copy.deepcopy(mutations)
    missing_operation_mutations["stateMutations"][0]["triggeringOperationRefs"] = ["op.missing"]
    missing_operation = validate_annotation_documents(operations, missing_operation_mutations, interactions, behaviors)

    invalid_failure_behaviors = copy.deepcopy(behaviors)
    invalid_failure_behaviors[0][1]["behavior"]["scenarios"][1]["kind"] = "ALTERNATIVE"
    invalid_failure = validate_annotation_documents(operations, mutations, interactions, invalid_failure_behaviors)

    invalid_success_behaviors = copy.deepcopy(behaviors)
    invalid_success_behaviors[0][1]["behavior"]["scenarios"][2]["steps"][0]["kind"] = "ACTION"
    invalid_success = validate_annotation_documents(operations, mutations, interactions, invalid_success_behaviors)

    missing_interaction_behaviors = copy.deepcopy(behaviors)
    missing_interaction_behaviors[0][1]["behavior"]["scenarios"][0]["steps"][1]["interactionRef"] = "oi-missing"
    missing_interaction = validate_annotation_documents(operations, mutations, interactions, missing_interaction_behaviors)

    mismatched_interaction_evidence_behaviors = copy.deepcopy(behaviors)
    mismatched_interaction_evidence_behaviors[0][1]["behavior"]["scenarios"][0]["steps"][1]["evidence"] = [
        "src/main/Example.kt#complete"
    ]
    mismatched_interaction_evidence = validate_annotation_documents(
        operations,
        mutations,
        interactions,
        mismatched_interaction_evidence_behaviors,
    )

    merged_branch_behaviors = copy.deepcopy(behaviors)
    merged_branch_behaviors[0][1]["behavior"]["branchCoverage"][1]["sourceCondition"]["expression"] = (
        "status == CLOSED || noApprovalRecord"
    )
    merged_branch = validate_annotation_documents(operations, mutations, interactions, merged_branch_behaviors)

    composite_branch_behaviors = copy.deepcopy(behaviors)
    composite_branch_behaviors[0][1]["behavior"]["branchCoverage"][1]["sourceCondition"]["expression"] = (
        "status == CLOSED || approval == null"
    )
    composite_branch = validate_annotation_documents(
        operations,
        mutations,
        interactions,
        composite_branch_behaviors,
        project_root=test_project_root,
    )

    placeholder_branch_behaviors = copy.deepcopy(behaviors)
    placeholder_branch_behaviors[0][1]["behavior"]["branchCoverage"][0]["sourceCondition"]["expression"] = (
        "scenario arm main"
    )
    placeholder_branch = validate_annotation_documents(operations, mutations, interactions, placeholder_branch_behaviors)

    mismatched_effect_behaviors = copy.deepcopy(behaviors)
    mismatched_effect_behaviors[0][1]["behavior"]["branchCoverage"][0]["effectRefs"] = {
        "stateMutationRefs": [],
        "interactionRefs": [],
    }
    mismatched_effect = validate_annotation_documents(operations, mutations, interactions, mismatched_effect_behaviors)

    mismatched_caller_reachability_interactions = copy.deepcopy(interactions)
    mismatched_caller_reachability_interactions["outboundInteractions"][0]["callerReachability"][0]["operationRef"] = (
        "op.example.read"
    )
    mismatched_caller_reachability = validate_annotation_documents(
        operations,
        mutations,
        mismatched_caller_reachability_interactions,
        behaviors,
    )

    inconsistent_read_operations = copy.deepcopy(operations)
    inconsistent_read_operations["operations"][1]["classification"] = "SUPPORTING_OPERATION"
    inconsistent_read = validate_annotation_documents(inconsistent_read_operations, mutations, interactions, behaviors)

    contaminated_behaviors = copy.deepcopy(behaviors)
    contaminated_behaviors[0][1]["behavior"]["evidence"] = ["/.codex/skills/extractor/example.yaml#example"]
    contaminated = validate_annotation_documents(operations, mutations, interactions, contaminated_behaviors)

    generic_operations = copy.deepcopy(operations)
    generic_operations["operations"][1]["behaviorDisposition"]["reason"] = (
        "The operation performs request-dependent writes, remote effects, task orchestration, or a wider branch-dependent flow."
    )
    generic_reason = validate_annotation_documents(generic_operations, mutations, interactions, behaviors)

    similar_operations = copy.deepcopy(operations)
    base_read = similar_operations["operations"][1]
    base_read["behaviorDisposition"]["reason"] += " Source marker `BaseRecord`."
    for suffix, entity in (("two", "CaseRecord"), ("three", "TaskRecord")):
        duplicate = copy.deepcopy(base_read)
        duplicate["id"] = f"op.example.read-{suffix}"
        duplicate["behaviorDisposition"]["reason"] = duplicate["behaviorDisposition"]["reason"].replace(
            "BaseRecord", entity
        )
        similar_operations["operations"].append(duplicate)
    similar_adjudication = validate_annotation_documents(similar_operations, mutations, interactions, behaviors)

    non_atomic_interactions = copy.deepcopy(interactions)
    non_atomic_interactions["outboundInteractions"][0]["operation"] = "publish or retry completion"
    non_atomic = validate_annotation_documents(operations, mutations, non_atomic_interactions, behaviors)

    synthetic_interactions = copy.deepcopy(interactions)
    synthetic_interaction = synthetic_interactions["outboundInteractions"][0]
    synthetic_interaction["id"] = "oi-001"
    synthetic_interaction["localClientComponentRef"] = "this"
    synthetic_interaction["targetServiceRef"] = "this-remote-authority"
    synthetic_interaction["locallyObservableResult"]["success"] = "Returns normally to the local caller."
    synthetic_interaction["locallyObservableResult"]["failure"] = "Propagates or handles a call failure locally."
    synthetic_identity = validate_annotation_documents(operations, mutations, synthetic_interactions, behaviors)

    generic_rest_interactions = copy.deepcopy(interactions)
    generic_rest_interactions["outboundInteractions"][0]["transport"] = "REST"
    generic_rest_interactions["outboundInteractions"][0]["operation"] = "postForEntity"
    generic_rest = validate_annotation_documents(operations, mutations, generic_rest_interactions, behaviors)

    missing_correlation_proof_interactions = copy.deepcopy(interactions)
    missing_correlation = missing_correlation_proof_interactions["outboundInteractions"][0]
    missing_correlation["correlationDisposition"] = "NO_EXPLICIT_BINDING"
    missing_correlation["correlationBindings"] = []
    missing_correlation_proof = validate_annotation_documents(
        operations,
        mutations,
        missing_correlation_proof_interactions,
        behaviors,
    )

    generic_task_interactions = copy.deepcopy(interactions)
    generic_task = generic_task_interactions["outboundInteractions"][0]
    generic_task["transport"] = "PERSISTENT_TASK"
    generic_task["operation"] = "save"
    generic_persistent_task = validate_annotation_documents(operations, mutations, generic_task_interactions, behaviors)

    self_verified_behaviors = copy.deepcopy(behaviors)
    self_verified_behaviors[0][1]["behavior"]["review"]["status"] = "VERIFIED"
    self_verified = validate_annotation_documents(operations, mutations, interactions, self_verified_behaviors)

    omitted_interactions = copy.deepcopy(interactions)
    omitted_interaction = omitted_interactions["outboundInteractions"][0]
    omitted_interaction["usageDisposition"] = {
        "kind": "SUPPORTING_ONLY",
        "behaviorRefs": [],
        "reason": "The effect is not represented by a Scenario step.",
    }
    omitted_behaviors = copy.deepcopy(behaviors)
    omitted_behaviors[0][1]["behavior"]["scenarios"][0]["steps"] = [
        omitted_behaviors[0][1]["behavior"]["scenarios"][0]["steps"][0]
    ]
    omitted_behaviors[0][1]["behavior"]["branchCoverage"][0]["effectRefs"]["interactionRefs"] = []
    unadjudicated_behavior_omission = validate_annotation_documents(
        operations,
        mutations,
        omitted_interactions,
        omitted_behaviors,
    )

    omitted_with_proof_interactions = copy.deepcopy(omitted_interactions)
    omitted_with_proof_interactions["outboundInteractions"][0]["behaviorOmissions"] = [
        {
            "behaviorRef": "gt.example.complete-work",
            "operationRefs": ["op.example.complete"],
            "reasonCode": "OUTSIDE_BEHAVIOR_BOUNDARY",
            "sourceFacts": ["The publish call is reachable after the local completion transition."],
            "reason": "The selected Behavior boundary intentionally ends at the local aggregate commit.",
            "evidence": ["src/main/Example.kt#publish"],
        }
    ]
    adjudicated_behavior_omission = validate_annotation_documents(
        operations,
        mutations,
        omitted_with_proof_interactions,
        omitted_behaviors,
    )

    prose_pre_state_mutations = copy.deepcopy(mutations)
    prose_pre_state_mutations["stateMutations"][0]["preStateProof"] = "The status is IN_PROGRESS before completion."
    prose_pre_state = validate_annotation_documents(operations, prose_pre_state_mutations, interactions, behaviors)

    committed_failure_behaviors = copy.deepcopy(behaviors)
    committed_failure_scenario = committed_failure_behaviors[0][1]["behavior"]["scenarios"][0]
    committed_failure_scenario["kind"] = "FAILURE"
    committed_failure_scenario["outcome"] = {
        "kind": "BUSINESS_FAILURE",
        "commitDisposition": "COMMITTED",
        "evidence": ["src/main/Example.kt#complete"],
    }
    committed_business_failure = validate_annotation_documents(
        operations,
        mutations,
        interactions,
        committed_failure_behaviors,
    )

    wrong_edge_interactions = copy.deepcopy(interactions)
    wrong_edge_interactions["outboundInteractions"][0]["callerReachability"][0]["callPath"] = [
        "src/main/Example.kt#complete",
        "src/main/Example.kt#send",
        "src/main/Example.kt#publish",
    ]
    wrong_source_edge = validate_annotation_documents(
        operations,
        mutations,
        wrong_edge_interactions,
        behaviors,
        project_root=test_project_root,
    )
    assignment_is_not_call = ValidationResult()
    validate_reachability_records(
        [
            {
                "operationRef": "op.example.deactivate",
                "callPath": ["src/main/Example.kt#deactivateActive", "src/main/Example.kt#active"],
            }
        ],
        ["op.example.deactivate"],
        "PROVEN",
        "self-test.assignmentCallPath",
        assignment_is_not_call,
        {
            "op.example.deactivate": {
                "kind": "HTTP",
                "sourceEvidence": ["src/main/Example.kt#deactivateActive"],
            }
        },
        ["src/main/Example.kt#active"],
        test_project_root,
        {},
        False,
    )
    truncated_technical_terminal = ValidationResult()
    validate_exclusion_terminal_continuation(
        {
            "sourceCondition": {"kind": "UNCONDITIONAL"},
            "callPath": ["src/main/Example.kt#guardedEntry", "src/main/Example.kt#verifyAccess"],
        },
        "self-test.technicalTerminal",
        truncated_technical_terminal,
        test_project_root,
        {},
    )
    legitimate_early_return_terminal = ValidationResult()
    validate_exclusion_terminal_continuation(
        {
            "sourceCondition": {"kind": "EARLY_RETURN"},
            "callPath": ["src/main/Example.kt#guardedEntry", "src/main/Example.kt#verifyAccess"],
        },
        "self-test.technicalTerminal",
        legitimate_early_return_terminal,
        test_project_root,
        {},
    )

    homogeneous_operations = copy.deepcopy(operations)
    base_remote = homogeneous_operations["operations"][2]
    for suffix in range(2, 12):
        duplicate = copy.deepcopy(base_remote)
        duplicate["id"] = f"op.example.remote-only-{suffix}"
        homogeneous_operations["operations"].append(duplicate)
    homogeneous_exclusions = validate_annotation_documents(
        homogeneous_operations,
        mutations,
        interactions,
        behaviors,
    )

    legacy_call_chain_operations = copy.deepcopy(operations)
    legacy_call_chain_operations["operations"][2]["behaviorDisposition"]["callChainEvidence"] = [
        "src/main/Example.kt#remoteOnly",
        "src/main/Example.kt#send",
    ]
    legacy_call_chain = validate_annotation_documents(
        legacy_call_chain_operations,
        mutations,
        interactions,
        behaviors,
    )

    mismatched_post_state_mutations = copy.deepcopy(mutations)
    mismatched_post_state_mutations["stateMutations"][0]["postStateProof"]["provesState"] = "CLOSED"
    mismatched_post_state = validate_annotation_documents(
        operations,
        mismatched_post_state_mutations,
        interactions,
        behaviors,
    )

    active_query_exclusion = ValidationResult()
    validate_mutations(
        {
            "schemaVersion": SCHEMA_VERSION,
            "projectRef": "example",
            "annotationStatus": "IN_PROGRESS",
            "stateMutations": [
                {
                    "id": "sm-deactivate-active",
                    "aggregateRef": "Record",
                    "instanceRef": "activeRecord",
                    "stateDimension": "active",
                    "stateBefore": "UNPROVEN",
                    "stateAfter": "INACTIVE",
                    "triggeringOperationRefs": ["op.example.deactivate"],
                    "reachabilityDisposition": "PROVEN",
                    "operationReachability": [
                        {
                            "operationRef": "op.example.deactivate",
                            "callPath": ["src/main/Example.kt#deactivateActive"],
                        }
                    ],
                    "censusRefs": ["smc.deactivate-active"],
                    "sourceEvidence": ["src/main/Example.kt#deactivateActive"],
                    "preStateSearch": {
                        "guardEvidence": [],
                        "queryEvidence": ["src/main/Example.kt#findActiveRecord"],
                        "constructorEvidence": [],
                        "invariantEvidence": [],
                        "finiteDomainEvidence": [],
                        "callerEvidence": ["src/main/Example.kt#deactivateActive"],
                        "reason": "The query and caller were inspected before proposing exclusion.",
                    },
                    "groundTruthDisposition": {
                        "kind": "EXCLUDED",
                        "reasonCode": "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE",
                        "sourceFacts": ["The selected record is assigned active=false."],
                        "reason": "The pre-state is claimed to be unproven.",
                    },
                    "behaviorOmissions": [],
                    "reviewStatus": "UNREVIEWED",
                }
            ],
        },
        {
            "op.example.deactivate": {
                "kind": "HTTP",
                "sourceEvidence": ["src/main/Example.kt#deactivateActive"],
            }
        },
        active_query_exclusion,
        test_project_root,
        {},
        False,
        None,
    )

    operation_index = {item["id"]: item for item in operations["operations"]}
    valid_no_entry = ValidationResult()
    validate_no_entrypoint_proof(
        {
            "candidateEvidence": ["src/main/Example.kt#orphanWrite"],
            "searchedOperationKinds": ["HTTP", "SCHEDULED_TASK"],
            "reason": "All Operation kinds were searched and none references the orphan writer.",
        },
        "self-test.noEntrypointProof",
        valid_no_entry,
        operation_index,
        ["src/main/Example.kt#orphanWrite"],
        test_project_root,
        {},
    )
    java_transitive_no_entry = ValidationResult()
    validate_no_entrypoint_proof(
        {
            "candidateEvidence": ["src/main/ExampleJava.java#writeState"],
            "searchedOperationKinds": ["HTTP"],
            "reason": "The package-private Java writer is claimed to have no entry path.",
        },
        "self-test.javaNoEntrypointProof",
        java_transitive_no_entry,
        {
            "op.example.java-entry": {
                "kind": "HTTP",
                "sourceEvidence": ["src/main/ExampleJava.java#entry"],
            }
        },
        ["src/main/ExampleJava.java#writeState"],
        test_project_root,
        {},
    )
    java_orphan_no_entry = ValidationResult()
    validate_no_entrypoint_proof(
        {
            "candidateEvidence": ["src/main/ExampleJava.java#orphanWrite"],
            "searchedOperationKinds": ["HTTP"],
            "reason": "All Java HTTP entries were searched and none reaches the orphan writer.",
        },
        "self-test.javaNoEntrypointProof",
        java_orphan_no_entry,
        {
            "op.example.java-entry": {
                "kind": "HTTP",
                "sourceEvidence": ["src/main/ExampleJava.java#entry"],
            }
        },
        ["src/main/ExampleJava.java#orphanWrite"],
        test_project_root,
        {},
    )
    incomplete_no_entry = ValidationResult()
    validate_no_entrypoint_proof(
        {
            "candidateEvidence": ["src/main/Example.kt#detachedWrite"],
            "searchedOperationKinds": ["HTTP"],
            "reason": "Only HTTP entries were searched.",
        },
        "self-test.noEntrypointProof",
        incomplete_no_entry,
        operation_index,
        ["src/main/Example.kt#detachedWrite"],
        test_project_root,
        {},
    )
    contradicted_no_entry = ValidationResult()
    validate_no_entrypoint_proof(
        {
            "candidateEvidence": ["src/main/Example.kt#send"],
            "searchedOperationKinds": ["HTTP", "SCHEDULED_TASK"],
            "reason": "The send method is claimed to have no entry path.",
        },
        "self-test.noEntrypointProof",
        contradicted_no_entry,
        operation_index,
        ["src/main/Example.kt#send"],
        test_project_root,
        {},
    )
    transitive_operation_index = copy.deepcopy(operation_index)
    transitive_operation_index["op.example.indirect"] = {
        "kind": "HTTP",
        "sourceEvidence": ["src/main/Example.kt#indirectEntry"],
    }
    contradicted_transitive_no_entry = ValidationResult()
    validate_no_entrypoint_proof(
        {
            "candidateEvidence": ["src/main/Example.kt#detachedWrite"],
            "searchedOperationKinds": ["HTTP", "SCHEDULED_TASK"],
            "reason": "The indirect writer is claimed to have no entry path.",
        },
        "self-test.noEntrypointProof",
        contradicted_transitive_no_entry,
        transitive_operation_index,
        ["src/main/Example.kt#detachedWrite"],
        test_project_root,
        {},
    )

    expectations = [
        (not valid.errors, "valid fixture must pass", valid.errors),
        (not source_anchored_valid.errors, "source-anchored fixture must pass against actual files", source_anchored_valid.errors),
        (not template_valid.errors, "Scenario Template expansion must pass", template_valid.errors),
        (any("census candidates are not adjudicated" in error for error in missing_census.errors), "independent census gaps must be detected", missing_census.errors),
        (any("state discontinuity" in error for error in discontinuous.errors), "discontinuity must be detected", discontinuous.errors),
        (any("unknown Operation reference" in error for error in missing_operation.errors), "cross-file Operation error must be detected", missing_operation.errors),
        (any("successful zero-Transition Scenario" in error for error in invalid_failure.errors), "invalid successful zero-Transition outcome must be rejected", invalid_failure.errors),
        (any("successful zero-Transition Scenario requires" in error for error in invalid_success.errors), "successful zero-Transition Scenario must have semantic success step", invalid_success.errors),
        (any("unknown Interaction reference" in error for error in missing_interaction.errors), "missing Interaction must be detected", missing_interaction.errors),
        (any("must overlap sourceEvidence" in error for error in mismatched_interaction_evidence.errors), "Interaction evidence mismatch must be detected", mismatched_interaction_evidence.errors),
        (not merged_branch.errors, "compound predicates must not be rejected solely because they contain OR", merged_branch.errors),
        (not composite_branch.errors, "an exact compound source predicate must pass", composite_branch.errors),
        (any("generated scenario/guard/branch arm labels" in error for error in placeholder_branch.errors), "placeholder source conditions must be detected", placeholder_branch.errors),
        (any("do not equal referenced Scenario refs" in error for error in mismatched_effect.errors), "branch effect-ledger mismatch must be detected", mismatched_effect.errors),
        (any("is not present in the declared Operation reference list" in error for error in mismatched_caller_reachability.errors), "Interaction caller reachability mismatch must be detected", mismatched_caller_reachability.errors),
        (any("reasonCode PURE_READ requires" in error for error in inconsistent_read.errors), "Operation classification/disposition inconsistency must be detected", inconsistent_read.errors),
        (any("forbidden evaluation artifact" in error for error in contaminated.errors), "forbidden evidence must be detected", contaminated.errors),
        (any("generic multi-purpose exclusion template" in error for error in generic_reason.errors), "generic exclusion reasons must be detected", generic_reason.errors),
        (any("normalized text similarity" in warning for warning in similar_adjudication.warnings), "normalized adjudication templates must be reported as review warnings", similar_adjudication.warnings),
        (any("one atomic remote operation" in error for error in non_atomic.errors), "non-atomic Interaction must be detected", non_atomic.errors),
        (any("sequential synthetic ids" in error for error in synthetic_identity.errors), "synthetic Interaction ids must be rejected", synthetic_identity.errors),
        (any("*-remote-authority targets" in error for error in synthetic_identity.errors), "synthetic remote authorities must be rejected", synthetic_identity.errors),
        (any("generic observable-result template" in error for error in synthetic_identity.errors), "generic observable results must be rejected", synthetic_identity.errors),
        (any("generic transport method names" in error for error in generic_rest.errors), "direct transport methods must converge into semantic Interactions", generic_rest.errors),
        (any("structured absence proof" in error for error in missing_correlation_proof.errors), "missing-correlation claims require source-backed absence proof", missing_correlation_proof.errors),
        (any("taskType" in error for error in generic_persistent_task.errors), "persistent tasks require one explicit task type", generic_persistent_task.errors),
        (any("reviewedBy" in error for error in self_verified.errors), "self-verified output without reviewer metadata must be rejected", self_verified.errors),
        (any("neither a Scenario step nor explicitly omitted" in error for error in unadjudicated_behavior_omission.errors), "a reachable Interaction cannot disappear from a Behavior without adjudication", unadjudicated_behavior_omission.errors),
        (not adjudicated_behavior_omission.errors, "a structured source-backed Behavior omission must pass", adjudicated_behavior_omission.errors),
        (any("structured source proof" in error for error in prose_pre_state.errors), "free-form pre-state claims must be rejected", prose_pre_state.errors),
        (not committed_business_failure.errors, "a committed transition ending in BUSINESS_FAILURE must be representable", committed_business_failure.errors),
        (any("not type/signature-resolved from preceding caller symbol" in error for error in wrong_source_edge.errors), "source-level call-path contradictions must be detected", wrong_source_edge.errors),
        (any("not type/signature-resolved from preceding caller symbol" in error for error in assignment_is_not_call.errors), "a named argument or assignment must not masquerade as a call-path edge", assignment_is_not_call.errors),
        (any("technical guard" in error for error in truncated_technical_terminal.errors), "an exclusion cannot stop at a technical guard when downstream calls remain", truncated_technical_terminal.errors),
        (not legitimate_early_return_terminal.errors, "a source-identified early-return guard branch remains a valid terminal", legitimate_early_return_terminal.errors),
        (not homogeneous_exclusions.errors, "a homogeneous project must not fail solely because one exclusion reason dominates", homogeneous_exclusions.errors),
        (any("dominates" in warning for warning in homogeneous_exclusions.warnings), "dominant exclusion concentration must remain visible as a warning", homogeneous_exclusions.warnings),
        (any("legacy parallel call-chain field is forbidden" in error for error in legacy_call_chain.errors), "a contradictory legacy callChainEvidence field must not coexist with exclusionPaths", legacy_call_chain.errors),
        (any("must equal stateAfter" in error for error in mismatched_post_state.errors), "post-state proof must explicitly agree with stateAfter", mismatched_post_state.errors),
        (any("source query selecting the active instance" in error for error in active_query_exclusion.errors), "an active-record query must prove the ACTIVE pre-state before deactivation", active_query_exclusion.errors),
        (not valid_no_entry.errors, "a complete non-contradicted no-entry proof must pass", valid_no_entry.errors),
        (any("exactly cover all Operation kinds" in error for error in incomplete_no_entry.errors), "a no-entry proof cannot omit Operation kinds from its search", incomplete_no_entry.errors),
        (any("contradicted by direct reference" in error for error in contradicted_no_entry.errors), "a direct caller must contradict NO_ENTRYPOINT_PATH", contradicted_no_entry.errors),
        (any("contradicted by transitive source path" in error for error in contradicted_transitive_no_entry.errors), "an indirect caller must contradict NO_ENTRYPOINT_PATH", contradicted_transitive_no_entry.errors),
        (any("contradicted by transitive source path" in error for error in java_transitive_no_entry.errors), "a package-private Java indirect caller must contradict NO_ENTRYPOINT_PATH", java_transitive_no_entry.errors),
        (not java_orphan_no_entry.errors, "a genuinely orphaned Java writer must retain a valid NO_ENTRYPOINT_PATH proof", java_orphan_no_entry.errors),
        (not validation_failed(similar_adjudication), "warnings remain non-fatal during iterative annotation", similar_adjudication.warnings),
        (validation_failed(similar_adjudication, fail_on_warnings=True), "the completion gate must fail on review warnings", similar_adjudication.warnings),
    ]
    failures = [(message, errors) for passed, message, errors in expectations if not passed]
    if failures:
        print("Self-test failed")
        for message, errors in failures:
            print(f"ERROR {message}")
            for error in errors:
                print(f"  {error}")
        return 1
    print("Self-test passed: Ground Truth 2.4 transitive reachability, auditable pre-state exclusions, source-identified Interactions, warning completion gates, continuous state bindings, and existing closure checks behave as expected.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotation_dir", nargs="?", type=Path, help="complete annotations/<annotator> directory")
    parser.add_argument("--allow-unresolved", action="store_true", help="allow UNRESOLVED dispositions during an in-progress annotation")
    parser.add_argument("--write-reports", action="store_true", help="write computed coverage-assessment.yaml and validation-report.md")
    parser.add_argument("--fail-on-warnings", action="store_true", help="fail the completion gate when review warnings remain")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return run_self_test()
    if args.annotation_dir is None:
        parser.error("provide the complete annotations/<annotator> directory")

    annotation_dir = args.annotation_dir.resolve()
    result = load_annotation_directory(annotation_dir, args.allow_unresolved)
    if args.write_reports and annotation_dir.is_dir():
        write_reports(annotation_dir, result, args.fail_on_warnings)
    if validation_failed(result, args.fail_on_warnings):
        print(f"Validation failed: {len(result.errors)} error(s), {len(result.warnings)} warning(s).")
        if result.counts:
            print(yaml.safe_dump(result.counts, allow_unicode=True, sort_keys=False).rstrip())
        for error in result.errors:
            print(f"ERROR {error}")
        for warning in result.warnings:
            print(f"WARNING {warning}")
        return 1
    print("Validation passed: complete Ground Truth annotation batch has 0 error(s).")
    print(yaml.safe_dump(result.counts, allow_unicode=True, sort_keys=False).rstrip())
    for warning in result.warnings:
        print(f"WARNING {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
