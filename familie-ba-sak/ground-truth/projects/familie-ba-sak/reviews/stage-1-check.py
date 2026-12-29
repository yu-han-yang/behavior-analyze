#!/usr/bin/env python3
"""Read-only structural check for stage 1. Does not certify source semantics."""
import argparse
import collections
import json
from pathlib import Path
import sys
import yaml
def fast_load(value):
    return yaml.load(value, Loader=yaml.CSafeLoader)

GT = Path(__file__).resolve().parents[1]
PROJECT = GT.parents[2]
BASE = fast_load((GT / "source-manifest.yaml").read_text())
INVENTORY = {e["id"]: e for e in BASE["endpoints"]}
ERRORS = []
WARNINGS = []

def require(ok, message):
    if not ok:
        ERRORS.append(message)

def walk(value):
    yield value
    if isinstance(value, dict):
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)

def flow_steps(flow):
    """Visit actual executable lists, never result/control/evidence dictionaries."""
    for step in flow:
        if not isinstance(step, dict):
            continue
        yield step
        for key in ("then", "else", "body", "flow"):
            if isinstance(step.get(key), list):
                yield from flow_steps(step[key])
        for case in step.get("cases", []):
            if isinstance(case, dict):
                yield from flow_steps(case.get("flow", []))
        default = step.get("default", {})
        if isinstance(default, dict):
            yield from flow_steps(default.get("flow", []))
        handlers = step.get("onFailure", [])
        if isinstance(handlers, list):
            for handler in handlers:
                if isinstance(handler, dict):
                    yield from flow_steps(handler.get("flow", []))
        for key in ("onEmpty", "onItemFailure"):
            handler = step.get(key, {})
            if isinstance(handler, dict):
                yield from flow_steps(handler.get("flow", []))

