#!/usr/bin/env python3
"""Read-only, source-specific in-memory mutants for Stage2 0.2.6 SWITCH.result.

This bounded check validates branch-local result bindings for the Autobrev cause
switch. It does not replace the full Stage2 contract checker or prove runtime
types, arbitrary path dominance, or service behavior.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import yaml

ROOT = Path(__file__).resolve().parents[4]
GT = ROOT / "ground-truth/projects/familie-ba-sak"
DEFINITION = GT / "endpoint-facts/continuations/task.send-autobrev-opphor-smabarn.yaml"
STEP_KINDS = {"ACTION", "DECISION", "SWITCH", "LOOP", "TRANSACTION", "FIXPOINT", "END", "CALL", "ASYNC_SCHEDULE"}
REF = re.compile(r"^\$steps\.([A-Za-z][A-Za-z0-9_]*)\.result\.([A-Za-z][A-Za-z0-9_]*)$")


def steps(value, seen=None):
    seen = set() if seen is None else seen
    if not isinstance(value, (dict, list)) or id(value) in seen:
        return
    seen.add(id(value))
    if isinstance(value, dict):
        if value.get("kind") in STEP_KINDS:
            yield value
        for child in value.values():
            yield from steps(child, seen)
    else:
        for child in value:
            yield from steps(child, seen)


def check(switch, version, index):
    issues = []
    if version != "0.2.6":
        issues.append("SWITCH.result requires 0.2.6")
    cases = switch.get("cases", [])
    default = switch.get("default", {})
    default_ids = {step["id"] for step in steps(default.get("flow", []))}
    for name, field in switch.get("result", {}).items():
        if not isinstance(field, dict) or not {"type", "nullable", "cases", "default"} <= field.keys():
            issues.append(f"{name}: incomplete typed result")
            continue
        bindings = field["cases"]
        if not isinstance(bindings, list) or len(bindings) != len(cases):
            issues.append(f"{name}: case binding count mismatch")
            continue
        for pos, (case, binding) in enumerate(zip(cases, bindings)):
            if not isinstance(binding, dict) or binding.get("when") != case.get("when"):
                issues.append(f"{name}[{pos}]: case selector/order mismatch")
                continue
            source = binding.get("from", {}).get("ref", "")
            match = REF.fullmatch(source) if isinstance(source, str) else None
            available = {step["id"] for step in steps(case.get("flow", []))}
            if not match or match.group(1) not in available:
                issues.append(f"{name}[{pos}]: source is outside selected case")
            elif match.group(2) not in index.get(match.group(1), {}).get("result", {}):
                issues.append(f"{name}[{pos}]: result field is undeclared")
        source = field.get("default", {}).get("ref", "")
        match = REF.fullmatch(source) if isinstance(source, str) else None
        if not match or match.group(1) not in default_ids:
            issues.append(f"{name}: default source is outside default branch")
        elif match.group(2) not in index.get(match.group(1), {}).get("result", {}):
            issues.append(f"{name}: default result field is undeclared")
    return issues


def main():
    document = yaml.safe_load(DEFINITION.read_text())
    index = {step["id"]: step for step in steps(document.get("flow", []))}
    switch = index["autoDecisionNestedautoLetterCause"]
    valid = not check(switch, document.get("dslVersion"), index)

    case_mutant = deepcopy(switch)
    case_mutant["result"]["letter"]["cases"][0]["from"]["ref"] = "$steps.autoDecisionNestedautoLetterSpecific.result.letter"
    default_mutant = deepcopy(switch)
    default_mutant["result"]["letter"]["default"]["ref"] = "$steps.autoDecisionNestedautoLetterDeath.result.letter"
    selector_mutant = deepcopy(switch)
    selector_mutant["result"]["letter"]["cases"].reverse()
    rejected = {
        "caseSourceFromDefaultBranch": bool(check(case_mutant, document.get("dslVersion"), index)),
        "defaultSourceFromCaseBranch": bool(check(default_mutant, document.get("dslVersion"), index)),
        "caseBindingOrderReversed": bool(check(selector_mutant, document.get("dslVersion"), index)),
    }
    passed = valid and all(rejected.values())
    print(json.dumps({
        "status": "PASS" if passed else "FAIL",
        "method": "IN_MEMORY_MUTANT; current YAML left unchanged",
        "definition": "task.send-autobrev-opphor-smabarn",
        "switch": "autoDecisionNestedautoLetterCause",
        "validCurrentBindingAccepted": valid,
        "mutantsRejected": rejected,
        "scope": "Case/default branch-local declared-result bindings and case order only; no runtime or general path-dominance proof.",
    }, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