def check(path):
    d = fast_load(path.read_text())
    ident = d.get("id")
    require(ident in INVENTORY, f"{path.name}: unknown id")
    if ident not in INVENTORY:
        return d
    e = INVENTORY[ident]
    prefix = ident + ": "
    for key in ("dslVersion", "kind", "id", "method", "routes", "purpose", "source",
                "availability", "inputs", "outputs", "flow", "continuations", "review", "unresolved"):
        require(key in d, prefix + "missing " + key)
    require(d.get("dslVersion") in ("0.2.0", "0.2.1", "0.2.2"), prefix + "contract version")
    require(d.get("kind") == "Endpoint", prefix + "not Endpoint")
    require(path.name == ident + ".yaml", prefix + "filename")
    require(d.get("method") == e["method"], prefix + "method mismatch")
    require(d.get("routes") == e["routes"], prefix + "declared routes mismatch")
    require(d.get("source", {}).get("path") == e["source"]["path"], prefix + "source mismatch")
    require(d.get("source", {}).get("treeSha256") == BASE["sourceBaseline"]["treeSha256"], prefix + "baseline mismatch")
    for label in ("inputs", "outputs"):
        items = d.get(label, [])
        ids = [v.get("id") for v in items]
        require(len(ids) == len(set(ids)), prefix + label + " duplicate ids")
        for item in items:
            needed = ("id", "location", "type", "nullable", "semantics", "evidence")
            if label == "inputs":
                needed += ("required", "default", "validation")
            else:
                needed += ("availableWhen",)
            for key in needed:
                require(key in item, prefix + label + " missing " + key)
            if item.get("pointer") == "UNKNOWN":
                require(any(u.get("blocking") is True for u in d.get("unresolved", [])),
                        prefix + "unknown output pointer without blocking unresolved")
                WARNINGS.append(prefix + item["id"] + " wire pointer UNKNOWN")
    for value in walk(d):
        if not isinstance(value, dict):
            continue
        require("activityModel" not in value, prefix + "forbidden activityModel")
        require(value.get("kind") not in ("Behavior", "CALL"), prefix + "stage1 contains Behavior/CALL")
        if "path" in value and "lines" in value:
            source = PROJECT / value["path"]
            require(source.is_file(), prefix + "missing evidence " + str(source))
            if source.is_file():
                lines = source.read_text().splitlines()
                start, end = value["lines"]["start"], value["lines"]["end"]
                require(1 <= start <= end <= len(lines), prefix + "evidence range " + value["path"])
                if 1 <= start <= end <= len(lines):
                    require(any(s.strip() for s in lines[start-1:end]),
                            prefix + "blank evidence anchor " + value["path"])
    for flow in [d.get("flow", [])]:
        ids = []
        for v in flow_steps(flow):
            if not isinstance(v, dict) or v.get("kind") not in (
                    "ACTION", "DECISION", "SWITCH", "LOOP", "TRANSACTION", "ASYNC_SCHEDULE", "END"):
                continue
            ids.append(v.get("id"))
            required = {
                "ACTION": ("action", "target", "with"),
                "DECISION": ("condition", "then", "else"),
                "SWITCH": ("select", "cases", "default"),
                "LOOP": ("over", "item", "mode", "body", "onEmpty", "exit", "onItemFailure"),
                "TRANSACTION": ("manager", "propagation", "scope", "begin", "commit", "rollback", "body"),
                "ASYNC_SCHEDULE": ("continuationRef", "with", "mechanism", "durability", "schedulePoint", "activation"),
                "END": ("result",),
            }[v["kind"]]
            for key in required:
                require(key in v, prefix + str(v.get("id")) + " missing " + key)
        require(None not in ids and len(ids) == len(set(ids)), prefix + "duplicate/missing flow ids")
        require(any(v.get("kind") == "END" for v in flow_steps(flow)),
                prefix + "no END")
    for u in d.get("unresolved", []):
        for key in ("id", "question", "evidenceBoundary", "blocking", "scope", "next", "status"):
            require(key in u, prefix + "unresolved missing " + key)
    require(d.get("review", {}).get("external", {}).get("status") != "PASSED",
            prefix + "external PASSED needs independent audit; checker never grants it")
    return d

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    paths = sorted((GT / "endpoint-facts/definitions").glob("*.yaml"))
    docs = [check(p) for p in paths]
    continuation_paths = sorted((GT / "endpoint-facts/continuations").glob("*.yaml"))
    continuations = [fast_load(p.read_text()) for p in continuation_paths]
    all_docs = docs + continuations
    registry = {d["id"]: d for d in all_docs}
    require(len(registry) == len(all_docs), "duplicate definition/continuation identity")
    effects = {}
    for d in all_docs:
        effect_ids = []
        for value in walk(d):
            if not isinstance(value, dict):
                continue
            for key in ("localEffects", "externalEffects", "asyncEffects"):
                for effect in value.get(key, []) if isinstance(value.get(key, []), list) else []:
                    if isinstance(effect, dict) and "id" in effect:
                        effect_ids.append(effect["id"])
        require(len(effect_ids) == len(set(effect_ids)), d["id"] + ": duplicate effect id")
        effects[d["id"]] = set(effect_ids)
    for path, d in zip(paths + continuation_paths, all_docs):
        for value in walk(d):
            if not isinstance(value, dict):
                continue
            for key in ("semanticEvidence", "evidenceRef", "sourceTraceRef", "outputCatalogRef"):
                target = value.get(key)
                if isinstance(target, str) and target.startswith("reviews/"):
                    require((GT / target.split("#")[0]).is_file(), d["id"] + ": missing " + key + " " + target)
            target = value.get("continuationRef")
            if isinstance(target, str):
                require(target in registry, d["id"] + ": unresolved continuation " + target)
            target = value.get("definitionRef")
            if isinstance(target, str):
                if target.endswith(".yaml"):
                    require((GT / target).is_file(), d["id"] + ": missing definition file " + target)
                else:
                    require(target in registry, d["id"] + ": unresolved definition " + target)
                    if "effectId" in value and target in effects:
                        require(value["effectId"] in effects[target], d["id"] + ": unresolved effect " + str(value["effectId"]))
            if "path" in value and "lines" in value:
                source = PROJECT / value["path"]
                require(source.is_file(), d["id"] + ": missing evidence source " + str(source))
                if source.is_file():
                    count = len(source.read_text().splitlines())
                    require(1 <= value["lines"]["start"] <= value["lines"]["end"] <= count,
                            d["id"] + ": invalid auxiliary evidence range " + value["path"])
    found = [d.get("id") for d in docs]
    require(len(found) == len(set(found)), "duplicate endpoint definition")
    missing = sorted(set(INVENTORY) - set(found))
    if args.require_complete:
        require(not missing, f"{len(missing)} Endpoint definitions missing")
        require(all(d["review"]["extraction"] == "SOURCE_TRACED" for d in docs),
                "required source tracing incomplete")
        require(all(d.get("review", {}).get("extraction") == "SOURCE_TRACED" for d in continuations),
                "required continuation source tracing incomplete")
    print(json.dumps({
        "structuralStatus": "PASS" if not ERRORS else "FAIL",
        "semanticCertification": "NOT_PERFORMED_BY_SCRIPT",
        "definitions": len(docs),
        "continuations": len(continuations),
        "missing": len(missing),
        "extraction": dict(collections.Counter(d["review"]["extraction"] for d in docs)),
        "errors": ERRORS, "warnings": WARNINGS,
    }, ensure_ascii=False, indent=2))
    return bool(ERRORS)

if __name__ == "__main__":
    sys.exit(main())
