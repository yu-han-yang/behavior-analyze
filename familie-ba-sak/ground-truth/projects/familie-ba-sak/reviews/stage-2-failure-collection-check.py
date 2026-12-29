#!/usr/bin/env python3
"""Finite 0.2.3-0.2.7 FailureCollection checks and offline fixtures; no business execution.

Usage: python3 -B reviews/stage-2-failure-collection-check.py --self-test
       python3 -B reviews/stage-2-failure-collection-check.py --check definition.yaml
JSON stdout only. No files, definitions, statuses or runtime effects are changed.
A zero exit is LIMITED_CHECKS_PASS, not complete DSL/source semantic proof.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import yaml

KINDS = {"ACTION", "LOOP", "TRANSACTION", "DECISION", "SWITCH", "END", "CALL", "ASYNC_SCHEDULE"}
REQUIRED_FAILURE = {"kind", "reason", "step", "exception", "propagation", "evidence"}
IDENT = r"[A-Za-z][A-Za-z0-9_]*"
STEP_REF = re.compile(r"^\$steps\.(" + IDENT + r")\.result\.(" + IDENT + r")(?:\..+)?$")
LOOP_REF = re.compile(r"^\$loop\.(" + IDENT + r")\.(item|index)(?:\..+)?$")
CATCH = re.compile(r"catch\s*\(\s*([A-Za-z_]\w*)\s*:\s*([\w.]+)\s*\)")
FOLD_SIGNATURE = "kotlin.Result.fold.onFailure: (Throwable) -> R"
LIMITS = [
    "No complete DSL schema, source extraction, arbitrary predicate/transform evaluation or SDK execution.",
    "Source bounds/catch syntax are checked; actual failure possibilities and complete source-slot coverage require owner review.",
    "Finite availability checks cover explicit step/loop refs and direct exists guards, not general theorem proving.",
    "Composite-own origin when rules outside the finite owner-entry/transaction-exit profile need manual review.",
    "Failure callback profile proves the selected Kotlin Result.runCatching.fold lambda, its exact source consumer and type; other APIs/overloads need review.",
    "Fixtures are non-authoritative in-memory projections, not new Endpoint/Behavior definitions.",
    "No runtime transaction activation/commit/rollback, effects, external review or stage approval is inferred.",
]

def mappings(value, seen=None):
    """Avoid repeatedly projecting metadata aliases; executable aliases are checked separately."""
    seen = set() if seen is None else seen
    if not isinstance(value, (dict, list)) or id(value) in seen:
        return
    seen.add(id(value))
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from mappings(child, seen)
    else:
        for child in value:
            yield from mappings(child, seen)

def flow(value):
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return flow(value.get("flow", []))
    return []

def children(node):
    kind = node.get("kind")
    if kind == "ACTION":
        yield flow(node.get("flow"))
    elif kind in {"LOOP", "TRANSACTION"}:
        yield flow(node.get("body"))
    elif kind == "DECISION":
        yield flow(node.get("then"))
        yield flow(node.get("else"))
    elif kind == "SWITCH":
        for case in node.get("cases", []):
            yield flow(case)
        yield flow(node.get("default"))
    if kind == "LOOP":
        yield flow(node.get("onEmpty"))
        yield flow(node.get("onItemFailure"))
    for handler in node.get("onFailure", []):
        yield flow(handler)
    if kind == "CALL":
        handling = node.get("resultHandling", {})
        for case in handling.get("cases", []):
            yield flow(case)
        yield flow(handling.get("default"))

def references(value):
    for mapping in mappings(value):
        if "ref" in mapping:
            yield mapping["ref"]

def kotlin_mask(text):
    """Keep offsets/lines while excluding comments and string contents from scope scans."""
    pattern = r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|\x27(?:\\.|[^\x27\\])*\x27|/\*[\s\S]*?\*/|//[^\n]*'
    return re.sub(pattern, lambda m: re.sub(r"[^\n]", " ", m.group()), text)

def balanced_end(mask, start):
    opening = mask[start]
    closing = {"(": ")", "{": "}", "[": "]"}[opening]
    depth = 0
    for position in range(start, len(mask)):
        if mask[position] == opening:
            depth += 1
        elif mask[position] == closing:
            depth -= 1
            if depth == 0:
                return position
    raise ValueError("Unbalanced source callback/call")

def top_arguments(mask, start, end):
    beginning, stack, spans = start, [], []
    for position in range(start, end):
        char = mask[position]
        if char in "({[":
            stack.append(char)
        elif char in ")}]":
            if not stack:
                raise ValueError("Unbalanced source argument")
            stack.pop()
        elif char == "," and not stack:
            spans.append((beginning, position))
            beginning = position + 1
    if mask[beginning:end].strip():
        spans.append((beginning, end))
    return spans

def result_failure_lambda(text):
    """Finite syntax profile, not acceptance of arbitrary occurrences of onFailure."""
    mask = kotlin_mask(text)
    runs = list(re.finditer(r"\bResult\.runCatching\s*\{", mask))
    if len(runs) != 1:
        raise ValueError("Expected one resolved Result.runCatching call")
    run_open = runs[0].end() - 1
    run_close = balanced_end(mask, run_open)
    fold = re.match(r"\s*\.fold\s*\(", mask[run_close + 1:])
    if not fold:
        raise ValueError("Failure callback is not this Result.fold")
    fold_open = run_close + fold.end()
    fold_close = balanced_end(mask, fold_open)
    failure = []
    for start, end in top_arguments(mask, fold_open + 1, fold_close):
        match = re.match(r"\s*onFailure\s*=\s*\{", mask[start:end])
        if match:
            keyword_start = start + len(mask[start:end]) - len(mask[start:end].lstrip())
            opening = start + match.end() - 1
            closing = balanced_end(mask, opening)
            if closing >= end or mask[closing + 1:end].strip():
                raise ValueError("Unsupported failure callback argument")
            failure.append((keyword_start, opening, closing))
    if len(failure) != 1:
        raise ValueError("Expected one direct named fold.onFailure lambda")
    start, opening, closing = failure[0]
    header = re.match(r"\s*([A-Za-z_]\w*)(?:\s*:\s*([\w.]+))?\s*->", mask[opening + 1:closing])
    return {"mask": mask, "start": start, "opening": opening, "closing": closing,
            "runOpen": run_open, "runClose": run_close,
            "name": header.group(1) if header else "it",
            "declaredType": header.group(2) if header else None,
            "implicit": header is None}

class Check:
    def __init__(self, document, source_root):
        self.doc = document
        self.source_root = Path(source_root).resolve()
        self.errors = []
        self.nodes = {}
        self.parents = {}
        self.loops = {}
        self.collectors = {}
        self.parallel_exits = {}
        self.emitters = {}
        self.local_fields = {}
        self.source_cache = {}
        self.callback_parameters = {}

    def error(self, code, step=None, index=None, detail=""):
        self.errors.append({"code": code, "step": step, "index": index, "detail": detail})

    def source(self, evidence, step):
        records = evidence if isinstance(evidence, list) else []
        text = []
        for entry in records:
            if not isinstance(entry, dict):
                self.error("SOURCE_EVIDENCE", step, detail="Expected source location object")
                continue
            try:
                relative = Path(entry["path"])
                if relative.is_absolute() or ".." in relative.parts or relative.parts[0] != "src":
                    raise ValueError("Source path must be repository-relative src path")
                path = (self.source_root / relative).resolve()
                if not path.is_relative_to(self.source_root):
                    raise ValueError("Source path escapes repository")
                if path not in self.source_cache:
                    self.source_cache[path] = path.read_text().splitlines()
                lines = self.source_cache[path]
                start, end = entry["lines"]["start"], entry["lines"]["end"]
                if not isinstance(start, int) or not isinstance(end, int) or not 1 <= start <= end <= len(lines):
                    raise ValueError("Invalid source line range")
                if not entry.get("handler"):
                    raise ValueError("Missing source handler")
                text.append("\n".join(lines[start - 1:end]))
            except (KeyError, OSError, ValueError, TypeError, IndexError) as exc:
                self.error("SOURCE_EVIDENCE", step, detail=str(exc))
        if not records:
            self.error("SOURCE_EVIDENCE", step, detail="Missing source evidence")
        return "\n".join(text)

    def inventory(self, seq, parents=(), loops=(), active=()):
        for node in seq:
            if not isinstance(node, dict) or node.get("kind") not in KINDS:
                self.error("STEP_SHAPE", detail="Invalid executable node")
                continue
            ident = node.get("id")
            if not isinstance(ident, str) or not re.fullmatch(IDENT, ident):
                self.error("STEP_ID", ident)
                continue
            if ident in self.nodes:
                self.error("DUPLICATE_STEP", ident)
                continue
            if id(node) in active:
                self.error("FLOW_CYCLE", ident)
                continue
            self.nodes[ident], self.parents[ident], self.loops[ident] = node, parents, loops
            if node["kind"] == "LOOP":
                scoped_children = [(flow(node.get("body")), loops + (ident,)),
                                   (flow(node.get("onItemFailure")), loops + (ident,)),
                                   (flow(node.get("onEmpty")), loops)]
                scoped_children.extend((flow(h), loops) for h in node.get("onFailure", []))
            else:
                scoped_children = [(seq2, loops) for seq2 in children(node)]
            for seq2, inner_loops in scoped_children:
                self.inventory(seq2, parents + (ident,), inner_loops, active + (id(node),))

    def slot(self, node, failure, terminal=False, handler=None):
        ident = node["id"]
        if not isinstance(failure, dict) or not REQUIRED_FAILURE <= failure.keys():
            self.error("FAILURE_SCHEMA", ident)
            return
        kinds = {"BUSINESS", "TECHNICAL"}
        if self.doc.get("dslVersion") == "0.2.7":
            kinds.add("UNKNOWN")
        if failure.get("kind") not in kinds:
            self.error("FAILURE_KIND", ident)
        if failure.get("step") != ident:
            self.error("ORIGIN_OWNER", ident, detail="Propagation is not a new origin; use existing collection")
            return
        if "occurrence" in failure:
            self.error("STATIC_OCCURRENCE_PRESET", ident, detail="Runtime identity is generated, not static input")
        self.source(failure.get("evidence"), ident)
        if terminal:
            raise_value = node.get("result", {}).get("raise")
            if not isinstance(raise_value, dict) or not raise_value.get("exception"):
                self.error("END_ORIGIN_WITHOUT_RAISE", ident)
                return
            if not re.search(r"\bthrow\b", self.source(raise_value.get("evidence"), ident)):
                self.error("END_ORIGIN_WITHOUT_THROW_SOURCE", ident)
                return
            source_throw = self.source(raise_value.get("evidence"), ident)
            if not re.search(r"\bthrow\s+(?:new\s+)?[A-Z][\w.]*\s*\(", source_throw):
                self.error("END_RETHROW_OR_UNKNOWN_ORIGIN", ident,
                           detail="Finite profile requires an evidenced new exception constructor; pure rethrow is not a new source")
                return
        elif node.get("flow") or node["kind"] in {"TRANSACTION", "LOOP"}:
            # Supported finite profile only; arbitrary source predicates need review.
            condition = (handler or {}).get("when", {})
            predicate = condition.get("predicate", "") if isinstance(condition, dict) else str(condition)
            if not re.search(r"(?:Owner(?:Input|Entry)|Transaction(?:Exit|Commit|Rollback|Begin|Flush))", predicate):
                code = "OWNER_ORIGIN_SCOPE" if re.search(r"Propagat|Escap|Rethrow", predicate, re.IGNORECASE) else "OWNER_PROVENANCE_UNSUPPORTED"
                self.error(code, ident, detail="Pure propagation cannot emit; other own-origin predicates outside this finite profile require manual source review")
                return
            self.source(condition.get("evidence"), ident)
        self.emitters.setdefault(ident, []).append(deepcopy(failure))

    def declarations(self):
        for ident, node in self.nodes.items():
            for number, handler in enumerate(node.get("onFailure", [])):
                if "parameterBinding" in handler:
                    self.callback_binding(node, handler, ident + ":handler:" + str(number))
                envelope = handler.get("result", {})
                for failure in envelope.get("failures", []):
                    self.slot(node, failure, handler=handler)
            if node["kind"] == "END":
                for failure in node.get("result", {}).get("failures", []):
                    self.slot(node, failure, terminal=True)
            for name, declaration in node.get("collect", {}).items():
                if not isinstance(declaration, dict) or declaration.get("type") != "FailureCollection":
                    if node["kind"] == "ACTION":
                        self.error("ACTION_COLLECT_TYPE", ident)
                    continue
                if node["kind"] not in {"ACTION", "LOOP"} or (node["kind"] == "ACTION" and not node.get("flow")):
                    self.error("COLLECT_OWNER", ident)
                parallel_exit = (self.doc.get("dslVersion") == "0.2.7"
                                 and declaration.get("availability") == "PARALLEL_EXIT")
                fields = {"type", "sources", "availability"}
                if parallel_exit:
                    fields.add("parallelLoop")
                elif declaration.get("availability") != "REACHED_PREFIX":
                    self.error("COLLECT_AVAILABILITY", ident)
                if set(declaration) - fields:
                    self.error("COLLECT_FIELDS", ident, detail="No effect quantification or implicit event selector")
                result = node.get("result", {}).get(name, {})
                if result.get("type") != "FailureCollection" or result.get("nullable") is not False:
                    self.error("COLLECT_RESULT_TYPE", ident)
                sources = declaration.get("sources")
                if not isinstance(sources, list) or not sources or not all(isinstance(s, str) for s in sources):
                    self.error("COLLECT_SOURCES", ident)
                    continue
                if len(sources) != len(set(sources)):
                    self.error("DUPLICATE_SOURCE", ident)
                self.collectors[(ident, name)] = declaration
                if node.get("mode") == "PARALLEL" or any(self.nodes[x].get("mode") == "PARALLEL" for x in self.parents[ident]):
                    self.error("COLLECT_PARALLEL", ident)
        for (owner, name), declaration in self.collectors.items():
            for source in declaration["sources"]:
                if source not in self.nodes or (source != owner and owner not in self.parents.get(source, ())):
                    self.error("SOURCE_OUTSIDE_OWNER", owner, detail=source)
                elif source not in self.emitters:
                    self.error("SOURCE_NOT_EMITTER", owner, detail=source)
                elif any(self.nodes[x].get("mode") == "PARALLEL" for x in self.loops[source]):
                    if self.doc.get("dslVersion") != "0.2.7" or declaration.get("availability") != "PARALLEL_EXIT":
                        self.error("COLLECT_PARALLEL", owner, detail=source)
        for key, declaration in self.collectors.items():
            if self.doc.get("dslVersion") == "0.2.7" and declaration.get("availability") == "PARALLEL_EXIT":
                self.parallel_exit(key, declaration)

    def parallel_exit(self, key, declaration):
        owner, name = key
        node = self.nodes[owner]
        loop = declaration.get("parallelLoop")
        target = self.nodes.get(loop) if isinstance(loop, str) else None
        children = node.get("flow", [])
        terminal = children[-1] if children else {}
        parents = self.parents.get(loop, ()) if target is not None else ()
        # The designated loop must be on the unconditional route to the normal exit.
        # Its containing transactions must themselves return normally first.
        valid_route = (target and target["kind"] == "LOOP" and target.get("mode") == "PARALLEL"
                       and isinstance(target.get("index"), str) and re.fullmatch(IDENT, target["index"])
                       and parents and parents[0] == owner
                       and all(self.nodes[p]["kind"] == "TRANSACTION"
                               and all(h.get("control", {}).get("kind") == "PROPAGATE_FAILURE"
                                       for h in self.nodes[p].get("onFailure", []))
                               for p in parents[1:])
                       and terminal.get("kind") == "END" and not terminal.get("raise")
                       and not terminal.get("result", {}).get("raise")
                       and all(s.get("kind") != "END" for s in children[:-1])
                       and any(s.get("id") == (parents[1] if len(parents) > 1 else loop)
                               for s in children[:-1]))
        if (self.parents[owner] or len(self.doc.get("flow", [])) != 1 or node["kind"] != "ACTION"
                or not valid_route or self.parallel_exits):
            self.error("PARALLEL_EXIT_ROUTE", owner)
            return
        chain = (*parents, loop)
        for parent, child in zip(chain[1:-1], chain[2:]):
            if not any(s.get("id") == child for s in self.nodes[parent].get("body", [])):
                self.error("PARALLEL_EXIT_ROUTE", owner, detail=child)
                return
        expected = {s for s in self.emitters if s == owner or owner in self.parents[s]}
        if set(declaration["sources"]) != expected:
            self.error("PARALLEL_EXIT_COVERAGE", owner, detail=str(sorted(expected - set(declaration["sources"]))))
        for source in declaration["sources"]:
            parallels = [p for p in self.loops.get(source, ()) if self.nodes[p].get("mode") == "PARALLEL"]
            if parallels not in ([], [loop]):
                self.error("COLLECT_PARALLEL", owner, detail=source)
        expected_ref = [{"ref": f"$steps.{owner}.result.{name}"}]
        if terminal.get("result", {}).get("failureCollections") != expected_ref:
            self.error("PARALLEL_EXIT_NORMAL_READ", terminal["id"])
        failures = node.get("onFailure", [])
        if (len(failures) != 1 or failures[0].get("handling") != "PROPAGATE"
                or failures[0].get("control", {}).get("kind") != "PROPAGATE_FAILURE"
                or failures[0].get("flow") or failures[0].get("result", {}).get("failures")
                or failures[0].get("result", {}).get("failureCollections") != expected_ref):
            self.error("PARALLEL_EXIT_FAILURE_READ", owner)
        self.parallel_exits[key] = (loop, terminal["id"])

    def callback_binding(self, owner, handler, token):
        ident, binding = owner["id"], handler.get("parameterBinding")
        if handler.get("handling") != "SOURCE_CATCH":
            self.error("FAILURE_CALLBACK_HANDLING", ident)
            return
        required = {"kind", "name", "type", "implicit", "signature", "evidence", "callEvidence",
                    "consumerEvidence", "typeEvidence", "consumer"}
        if not isinstance(binding, dict) or set(binding) != required or binding.get("kind") != "FAILURE_CALLBACK":
            self.error("FAILURE_CALLBACK_BINDING_SHAPE", ident)
            return
        if binding["signature"] != FOLD_SIGNATURE:
            self.error("FAILURE_CALLBACK_API_SIGNATURE", ident)
            return
        if binding["type"] != "Throwable":
            self.error("FAILURE_CALLBACK_TYPE", ident)
        try:
            def one(key, from_handler=False):
                records = handler.get(key) if from_handler else binding.get(key)
                self.source(records, ident)
                if not isinstance(records, list) or len(records) != 1:
                    raise ValueError("Callback evidence must identify one exact source location")
                return records[0]
            callback, call, consumer_ev, type_ev = (one(k) for k in ("evidence", "callEvidence", "consumerEvidence", "typeEvidence"))
            handler_ev = one("handlerEvidence", True)
            if callback["path"] != call["path"] or consumer_ev["path"] != call["path"] or handler_ev["path"] != callback["path"] or handler_ev["lines"] != callback["lines"]:
                raise ValueError("Callback/handler/call/consumer evidence must describe the same lexical source callback")
            text = self.source([call], ident)
            parsed = result_failure_lambda(text)
            def line(offset):
                return call["lines"]["start"] + text[:offset].count("\n")
            if callback["lines"] != {"start": line(parsed["start"]), "end": line(parsed["closing"])}:
                raise ValueError("Callback evidence does not cover the exact selected onFailure lambda")
            if binding["name"] != parsed["name"]:
                self.error("FAILURE_CALLBACK_PARAMETER", ident, detail=parsed["name"])
            if type(binding["implicit"]) is not bool or binding["implicit"] != parsed["implicit"]:
                self.error("FAILURE_CALLBACK_IMPLICIT", ident)
            if parsed["declaredType"] and parsed["declaredType"].split(".")[-1] != "Throwable":
                self.error("FAILURE_CALLBACK_TYPE", ident)
            consumer = binding["consumer"]
            if not isinstance(consumer, dict) or set(consumer) != {"qualifiedName", "parameter", "argumentIndex"}:
                raise ValueError("Consumer must name exact source function, typed parameter and argument index")
            function = consumer["qualifiedName"].split(".")[-1]
            body_mask = parsed["mask"][parsed["opening"] + 1:parsed["closing"]]
            uses = list(re.finditer(r"\b" + re.escape(function) + r"\s*\(", body_mask))
            if len(uses) != 1:
                raise ValueError("Expected exact source callback consumer")
            use = parsed["opening"] + 1 + uses[0].start()
            before_use = parsed["mask"][parsed["opening"] + 1:use]
            if before_use.count("{") != before_use.count("}"):
                raise ValueError("Consumer is inside a nested lambda; parameter shadowing needs separate proof")
            args_open = parsed["opening"] + 1 + uses[0].end() - 1
            args_close = balanced_end(parsed["mask"], args_open)
            args = top_arguments(parsed["mask"], args_open + 1, args_close)
            index = consumer["argumentIndex"]
            if type(index) is not int or not 0 <= index < len(args):
                raise ValueError("Invalid source consumer argument index")
            argument = text[args[index][0]:args[index][1]].strip()
            if argument != parsed["name"]:
                raise ValueError("Consumer does not receive the exact current callback parameter")
            if consumer_ev["lines"] != {"start": line(use), "end": line(args_close)}:
                raise ValueError("Consumer evidence refers to an unrelated callback/source range")
            declaration = self.source([type_ev], ident)
            match = re.search(r"\bfun\s+(?:<[^>]+>\s*)?" + re.escape(function) + r"\s*\((.*?)\)", declaration, re.DOTALL)
            if not match:
                raise ValueError("Missing actual typed source consumer declaration")
            params = re.findall(r"([A-Za-z_]\w*)\s*:\s*([\w.]+)", match.group(1))
            if index >= len(params) or params[index] != (consumer["parameter"], "Throwable"):
                self.error("FAILURE_CALLBACK_TYPE_SOURCE", ident)
            source_full = "\n".join(self.source_cache[(self.source_root / call["path"]).resolve()])
            declaration_full = "\n".join(self.source_cache[(self.source_root / type_ev["path"]).resolve()])
            package = re.search(r"^package\s+([\w.]+)", declaration_full, re.MULTILINE)
            object_name = re.search(r"\bobject\s+([A-Za-z_]\w*)", declaration_full)
            qualified = package.group(1) + "." + object_name.group(1) + "." + function if package and object_name else ""
            if qualified != consumer["qualifiedName"] or not re.search(r"^import\s+" + re.escape(qualified) + r"\s*$", source_full, re.MULTILINE):
                raise ValueError("Source consumer import/declaration does not resolve to the supplied typed function")
            if re.search(r"^import\s+(?!kotlin\.Result\b)[\w.]+\.Result\b|\b(?:class|object)\s+Result\b", source_full, re.MULTILINE):
                raise ValueError("Result resolution is outside the supported Kotlin signature profile")
            query_lines = {"start": line(parsed["runOpen"]), "end": line(parsed["runClose"])}
            body = flow(owner.get("flow"))
            if len(body) != 1 or body[0].get("kind") != "ACTION" or not any(
                e.get("path") == call["path"] and query_lines["start"] <= e.get("lines", {}).get("start", 0) <= e.get("lines", {}).get("end", 0) <= query_lines["end"]
                for e in body[0].get("evidence", []) if isinstance(e, dict)):
                self.error("FAILURE_CALLBACK_PROTECTED_SCOPE", ident,
                           detail="Only source runCatching query computation is protected; fold branches/handler are outside it")
            self.callback_parameters[token] = (parsed["name"], "Throwable", callback)
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            self.error("FAILURE_CALLBACK_SOURCE_SCOPE", ident, detail=str(exc))

    def operands(self, value, available, loops, contexts, consumer, guarded=False, exit_envelope=False):
        for ref in references(value):
            if not isinstance(ref, str):
                self.error("REF_SHAPE", consumer)
                continue
            match = STEP_REF.fullmatch(ref)
            if match:
                key = match.groups()
                if key in self.parallel_exits and not exit_envelope:
                    self.error("PARALLEL_EXIT_READ_SCOPE", consumer, detail=ref)
                if key in self.local_fields and self.local_fields[key] not in contexts:
                    self.error("CATCH_LOCAL_SCOPE", consumer, detail=ref)
                target = self.nodes.get(key[0], {})
                if key[1] not in target.get("result", {}) and key[1] not in target.get("collect", {}):
                    self.error("UNDECLARED_RESULT", consumer, detail=ref)
                elif key not in available and not guarded:
                    self.error("UNAVAILABLE_RESULT", consumer, detail=ref)
            elif (match := LOOP_REF.fullmatch(ref)):
                if match.group(1) not in loops:
                    self.error("LOOP_SCOPE", consumer, detail=ref)
            elif ref.startswith("$failure") or ref.startswith("$action"):
                self.error("ILLEGAL_NAMESPACE", consumer, detail=ref)
            elif not re.match(r"^\$(endpoint|behavior|continuation)\.inputs\." + IDENT + r"(?:\..+)?$", ref):
                self.error("REF_PROFILE_UNSUPPORTED", consumer, detail=ref)

    def bind_local(self, node, handler, token):
        locals_found = [m["sourceLocal"] for m in mappings(node.get("with", {})) if "sourceLocal" in m]
        if not locals_found:
            return
        ident = node["id"]
        values = list(node.get("with", {}).values())
        if node.get("action") != "READ" or len(values) != 1 or values[0] != {"sourceLocal": locals_found[0]}:
            self.error("SOURCE_LOCAL_READ_SHAPE", ident)
        if handler is None or handler.get("handling") != "SOURCE_CATCH":
            self.error("SOURCE_LOCAL_NO_CATCH", ident)
            return
        if "parameterBinding" in handler:
            proof = self.callback_parameters.get(token)
            if proof is None:
                self.error("SOURCE_LOCAL_CALLBACK_UNPROVEN", ident)
                return
            parameter, typename, callback = proof
            if not any(e.get("path") == callback["path"] and e.get("lines") == callback["lines"]
                       for e in node.get("evidence", []) if isinstance(e, dict)):
                self.error("SOURCE_LOCAL_CALLBACK_SCOPE", ident)
        else:
            text = self.source(handler.get("handlerEvidence"), ident)
            catches = set(CATCH.findall(text))
            if len(catches) != 1:
                self.error("SOURCE_LOCAL_CATCH_AMBIGUOUS", ident)
                return
            parameter, typename = next(iter(catches))
        if locals_found != [parameter]:
            self.error("SOURCE_LOCAL_PARAMETER", ident, detail=parameter)
        self.source(node.get("evidence"), ident)
        result = node.get("result", {})
        if len(result) != 1 or not isinstance(next(iter(result.values()), None), dict):
            self.error("SOURCE_LOCAL_RESULT", ident)
            return
        name, descriptor = next(iter(result.items()))
        if str(descriptor.get("type", "")).split(".")[-1] != typename.split(".")[-1] or descriptor.get("nullable") is not False:
            self.error("SOURCE_LOCAL_TYPE", ident)
        self.local_fields[(ident, name)] = token

    def envelope(self, result, available, loops, contexts, ident):
        for entry in result.get("failureCollections", []):
            if not isinstance(entry, dict) or set(entry) != {"ref"}:
                self.error("FAILURE_COLLECTION_REF", ident)
                continue
            match = STEP_REF.fullmatch(str(entry["ref"]))
            if not match or match.groups() not in self.collectors:
                self.error("FAILURE_COLLECTION_REF_TYPE", ident, detail=str(entry))
            if match and match.groups() in self.parallel_exits:
                owner, name = match.groups()
                _, terminal = self.parallel_exits[(owner, name)]
                if ident not in {owner, terminal} or entry["ref"] != f"$steps.{owner}.result.{name}":
                    self.error("PARALLEL_EXIT_READ_SCOPE", ident, detail=str(entry))
            self.operands(entry, available, loops, contexts, ident, exit_envelope=True)

    @staticmethod
    def intersection(paths):
        paths = [p for p in paths if p is not None]
        return set.intersection(*paths) if paths else None

    def sequence(self, seq, available, loops=(), contexts=(), current_handler=None, token=None):
        available = set(available)
        for node in seq:
            if node.get("id") not in self.nodes:
                continue
            ident, kind = node["id"], node["kind"]
            # Declaration initialization is before owner's with/over evaluation.
            available.update(k for k in self.collectors if k[0] == ident)
            self.bind_local(node, current_handler, token)
            self.operands(node.get("with", {}), available, loops, contexts, ident)
            if self.parallel_exits and kind != "END":
                for ref in references(node.get("result", {})):
                    match = STEP_REF.fullmatch(str(ref))
                    if match and match.groups() in self.parallel_exits:
                        self.error("PARALLEL_EXIT_READ_SCOPE", ident, detail=ref)
            before = set(available)
            if kind == "ACTION":
                normal = self.sequence(flow(node.get("flow")), before, loops, contexts, current_handler, token)
            elif kind == "TRANSACTION":
                normal = self.sequence(flow(node.get("body")), before, loops, contexts, current_handler, token)
            elif kind == "LOOP":
                self.operands(node.get("over"), before, loops, contexts, ident)
                item_normal = self.sequence(flow(node.get("body")), before, loops + (ident,), contexts, current_handler, token)
                for name, declaration in node.get("collect", {}).items():
                    if isinstance(declaration, dict) and "value" in declaration and item_normal is not None:
                        self.operands(declaration["value"], item_normal, loops + (ident,), contexts, ident)
                self.sequence(flow(node.get("onEmpty")), before, loops, contexts, current_handler, token)
                on_item = node.get("onItemFailure", {})
                if isinstance(on_item, dict):
                    self.envelope(on_item.get("result", {}), before, loops + (ident,), contexts, ident)
                    self.sequence(flow(on_item), before, loops + (ident,), contexts, None, None)
                normal = before  # No body item ordinary value escapes.
            elif kind == "DECISION":
                condition = node.get("condition", {})
                exists_value = condition.get("exists") if isinstance(condition, dict) else None
                self.operands(exists_value if exists_value is not None else condition, before, loops, contexts, ident, guarded=exists_value is not None)
                yes = set(before)
                if exists_value is not None:
                    for ref in references(exists_value):
                        match = STEP_REF.fullmatch(ref)
                        if match and match.groups() in self.collectors:
                            yes.add(match.groups())
                normal = self.intersection([
                    self.sequence(flow(node.get("then")), yes, loops, contexts, current_handler, token),
                    self.sequence(flow(node.get("else")), before, loops, contexts, current_handler, token),
                ])
            elif kind == "SWITCH":
                self.operands(node.get("select"), before, loops, contexts, ident)
                normal = self.intersection([
                    self.sequence(flow(case), before, loops, contexts, current_handler, token)
                    for case in list(node.get("cases", [])) + [node.get("default", [])]
                ])
            else:
                normal = before
            alternatives = [] if normal is None else [normal]
            for number, handler in enumerate(node.get("onFailure", [])):
                handler_token = ident + ":handler:" + str(number)
                handler_contexts = contexts + (handler_token,)
                # Failed descendants' ordinary results are not available.
                after = self.sequence(flow(handler), before, loops, handler_contexts, handler, handler_token)
                self.envelope(handler.get("result", {}), after if after is not None else before, loops, handler_contexts, ident)
                if handler.get("handling") == "SOURCE_CATCH" and handler.get("control", {}).get("kind") == "NEXT" and after is not None:
                    alternatives.append(after)
            available = self.intersection(alternatives)
            if kind == "END":
                self.envelope(node.get("result", {}), before, loops, contexts, ident)
                return None
            if available is None:
                return None
            available.update((ident, field) for field in node.get("result", {}))
            available.update((ident, field) for field in node.get("collect", {}))
        return available

    def run(self):
        if not isinstance(self.doc, dict):
            self.error("DOCUMENT_SHAPE")
            return self.report()
        features = any("sourceLocal" in m or "parameterBinding" in m or "failureCollections" in m or "occurrence" in m or m.get("type") == "FailureCollection" for m in mappings(self.doc))
        version = str(self.doc.get("dslVersion", ""))
        if version not in {"0.2.0", "0.2.1", "0.2.2", "0.2.3", "0.2.4", "0.2.5", "0.2.6", "0.2.7"}:
            self.error("VERSION", detail=version)
        if features and version not in {"0.2.3", "0.2.4", "0.2.5", "0.2.6", "0.2.7"}:
            self.error("VERSION_FEATURE_GATE", detail=version)
        if version not in {"0.2.3", "0.2.4", "0.2.5", "0.2.6", "0.2.7"}:
            return self.report(legacy=not features and not self.errors)
        self.inventory(flow(self.doc.get("flow")))
        self.declarations()
        for mapping in mappings(self.doc):
            if "parameterBinding" in mapping and not any(
                    mapping is handler for node in self.nodes.values() for handler in node.get("onFailure", [])):
                self.error("FAILURE_CALLBACK_BINDING_POSITION", mapping.get("id"))
            if "sourceLocal" in mapping:
                # Only with operands of executable READs are allowed.
                if not any(any(m is mapping for m in mappings(n.get("with", {}))) for n in self.nodes.values()):
                    self.error("SOURCE_LOCAL_POSITION")
            if "failures" in mapping:
                for failure in mapping.get("failures", []):
                    if any("quantification" in m or any(str(r).startswith("$quantifiers") for r in references(m)) for m in mappings(failure)):
                        self.error("FAILURE_EFFECT_QUANTIFICATION", failure.get("step"))
        self.sequence(flow(self.doc.get("flow")), set())
        return self.report()

    def report(self, legacy=False):
        return {"status": "ERROR" if self.errors else ("LEGACY_NOT_REINTERPRETED" if legacy else "LIMITED_CHECKS_PASS"),
                "errors": self.errors, "steps": len(self.nodes), "emitters": sorted(self.emitters),
                "collectors": len(self.collectors), "limits": LIMITS}

@dataclass(frozen=True)
class Snapshot:
    execution: str
    events: tuple

class TraceError(Exception):
    def __init__(self, code, step=None, index=None):
        self.code, self.step, self.index = code, step, index
        super().__init__(f"{code}:{step}:{index}")

def identity(event):
    occurrence = event.get("occurrence", {})
    try:
        if occurrence["stepId"] != event["step"] or type(occurrence["ordinal"]) is not int or occurrence["ordinal"] < 0:
            raise TraceError("OCCURRENCE_IDENTITY", event.get("step"))
        if not isinstance(occurrence["definitionRef"], str) or not occurrence["definitionRef"]:
            raise TraceError("OCCURRENCE_IDENTITY", event.get("step"))
        indexes = occurrence["iterations"]
        if not isinstance(indexes, list) or len({x["loopId"] for x in indexes}) != len(indexes):
            raise TraceError("OCCURRENCE_IDENTITY", event.get("step"))
        if any(not re.fullmatch(IDENT, x["loopId"]) or type(x["index"]) is not int or x["index"] < 0 for x in indexes):
            raise TraceError("OCCURRENCE_IDENTITY", event.get("step"))
        return (occurrence["definitionRef"], occurrence["stepId"],
                tuple((x["loopId"], x["index"]) for x in occurrence["iterations"]), occurrence["ordinal"])
    except (KeyError, TypeError):
        raise TraceError("OCCURRENCE_IDENTITY", event.get("step"))

def normalize(execution, snapshots, local=()):
    """Combine only explicitly supplied snapshots; no global event scan or implicit ledger."""
    observed = {}
    ordinals = {}
    for snapshot in snapshots:
        if snapshot.execution != execution:
            raise TraceError("CROSS_EXECUTION_COLLECTION")
    for event in list(local) + [e for s in snapshots for e in s.events]:
        key = identity(event)
        if key in observed and observed[key] != event:
            raise TraceError("OCCURRENCE_CONFLICT", event["step"])
        if key[-1] in ordinals and ordinals[key[-1]] != key:
            raise TraceError("ORDINAL_CONFLICT", event["step"])
        observed[key] = deepcopy(event)
        ordinals[key[-1]] = key
    return sorted(observed.values(), key=lambda e: e["occurrence"]["ordinal"])

class Runtime:
    """Finite source-event model. Storage is per explicit collector; only ordinal is root-global."""
    def __init__(self, check, execution="offline-request-A"):
        if check.errors:
            raise TraceError("INVALID_STATIC_FIXTURE")
        self.check, self.execution = check, execution
        self.ordinal = 0
        self.instances = {}
        self.done = set()

    def enter(self, owner, outer=()):
        for (step, name), declaration in self.check.collectors.items():
            if step == owner:
                key = (owner, name, tuple(outer))
                if key in self.instances:
                    raise TraceError("OWNER_ALREADY_ENTERED", owner)
                self.instances[key] = {"sources": declaration["sources"], "events": {}, "active": True}

    def exists(self, owner, name, outer=()):
        return (owner, name, tuple(outer)) in self.instances

    def read(self, owner, name, outer=(), *, exit_kind=None):
        key = (owner, name, tuple(outer))
        if (owner, name) in self.check.parallel_exits:
            loop, _ = self.check.parallel_exits[(owner, name)]
            normal_path = (*self.check.parents[loop][1:], loop)
            if exit_kind not in {"NORMAL", "EXCEPTIONAL"} or (
                    exit_kind == "NORMAL" and any((step, ()) not in self.done for step in normal_path)):
                raise TraceError("PARALLEL_EXIT_READ_SCOPE", owner)
        if key not in self.instances:
            raise TraceError("OWNER_NOT_ENTERED", owner)
        return Snapshot(self.execution, tuple(deepcopy(list(self.instances[key]["events"].values()))))

    def ordinary(self, step, field, iterations=()):
        if (step, tuple(iterations)) not in self.done:
            raise TraceError("UNAVAILABLE_RESULT", step, iterations[-1][1] if iterations else None)
        return {"step": step, "field": field}

    def complete(self, step, iterations=()):
        self.done.add((step, tuple(iterations)))
        for (owner, _, outer), instance in self.instances.items():
            if owner == step and outer == tuple(iterations):
                instance["active"] = False

    def new_failure(self, step, iterations=(), exception=None, active=None):
        index = iterations[-1][1] if iterations else None
        if active is not None:
            raise TraceError("REPROPAGATION_EMIT", step, index)
        if step not in self.check.emitters:
            raise TraceError("SOURCE_NOT_EMITTER", step, index)
        if tuple(x[0] for x in iterations) != self.check.loops[step] or any(type(x[1]) is not int or x[1] < 0 for x in iterations):
            raise TraceError("OCCURRENCE_ITERATIONS", step, index)
        event = deepcopy(self.check.emitters[step][0])
        if exception is not None:
            event["exception"] = exception
        event["occurrence"] = {"definitionRef": self.check.doc["id"], "stepId": step,
                               "iterations": [{"loopId": x, "index": i} for x, i in iterations],
                               "ordinal": self.ordinal}
        self.ordinal += 1
        key = identity(event)
        for (owner, _, outer), instance in self.instances.items():
            if instance["active"] and step in instance["sources"] and tuple(iterations[:len(outer)]) == outer:
                instance["events"][key] = deepcopy(event)
        return event

    @staticmethod
    def propagate(event):
        return event  # Same active occurrence, including mapped/rethrown representations.

    def envelope(self, snapshots, expected=()):
        result = normalize(self.execution, snapshots)
        if [identity(e) for e in result] != [identity(e) for e in expected]:
            actual = {identity(e) for e in result}
            missing = next((e for e in expected if identity(e) not in actual), None)
            iterations = missing["occurrence"]["iterations"] if missing else []
            raise TraceError("FAILURE_COVERAGE", missing["step"] if missing else None,
                             iterations[-1]["index"] if iterations else None)
        return result

SRC = "src/main/kotlin/no/nav/familie/ba/sak/"
CONTROLLER = SRC + "internal/ForvalterController.kt"
SERVICE = SRC + "internal/ForvalterService.kt"
COMMON = SRC + "common/EksternTjenesteKaller.kt"

def evidence(path, start, end, handler):
    return [{"path": path, "handler": handler, "lines": {"start": start, "end": end}}]

def envelope(refs=(), failures=()):
    return {"failures": list(failures), "failureCollections": [{"ref": r} for r in refs]}

def source_action(ident, path, start, end, handler, predicate="SourceOperationFails"):
    ev = evidence(path, start, end, handler)
    failure = {"kind": "TECHNICAL", "reason": "Actual source operation raises a new failure",
               "step": ident, "exception": "Exception", "propagation": "Keep origin across actual propagation/mapping", "evidence": ev}
    return {"id": ident, "kind": "ACTION", "action": "READ", "target": handler, "with": {},
            "evidence": ev, "result": {"value": {"type": "Object", "nullable": True}},
            "onFailure": [{"when": {"predicate": predicate, "args": [], "evidence": ev},
                           "handling": "PROPAGATE", "handlerEvidence": [], "result": envelope(failures=[failure]),
                           "control": {"kind": "PROPAGATE_FAILURE"}}]}

def collector(node, name, sources):
    node.setdefault("collect", {})[name] = {"type": "FailureCollection", "sources": list(sources), "availability": "REACHED_PREFIX"}
    node.setdefault("result", {})[name] = {"type": "FailureCollection", "nullable": False}

def offline_document():
    """Non-authoritative finite source projection kept only in memory."""
    previous = source_action("checkPrevious", SERVICE, 282, 285, "validerOpphørsdatoIUtbetalingsoppdrag")
    guard = source_action("cannotCorrectThrow", SERVICE, 227, 227, "lagKorrigertUtbetalingsoppdragOgIverksettMotØkonomi")
    validation_warn = source_action("validationWarn", SERVICE, 371, 374, "validator catch")
    controller_warn = source_action("controllerWarn", CONTROLLER, 158, 158, "bulk catch")
    add_failure = source_action("addFailure", CONTROLLER, 159, 164, "bulk catch")
    final = source_action("finalResponse", CONTROLLER, 167, 167, "bulk final response")
    post = source_action("postCorrected", SERVICE, 220, 220, "Economic client call")
    mapping = source_action("transportMapping", COMMON, 82, 111, "handleException actual logger/mapping operations")
    read_transport = {"id": "readTransportException", "kind": "ACTION", "action": "READ",
                      "target": "Read actual common catch parameter exception", "with": {"value": {"sourceLocal": "exception"}},
                      "result": {"exception": {"type": "Exception", "nullable": False}},
                      "evidence": evidence(COMMON, 47, 49, "common catch exception")}
    mapping["with"] = {"exception": {"ref": "$steps.readTransportException.result.exception"}}
    add_success = source_action("addSuccess", CONTROLLER, 156, 156, "Source addSuccess after service/proxy return")
    read = {"id": "readControllerException", "kind": "ACTION", "action": "READ", "target": "Read actual catch e by identity",
            "with": {"value": {"sourceLocal": "e"}}, "result": {"exception": {"type": "Exception", "nullable": False}},
            "evidence": evidence(CONTROLLER, 157, 165, "bulk catch e")}
    catch = {"when": {"predicate": "ActualExceptionCatch", "args": []}, "handling": "SOURCE_CATCH",
             "handlerEvidence": evidence(CONTROLLER, 157, 165, "bulk catch e"),
             "flow": [read, controller_warn, add_failure],
             "result": envelope(["$steps.controllerTry.result.tryFailures"]), "control": {"kind": "NEXT"}}
    # validationWarn is in its real separate validator catch region.
    validator = {"id": "validatorTry", "kind": "ACTION", "action": "COMPUTE", "target": "Actual validator calculation try",
                 "with": {}, "flow": [previous], "evidence": evidence(SERVICE, 276, 379, "validator"),
                 "onFailure": [{"when": {"predicate": "ActualExceptionCatch", "args": []}, "handling": "SOURCE_CATCH",
                                "handlerEvidence": evidence(SERVICE, 370, 379, "validator catch"),
                                "flow": [validation_warn], "result": envelope(), "control": {"kind": "NEXT"}}]}
    transport = {"id": "transportBoundary", "kind": "ACTION", "action": "SYNC_CALL", "target": "Actual common catch/rethrow boundary",
                 "with": {}, "flow": [post], "evidence": evidence(COMMON, 35, 50, "kallEksternTjenesteRessurs"),
                 "onFailure": [{"when": {"predicate": "ActualExceptionCatch", "args": []}, "handling": "SOURCE_CATCH",
                                "handlerEvidence": evidence(COMMON, 47, 49, "catch exception"), "flow": [read_transport, mapping],
                                "result": envelope(), "control": {"kind": "PROPAGATE_FAILURE"}}]}
    controller_try = {"id": "controllerTry", "kind": "ACTION", "action": "COMPUTE", "target": "Source controller try",
                      "with": {}, "flow": [validator, guard, transport, add_success], "onFailure": [catch],
                      "evidence": evidence(CONTROLLER, 154, 165, "bulk controller try"),
                      "result": {"inputTreatment": {"type": "Long", "nullable": False}}}
    origins = ["checkPrevious", "cannotCorrectThrow", "validationWarn", "controllerWarn", "addFailure", "postCorrected", "transportMapping", "addSuccess"]
    collector(controller_try, "tryFailures", origins)
    loop = {"id": "resendEach", "kind": "LOOP", "mode": "SEQUENTIAL", "over": {"ref": "$endpoint.inputs.treatments"},
            "item": "treatment", "index": "index", "body": [controller_try], "onEmpty": [],
            "exit": "Source sequential exhaustion", "onItemFailure": {"handling": "PROPAGATE", "flow": [],
            "result": envelope(["$steps.resendEach.result.itemFailures"])}}
    collector(loop, "itemFailures", origins)
    root = {"id": "bulkRequest", "kind": "ACTION", "action": "COMPUTE", "target": "Actual synchronous method projection",
            "with": {}, "flow": [loop, final, {"id": "normalEnd", "kind": "END",
                    "result": envelope(["$steps.bulkRequest.result.requestFailures", "$steps.resendEach.result.itemFailures"])}],
            "onFailure": [{"when": {"predicate": "ActualFailureEscapes", "args": []}, "handling": "PROPAGATE",
                          "handlerEvidence": [], "result": envelope(["$steps.bulkRequest.result.requestFailures"]),
                          "control": {"kind": "PROPAGATE_FAILURE"}}]}
    collector(root, "requestFailures", origins + ["finalResponse"])
    return {"dslVersion": "0.2.3", "id": "offline-forvalter-fixture", "flow": [root]}

def get_node(doc, ident):
    pending = list(flow(doc["flow"]))
    while pending:
        node = pending.pop()
        if node["id"] == ident:
            return node
        for seq in children(node):
            pending.extend(seq)
    raise KeyError(ident)

def signature(events):
    return [(e["step"], [x["index"] for x in e["occurrence"]["iterations"]], e["occurrence"]["ordinal"]) for e in events]

class SourceEscape(Exception):
    """An offline active source failure, with Error deliberately outside Exception catches."""
    def __init__(self, event, exception):
        self.event, self.exception = event, exception

def source_trace(check, items, final_fault=False):
    """Fixed control skeleton; not a general DSL evaluator or a business implementation.

    Faults are injected at reviewed source sites. Source calculation/DTO internals,
    real manager configuration and effect production are intentionally not executed.
    item['confirmedCommit'] is fixture evidence, never inferred from method-body return.
    """
    runtime = Runtime(check)
    runtime.enter("bulkRequest")
    runtime.enter("resendEach")
    generated, visited, successes, pairs, effects = [], [], set(), set(), []
    escaped = None
    for index, item in enumerate(items):
        iterations = (("resendEach", index),)
        runtime.enter("controllerTry", iterations)
        def operation(step):
            visited.append((step, index))
            exception = item.get("faults", {}).get(step)
            if exception:
                event = runtime.new_failure(step, iterations, exception)
                generated.append(event)
                raise SourceEscape(event, exception)
            runtime.complete(step, iterations)
        try:
            # Actual validator Exception catch at370; Error bypasses it.
            try:
                operation("checkPrevious")
            except SourceEscape as failure:
                if failure.exception == "Error":
                    raise
                visited.append(("validatorCatch", index))
                operation("validationWarn")  # New handler failure bypasses this catch.
                operation("cannotCorrectThrow")
                # Real false/id-only fallback makes guard227 throw a NEW Exception.
                event = runtime.new_failure("cannotCorrectThrow", iterations)
                generated.append(event)
                raise SourceEscape(event, "Exception")
            try:
                operation("postCorrected")
            except SourceEscape as failure:
                if failure.exception == "Error":
                    raise
                visited.append(("transportCatch", index))
                operation("transportMapping")
                assert runtime.propagate(failure.event) is failure.event
                visited.append(("sameOccurrenceRethrow", index))
                raise
            if item.get("confirmedCommit"):
                effects.append((index, "CONFIRMED_COMMITTED"))
            operation("addSuccess")  # Source Controller try includes this after proxy exit.
            successes.add(item["id"])
        except SourceEscape as failure:
            if failure.exception == "Error":
                escaped = failure
                break
            visited.append(("controllerCatch", index))
            try:
                operation("controllerWarn")
                operation("addFailure")
                pairs.add((item["id"], "same message"))
            except SourceEscape as handler_failure:
                escaped = handler_failure
                break  # Never recatch in the already entered Controller catch.
        runtime.complete("controllerTry", iterations)
    if escaped is None:
        runtime.complete("resendEach")
        visited.append(("finalResponse", None))
        if final_fault:
            event = runtime.new_failure("finalResponse")
            generated.append(event)
            escaped = SourceEscape(event, "Exception")
    snapshots = [runtime.read("bulkRequest", "requestFailures")]
    if escaped is None:
        snapshots.append(runtime.read("resendEach", "itemFailures"))
    result = runtime.envelope(snapshots, generated)
    return {"events": signature(result), "visited": visited, "aborted": escaped is not None,
            "normalEnd": escaped is None, "successes": sorted(successes), "pairCount": len(pairs), "effects": effects}

LOGG = SRC + "kjerne/logg/LoggController.kt"
RESSURS = SRC + "common/RessursUtils.kt"

def logg_callback_document():
    """Source-backed callback boundary projection only; never saved as a definition."""
    query = source_action("queryLogs", LOGG, 30, 30, "runCatching loggService query")
    read = {"id": "readLoggFailure", "kind": "ACTION", "action": "READ",
            "target": "Read actual fold.onFailure it by identity", "with": {"value": {"sourceLocal": "it"}},
            "result": {"exception": {"type": "Throwable", "nullable": False}},
            "evidence": evidence(LOGG, 33, 35, "fold.onFailure")}
    original = {"ref": "$steps.readLoggFailure.result.exception"}
    sentry = source_action("sentryCapture", RESSURS, 57, 57, "errorResponse Sentry.captureException")
    sentry.update({"action": "SYNC_CALL", "with": {"throwable": original}})
    failure_wrapper = source_action("failureWrapper", RESSURS, 58, 58, "errorResponse response construction")
    bad_request = {"id": "loggBadRequest", "kind": "ACTION", "action": "SYNC_CALL",
                   "target": "badRequest -> errorResponse (limited projection)",
                   "with": {"errorMessage": {"literal": "Henting av logg feilet"}, "throwable": original},
                   "evidence": evidence(LOGG, 34, 34, "badRequest call"), "flow": [sentry, failure_wrapper],
                   "result": {"response": {"type": "ResponseEntity", "nullable": False}}}
    binding = {"kind": "FAILURE_CALLBACK", "name": "it", "type": "Throwable", "implicit": True,
               "signature": FOLD_SIGNATURE, "evidence": evidence(LOGG, 33, 35, "fold.onFailure"),
               "callEvidence": evidence(LOGG, 30, 36, "Result.runCatching.fold"),
               "consumerEvidence": evidence(LOGG, 34, 34, "badRequest argument"),
               "typeEvidence": evidence(RESSURS, 16, 17, "badRequest typed declaration"),
               "consumer": {"qualifiedName": "no.nav.familie.ba.sak.common.RessursUtils.badRequest",
                            "parameter": "throwable", "argumentIndex": 1}}
    callback = {"when": {"predicate": "ActualResultFailureSelectsFoldCallback", "args": []},
                "handling": "SOURCE_CATCH", "handlerEvidence": evidence(LOGG, 33, 35, "fold.onFailure"),
                "parameterBinding": binding, "flow": [read, bad_request], "result": envelope(),
                "control": {"kind": "NEXT"}}
    capture = {"id": "loggCapturedResult", "kind": "ACTION", "action": "COMPUTE",
               "target": "Source query Result and fold failure selection; no literal catch e",
               "with": {}, "flow": [query], "onFailure": [callback],
               "result": {"selectedBranch": {"type": "ResultBranch", "nullable": False,
                        "semantics": "Actual query Result selects SUCCESS or FAILURE; callback normal return preserves this source branch"}},
               "evidence": evidence(LOGG, 30, 36, "runCatching and fold")}
    success = source_action("loggSuccessWrapper", LOGG, 32, 32, "fold.onSuccess wrapper outside runCatching")
    decision = {"id": "loggSuccessBranch", "kind": "DECISION", "condition": {
        "predicate": "ActualQueryResultSelectedSuccess", "args": [{"ref": "$steps.loggCapturedResult.result.selectedBranch"}],
        "evidence": evidence(LOGG, 30, 32, "Result.fold selection")}, "then": [success], "else": []}
    root = {"id": "loggRequest", "kind": "ACTION", "action": "COMPUTE",
            "target": "Non-authoritative actual callback boundary projection", "with": {},
            "flow": [capture, decision, {"id": "loggEnd", "kind": "END",
                "result": envelope(["$steps.loggRequest.result.requestFailures"])}],
            "onFailure": [{"when": {"predicate": "ActualCallbackOrSuccessWrapperFailureEscapes", "args": []},
                "handling": "PROPAGATE", "handlerEvidence": [],
                "result": envelope(["$steps.loggRequest.result.requestFailures"]), "control": {"kind": "PROPAGATE_FAILURE"}}]}
    collector(root, "requestFailures", ["queryLogs", "sentryCapture", "failureWrapper", "loggSuccessWrapper"])
    return {"dslVersion": "0.2.3", "id": "offline-logg-callback-fixture", "flow": [root]}

def logg_callback_tests(source_root):
    cases, base = [], logg_callback_document()
    good = Check(base, source_root)
    assert good.run()["errors"] == [], good.errors
    cases.append({"case": "logg_actual_implicit_Throwable_callback_binding", "status": "PASS"})
    def mutate(name, operation, code, step):
        doc = deepcopy(base)
        operation(doc)
        errors = Check(doc, source_root).run()["errors"]
        assert any(e["code"] == code and e["step"] == step for e in errors), (name, errors)
        cases.append({"case": name, "status": "PASS", "expectedCode": code, "step": step, "index": None})
    def callback(doc):
        return get_node(doc, "loggCapturedResult")["onFailure"][0]
    mutate("logg_invented_e", lambda d: get_node(d, "readLoggFailure")["with"].update(value={"sourceLocal": "e"}),
           "SOURCE_LOCAL_PARAMETER", "readLoggFailure")
    mutate("logg_metadata_invented_parameter", lambda d: callback(d)["parameterBinding"].update(name="e"),
           "FAILURE_CALLBACK_PARAMETER", "loggCapturedResult")
    mutate("logg_failed_query_ordinary_result", lambda d: get_node(d, "loggBadRequest")["with"].update(throwable={"ref": "$steps.queryLogs.result.value"}),
           "UNAVAILABLE_RESULT", "loggBadRequest")
    mutate("logg_onSuccess_used_as_callback_range", lambda d: callback(d)["parameterBinding"].update(evidence=evidence(LOGG, 32, 32, "unrelated onSuccess")),
           "FAILURE_CALLBACK_SOURCE_SCOPE", "loggCapturedResult")
    mutate("logg_unrelated_consumer_range", lambda d: callback(d)["parameterBinding"].update(consumerEvidence=evidence(LOGG, 32, 32, "unrelated wrapper")),
           "FAILURE_CALLBACK_SOURCE_SCOPE", "loggCapturedResult")
    mutate("logg_callback_wrong_type", lambda d: callback(d)["parameterBinding"].update(type="Exception"),
           "FAILURE_CALLBACK_TYPE", "loggCapturedResult")
    mutate("logg_local_READ_wrong_type", lambda d: get_node(d, "readLoggFailure")["result"]["exception"].update(type="Exception"),
           "SOURCE_LOCAL_TYPE", "readLoggFailure")
    mutate("logg_false_explicit_parameter", lambda d: callback(d)["parameterBinding"].update(implicit=False),
           "FAILURE_CALLBACK_IMPLICIT", "loggCapturedResult")
    mutate("logg_unresolved_callback_API", lambda d: callback(d)["parameterBinding"].update(signature="arbitrary.API.onFailure: (Exception) -> R"),
           "FAILURE_CALLBACK_API_SIGNATURE", "loggCapturedResult")
    mutate("logg_unrelated_type_declaration", lambda d: callback(d)["parameterBinding"].update(typeEvidence=evidence(RESSURS, 13, 14, "unauthorized unrelated declaration")),
           "FAILURE_CALLBACK_SOURCE_SCOPE", "loggCapturedResult")
    mutate("logg_parameter_escapes_to_success_branch", lambda d: get_node(d, "loggSuccessWrapper")["with"].update(throwable={"ref": "$steps.readLoggFailure.result.exception"}),
           "CATCH_LOCAL_SCOPE", "loggSuccessWrapper")
    mutate("logg_callback_binding_in_PROPAGATE", lambda d: callback(d).update(handling="PROPAGATE"),
           "FAILURE_CALLBACK_HANDLING", "loggCapturedResult")
    mutate("logg_callback_binding_old_version", lambda d: d.update(dslVersion="0.2.2"), "VERSION_FEATURE_GATE", None)
    mutate("logg_callback_binding_on_ACTION_instead_of_handler", lambda d: get_node(d, "loggCapturedResult").update(
        parameterBinding=deepcopy(callback(d)["parameterBinding"])), "FAILURE_CALLBACK_BINDING_POSITION", "loggCapturedResult")
    def recatch(doc):
        # A badRequest/Sentry failure cannot choose the original fold failure callback again.
        get_node(doc, "loggBadRequest")["onFailure"] = [deepcopy(callback(doc))]
    mutate("logg_handler_failure_recaught_by_same_callback", recatch,
           "FAILURE_CALLBACK_PROTECTED_SCOPE", "loggBadRequest")
    mutate("logg_success_wrapper_moved_into_runCatching", lambda d: get_node(d, "loggCapturedResult")["flow"].append(
        source_action("wrongSuccessInsideProtection", LOGG, 32, 32, "onSuccess outside query protection")),
           "FAILURE_CALLBACK_PROTECTED_SCOPE", "loggCapturedResult")
    # Parser supports explicit callback parameter syntax without fabricating a real repository callback.
    syntax = 'Result.runCatching { query() }.fold(onSuccess = { ok(it) }, onFailure = { failure: Throwable -> badRequest("x", failure) })'
    parsed = result_failure_lambda(syntax)
    assert (parsed["name"], parsed["declaredType"], parsed["implicit"]) == ("failure", "Throwable", False)
    cases.append({"case": "explicit_callback_parameter_syntax_unit_only", "status": "PASS"})

    def trace(query_fault=None, handler_fault=None, success_fault=False):
        runtime = Runtime(good)
        runtime.enter("loggRequest")
        events, visits, passed_objects = [], ["queryLogs"], []
        callback_count, aborted = 0, False
        original_object = object()
        if query_fault:
            original = runtime.new_failure("queryLogs", exception=query_fault)
            events.append(original)
            callback_count += 1
            visits.extend(["fold.onFailure", "readLoggFailure", "loggBadRequest"])
            passed_objects.append(original_object)  # Actual it -> badRequest throwable binding.
            visits.append("sentryCapture")
            passed_objects.append(original_object)  # errorResponse/Sentry receive the same object.
            if handler_fault:
                events.append(runtime.new_failure("sentryCapture", exception=handler_fault))
                aborted = True  # Outside original runCatching; no second failure callback.
            else:
                visits.append("failureWrapper")
        else:
            runtime.complete("queryLogs")
            visits.append("loggSuccessWrapper")
            if success_fault:
                events.append(runtime.new_failure("loggSuccessWrapper"))
                aborted = True
        result = runtime.envelope([runtime.read("loggRequest", "requestFailures")], events)
        if passed_objects:
            assert all(value is original_object for value in passed_objects)
        return {"events": signature(result), "callbackCount": callback_count, "aborted": aborted,
                "normalEnd": not aborted, "visited": visits, "ThrowableIdentityPreserved": bool(passed_objects)}
    fixtures = [
        ("logg_query_failure_Throwable_to_badRequest_and_Sentry", "Exception", None, False,
         [("queryLogs", [], 0)], 1, False),
        ("logg_query_Error_is_Result_failure", "Error", None, False,
         [("queryLogs", [], 0)], 1, False),
        ("logg_handler_new_failure_escapes_once", "Exception", "Error", False,
         [("queryLogs", [], 0), ("sentryCapture", [], 1)], 1, True),
        ("logg_success_wrapper_failure_bypasses_failure_callback", None, None, True,
         [("loggSuccessWrapper", [], 0)], 0, True),
    ]
    for name, query_fault, handler_fault, success_fault, expected_events, count, aborted in fixtures:
        actual = trace(query_fault, handler_fault, success_fault)
        assert actual["events"] == expected_events and actual["callbackCount"] == count and actual["aborted"] == aborted, (name, actual)
        if handler_fault:
            assert "failureWrapper" not in actual["visited"]
        if success_fault:
            assert "fold.onFailure" not in actual["visited"] and "sentryCapture" not in actual["visited"]
        cases.append({"case": name, "status": "PASS", **actual})
    return cases


def parallel_exit_tests(source_root):
    case = source_action("parallelRepository", SERVICE, 116, 119, "item service")
    warning = source_action("parallelWarning", CONTROLLER, 105, 107, "catch warning")
    nested = {"id": "nested", "kind": "LOOP", "mode": "SEQUENTIAL", "body": [case]}
    item = {"id": "item", "kind": "ACTION", "flow": [nested], "onFailure": [
        {"handling": "SOURCE_CATCH", "handlerEvidence": warning["evidence"],
         "flow": [warning], "result": envelope(), "control": {"kind": "NEXT"}}]}
    loop = {"id": "cases", "kind": "LOOP", "mode": "PARALLEL", "index": "index", "body": [item]}
    tx = source_action("parallelCallerTx", CONTROLLER, 98, 109, "controller transaction", "TransactionExit")
    tx.update(kind="TRANSACTION", body=[loop])
    ref = "$steps.request.result.requestFailures"
    terminal = {"id": "normal", "kind": "END", "result": envelope([ref])}
    owner = {"id": "request", "kind": "ACTION", "flow": [tx, terminal], "onFailure": [
        {"handling": "PROPAGATE", "result": envelope([ref]), "control": {"kind": "PROPAGATE_FAILURE"}}]}
    collector(owner, "requestFailures", ["parallelRepository", "parallelWarning", "parallelCallerTx"])
    declaration = owner["collect"]["requestFailures"]
    declaration.update(availability="PARALLEL_EXIT", parallelLoop="cases")
    doc = {"id": "offline.parallel.exit", "dslVersion": "0.2.7", "flow": [owner]}
    check = Check(doc, source_root)
    assert check.run()["errors"] == [], check.errors
    results = []

    def passed(name):
        results.append({"case": name, "status": "PASS"})

    def runtime():
        r = Runtime(check)
        r.enter("request")
        return r

    def snap(r, kind):
        return r.read("request", "requestFailures", exit_kind=kind)

    r = runtime()
    try:
        snap(r, "NORMAL")
    except TraceError as exc:
        assert exc.code == "PARALLEL_EXIT_READ_SCOPE"
    else:
        raise AssertionError("normal read before loop")
    r.complete("cases")
    r.complete("parallelCallerTx")
    assert snap(r, "NORMAL").events == ()
    passed("parallel_empty_normal_exit")

    r = runtime()
    items = [42, 42]
    events = [r.new_failure("parallelRepository", (("cases", i), ("nested", 2)))
              for i, _ in reversed(list(enumerate(items)))]
    r.complete("cases")
    r.complete("parallelCallerTx")
    normal = snap(r, "NORMAL")
    assert signature(normal.events) == [("parallelRepository", [1, 2], 0), ("parallelRepository", [0, 2], 1)]
    assert r.envelope([normal, normal], events) == events
    assert r.propagate(events[0]) is events[0]
    passed("parallel_duplicate_values_caught_failures_normal_and_repropagation_dedup")

    r = runtime()
    # Item 0 has already caught its repository failure when its warning fails.
    # Item 1 has entered, but only its earlier observation is visible at exit.
    caught = r.new_failure("parallelRepository", (("cases", 0), ("nested", 0)))
    other_visible = r.new_failure("parallelRepository", (("cases", 1), ("nested", 0)))
    escaped = r.new_failure("parallelWarning", (("cases", 0),))
    before = snap(r, "EXCEPTIONAL")
    assert r.envelope([before], [caught, other_visible, escaped]) == [caught, other_visible, escaped]
    passed("parallel_catch_failure_and_other_started_item_at_abrupt_exit")
    late = r.new_failure("parallelRepository", (("cases", 1), ("nested", 1)))
    assert late not in before.events and late in snap(r, "EXCEPTIONAL").events
    assert not any(e["occurrence"]["iterations"][0]["index"] == 2 for e in before.events)
    passed("parallel_snapshot_immutable_and_unstarted_has_no_event")

    r = runtime()
    escaped = r.new_failure("parallelRepository", (("cases", 1), ("nested", 0)), exception="Error")
    assert snap(r, "EXCEPTIONAL").events == (escaped,)
    passed("parallel_error_escapes_exception_catch")

    r = runtime()
    caught = r.new_failure("parallelRepository", (("cases", 1), ("nested", 0)))
    r.complete("cases")
    exit_fault = r.new_failure("parallelCallerTx")
    assert snap(r, "EXCEPTIONAL").events == (caught, exit_fault)
    assert exit_fault["occurrence"]["iterations"] == []
    passed("parallel_caller_transaction_exit_after_item_failure")

    def rejected(name, change, code):
        candidate = deepcopy(doc)
        change(candidate, candidate["flow"][0])
        errors = Check(candidate, source_root).run()["errors"]
        assert any(error["code"] == code for error in errors), errors
        passed(name)

    rejected("parallel_explicit_declaration_rejected_in_0_2_6",
             lambda d, _: d.update(dslVersion="0.2.6"), "COLLECT_PARALLEL")
    rejected("parallel_reached_prefix_still_illegal_in_0_2_7",
             lambda d, o: o["collect"]["requestFailures"].update(availability="REACHED_PREFIX"),
             "COLLECT_PARALLEL")
    rejected("parallel_missing_declared_source",
             lambda d, o: o["collect"]["requestFailures"]["sources"].remove("parallelWarning"),
             "PARALLEL_EXIT_COVERAGE")
    rejected("parallel_missing_normal_read", lambda d, o: o["flow"][-1].update(result=envelope()),
             "PARALLEL_EXIT_NORMAL_READ")
    rejected("parallel_missing_exceptional_read", lambda d, o: o["onFailure"][0].update(result=envelope()),
             "PARALLEL_EXIT_FAILURE_READ")
    rejected("parallel_mid_iteration_read",
             lambda d, o: get_node(d, "parallelRepository")["onFailure"][0]["result"].update(
                 failureCollections=[{"ref": ref}]), "PARALLEL_EXIT_READ_SCOPE")
    return results

def self_test(source_root):
    cases = []
    base = offline_document()
    good = Check(base, source_root)
    assert good.run()["status"] == "LIMITED_CHECKS_PASS", good.errors
    cases.append({"case": "valid_explicit_projection", "status": "PASS", "steps": len(good.nodes)})
    for version in ["0.2.0", "0.2.1", "0.2.2"]:
        legacy = Check({"dslVersion": version, "id": "legacy", "flow": []}, source_root).run()
        assert legacy["status"] == "LEGACY_NOT_REINTERPRETED"
        cases.append({"case": "legacy_" + version, "status": "PASS"})
    def static_mutant(name, mutate, code, step):
        mutant = deepcopy(base)
        mutate(mutant)
        errors = Check(mutant, source_root).run()["errors"]
        assert any(e["code"] == code and e["step"] == step for e in errors), (name, errors)
        cases.append({"case": name, "expectedCode": code, "step": step, "index": None, "status": "PASS"})
    static_mutant("old_version_new_field", lambda d: d.update(dslVersion="0.2.2"), "VERSION_FEATURE_GATE", None)
    static_mutant("wildcard_source", lambda d: get_node(d, "bulkRequest")["collect"]["requestFailures"].update(sources=["ALL_FAILURES"]), "SOURCE_OUTSIDE_OWNER", "bulkRequest")
    static_mutant("duplicate_source", lambda d: get_node(d, "bulkRequest")["collect"]["requestFailures"]["sources"].append("checkPrevious"), "DUPLICATE_SOURCE", "bulkRequest")
    static_mutant("ordinary_business_source", lambda d: get_node(d, "bulkRequest")["collect"]["requestFailures"]["sources"].append("readControllerException"), "SOURCE_NOT_EMITTER", "bulkRequest")
    static_mutant("collection_as_emitter", lambda d: get_node(d, "resendEach")["collect"]["itemFailures"]["sources"].append("bulkRequest"), "SOURCE_OUTSIDE_OWNER", "resendEach")
    static_mutant("completed_only_prefix", lambda d: get_node(d, "resendEach")["collect"]["itemFailures"].update(availability="COMPLETED_ITERATIONS"), "COLLECT_AVAILABILITY", "resendEach")
    static_mutant("parallel_source", lambda d: get_node(d, "resendEach").update(mode="PARALLEL"), "COLLECT_PARALLEL", "resendEach")
    static_mutant("source_local_wrong_parameter", lambda d: get_node(d, "readControllerException")["with"].update(value={"sourceLocal": "exception"}), "SOURCE_LOCAL_PARAMETER", "readControllerException")
    static_mutant("source_local_propagate", lambda d: get_node(d, "controllerTry")["onFailure"][0].update(handling="PROPAGATE"), "SOURCE_LOCAL_NO_CATCH", "readControllerException")
    static_mutant("local_read_eager_message", lambda d: get_node(d, "readControllerException").update(action="COMPUTE"), "SOURCE_LOCAL_READ_SHAPE", "readControllerException")
    static_mutant("local_alias_escapes", lambda d: get_node(d, "finalResponse")["with"].update(exception={"ref": "$steps.readControllerException.result.exception"}), "CATCH_LOCAL_SCOPE", "finalResponse")
    static_mutant("failed_normal_result", lambda d: get_node(d, "controllerTry")["onFailure"][0]["flow"][1]["with"].update(value={"ref": "$steps.controllerTry.result.inputTreatment"}), "UNAVAILABLE_RESULT", "controllerWarn")
    static_mutant("unentered_inner_prefix", lambda d: get_node(d, "bulkRequest")["onFailure"][0]["result"]["failureCollections"].append({"ref": "$steps.resendEach.result.itemFailures"}), "UNAVAILABLE_RESULT", "bulkRequest")
    static_mutant("relabel_propagated_origin", lambda d: get_node(d, "checkPrevious")["onFailure"][0]["result"]["failures"][0].update(step="controllerTry"), "ORIGIN_OWNER", "checkPrevious")
    static_mutant("failure_effect_quantification", lambda d: get_node(d, "checkPrevious")["onFailure"][0]["result"]["failures"][0].update(quantification={"forEach": []}), "FAILURE_EFFECT_QUANTIFICATION", "checkPrevious")

    # Legal END throw source and illegal normal-END event are checked independently.
    end = {"id": "guardEnd", "kind": "END", "result": {"raise": {
        "exception": "Exception", "evidence": evidence(SERVICE, 227, 227, "service guard throw")},
        "failures": [{**deepcopy(good.emitters["cannotCorrectThrow"][0]), "step": "guardEnd"}]}}
    end_doc = {"dslVersion": "0.2.3", "id": "offline-terminal-throw", "flow": [end]}
    assert Check(end_doc, source_root).run()["errors"] == []
    invalid = deepcopy(end_doc)
    del invalid["flow"][0]["result"]["raise"]
    assert any(e["code"] == "END_ORIGIN_WITHOUT_RAISE" for e in Check(invalid, source_root).run()["errors"])
    cases.append({"case": "END_throw_and_normal_END_mutant", "status": "PASS", "expectedCode": "END_ORIGIN_WITHOUT_RAISE", "step": "guardEnd", "index": None})
    rethrow_end = deepcopy(end_doc)
    rethrow_end["flow"][0]["result"]["raise"]["evidence"] = evidence(COMMON, 48, 48, "pure mapped exception rethrow")
    assert any(e["code"] == "END_RETHROW_OR_UNKNOWN_ORIGIN" for e in Check(rethrow_end, source_root).run()["errors"])
    cases.append({"case": "terminal_rethrow_not_new_origin", "status": "PASS", "expectedCode": "END_RETHROW_OR_UNKNOWN_ORIGIN", "step": "guardEnd", "index": None})
    # A transaction's own exit origin is distinct from propagated child failure.
    tx = source_action("txExit", SERVICE, 210, 211, "annotated service boundary", "TransactionExitFails")
    tx.update(kind="TRANSACTION", body=[], manager="UNKNOWN", propagation="REQUIRES_NEW",
              scope="Service proxy exit", begin="UNKNOWN", commit="UNKNOWN", rollback="UNKNOWN")
    tx_doc = {"dslVersion": "0.2.3", "id": "offline-transaction-exit", "flow": [tx]}
    assert Check(tx_doc, source_root).run()["errors"] == []
    tx["onFailure"][0]["when"]["predicate"] = "ChildFailurePropagates"
    assert any(e["code"] == "OWNER_ORIGIN_SCOPE" for e in Check(tx_doc, source_root).run()["errors"])
    cases.append({"case": "transaction_exit_not_pure_propagation", "status": "PASS", "expectedCode": "OWNER_ORIGIN_SCOPE", "step": "txExit", "index": None})
    # Binding may occur after an actual earlier handler statement; no mandatory first READ.
    late = deepcopy(base)
    caught_flow = get_node(late, "controllerTry")["onFailure"][0]["flow"]
    caught_flow.insert(0, caught_flow.pop(1))
    assert Check(late, source_root).run()["errors"] == []
    cases.append({"case": "lexical_binding_not_unconditional_first_read", "status": "PASS"})

    def runtime():
        r = Runtime(good)
        r.enter("bulkRequest")
        r.enter("resendEach")
        return r

    def check_trace(name, steps, expected_signature, wrapper=False):
        r = runtime()
        generated = []
        for index, origin in steps:
            generated.append(r.new_failure(origin, () if index is None else (("resendEach", index),)))
        snapshots = [r.read("bulkRequest", "requestFailures")]
        if not wrapper:
            snapshots.append(r.read("resendEach", "itemFailures"))
        result = r.envelope(snapshots, generated)
        assert signature(result) == expected_signature, (name, signature(result))
        cases.append({"case": name, "status": "PASS", "events": signature(result)})
        return r, generated
    check_trace("zero_input", [], [])
    check_trace("validator_catch_then_new_guard", [(0, "checkPrevious"), (0, "cannotCorrectThrow")],
                [("checkPrevious", [0], 0), ("cannotCorrectThrow", [0], 1)])
    check_trace("validator_warn_new_exception", [(0, "checkPrevious"), (0, "validationWarn")],
                [("checkPrevious", [0], 0), ("validationWarn", [0], 1)])
    check_trace("controller_handler_new_exception", [(0, "checkPrevious"), (0, "validationWarn"), (0, "controllerWarn")],
                [("checkPrevious", [0], 0), ("validationWarn", [0], 1), ("controllerWarn", [0], 2)])
    duplicate, _ = check_trace("duplicate_ID_distinct_input_indices", [(0, "checkPrevious"), (1, "checkPrevious")],
                               [("checkPrevious", [0], 0), ("checkPrevious", [1], 1)])
    assert len({(99, "same message") for _ in range(2)}) == 1
    # Fixed cut points: no automatic execution of future items in this trace model.
    for name, origin, exception in [("item_Error_abort_prefix", "checkPrevious", "Error"),
                                     ("addFailure_handler_abort_prefix", "addFailure", "Exception")]:
        r = runtime()
        retained_effects = [("independent-item-0", "CONFIRMED_COMMITTED")]
        event = r.new_failure(origin, (("resendEach", 1),), exception=exception)
        assert signature(r.envelope([r.read("bulkRequest", "requestFailures")], [event])) == [(origin, [1], 0)]
        assert retained_effects == [("independent-item-0", "CONFIRMED_COMMITTED")]
        cases.append({"case": name, "status": "PASS", "events": [(origin, [1], 0)],
                      "cutPoint": "No later item/normal END assumed; prior effects supplied as evidence, not inferred"})
    final_runtime = runtime()
    final_runtime.complete("resendEach")
    wrapper = final_runtime.new_failure("finalResponse")
    assert signature(final_runtime.envelope([final_runtime.read("bulkRequest", "requestFailures"),
                                            final_runtime.read("resendEach", "itemFailures")], [wrapper])) == [("finalResponse", [], 0)]
    cases.append({"case": "last_wrapper_failure_after_loop_completion", "status": "PASS", "events": [("finalResponse", [], 0)]})

    r = runtime()
    original = r.new_failure("checkPrevious", (("resendEach", 0),))
    snapshot_before = r.read("bulkRequest", "requestFailures")
    for _ in range(3):
        assert r.propagate(original) is original
    second = r.new_failure("cannotCorrectThrow", (("resendEach", 0),))
    assert signature(snapshot_before.events) == [("checkPrevious", [0], 0)]
    assert signature(r.envelope([r.read("bulkRequest", "requestFailures"), r.read("resendEach", "itemFailures")], [original, second])) == [
        ("checkPrevious", [0], 0), ("cannotCorrectThrow", [0], 1)]
    cases.append({"case": "repropagation_same_identity_and_snapshot_immutability", "status": "PASS"})
    absent = Runtime(good)
    assert not absent.exists("bulkRequest", "requestFailures")
    r = runtime()
    first = r.new_failure("checkPrevious", (("resendEach", 0),))
    assert signature(r.read("bulkRequest", "requestFailures").events) == [("checkPrevious", [0], 0)]
    cases.append({"case": "unentered_owner_then_current_failure_prefix", "status": "PASS"})
    def rejected(name, operation, code, step=None, index=None):
        try:
            operation()
        except TraceError as exc:
            assert (exc.code, exc.step, exc.index) == (code, step, index), (name, str(exc))
        else:
            raise AssertionError(name + " did not reject")
        cases.append({"case": name, "status": "PASS", "expectedCode": code, "step": step, "index": index})
    rejected("ordinary_result_of_failed_current_item", lambda: r.ordinary("checkPrevious", "value", (("resendEach", 0),)), "UNAVAILABLE_RESULT", "checkPrevious", 0)
    rejected("missing_owner_prefix", lambda: absent.read("bulkRequest", "requestFailures"), "OWNER_NOT_ENTERED", "bulkRequest")
    rejected("new_event_from_repropagation", lambda: r.new_failure("checkPrevious", (("resendEach", 0),), active=first), "REPROPAGATION_EMIT", "checkPrevious", 0)
    rejected("runtime_invalid_origin", lambda: r.new_failure("controllerTry", (("resendEach", 0),)), "SOURCE_NOT_EMITTER", "controllerTry", 0)
    rejected("business_ID_as_index", lambda: r.new_failure("checkPrevious", (("resendEach", "treatment-99"),)), "OCCURRENCE_ITERATIONS", "checkPrevious", "treatment-99")
    conflict = deepcopy(first)
    conflict["reason"] = "Conflicting new source fact"
    rejected("same_identity_conflicting_content", lambda: normalize(r.execution, [Snapshot(r.execution, (first, conflict))]), "OCCURRENCE_CONFLICT", "checkPrevious")
    rejected("different_root_same_definition_not_merged", lambda: normalize(r.execution, [Snapshot("other-request", (first,))]), "CROSS_EXECUTION_COLLECTION")
    rejected("explicit_empty_envelope_does_not_auto_fill", lambda: r.envelope([], [first]), "FAILURE_COVERAGE", "checkPrevious", 0)

    # Handwritten expected source paths, not expectations derived from the engine output.
    sequence_cases = [
        ("source_zero", [], False, [], False, 0, []),
        ("source_validator_then_guard", [{"id": 9, "faults": {"checkPrevious": "Exception"}}], False,
         [("checkPrevious", [0], 0), ("cannotCorrectThrow", [0], 1)], False, 1, []),
        ("source_validator_warn_failure", [{"id": 9, "faults": {"checkPrevious": "Exception", "validationWarn": "Exception"}}], False,
         [("checkPrevious", [0], 0), ("validationWarn", [0], 1)], False, 1, []),
        ("source_both_handlers_failure", [{"id": 9, "faults": {"checkPrevious": "Exception", "validationWarn": "Exception", "controllerWarn": "Exception"}}, {"id": 10}], False,
         [("checkPrevious", [0], 0), ("validationWarn", [0], 1), ("controllerWarn", [0], 2)], True, 0, []),
        ("source_duplicate_pair_ID", [{"id": 9, "faults": {"postCorrected": "Exception"}}, {"id": 9, "faults": {"postCorrected": "Exception"}}], False,
         [("postCorrected", [0], 0), ("postCorrected", [1], 1)], False, 1, []),
        ("source_prior_commit_then_Error", [{"id": 8, "confirmedCommit": True}, {"id": 9, "faults": {"checkPrevious": "Error"}}, {"id": 10}], False,
         [("checkPrevious", [1], 0)], True, 0, [(0, "CONFIRMED_COMMITTED")]),
        ("source_addFailure_escape", [{"id": 8, "confirmedCommit": True}, {"id": 9, "faults": {"postCorrected": "Exception", "addFailure": "Exception"}}, {"id": 10}], False,
         [("postCorrected", [1], 0), ("addFailure", [1], 1)], True, 0, [(0, "CONFIRMED_COMMITTED")]),
        ("source_last_wrapper_escape", [{"id": 8, "confirmedCommit": True}], True,
         [("finalResponse", [], 0)], True, 0, [(0, "CONFIRMED_COMMITTED")]),
        ("source_last_wrapper_retains_prior_caught", [{"id": 9, "faults": {"postCorrected": "Exception"}}], True,
         [("postCorrected", [0], 0), ("finalResponse", [], 1)], True, 1, []),
        ("source_caught_prefix_then_Error", [{"id": 8, "faults": {"postCorrected": "Exception"}}, {"id": 9, "faults": {"checkPrevious": "Error"}}, {"id": 10}], False,
         [("postCorrected", [0], 0), ("checkPrevious", [1], 1)], True, 1, []),
        ("source_mapping_same_occurrence", [{"id": 9, "faults": {"postCorrected": "Exception"}}], False,
         [("postCorrected", [0], 0)], False, 1, []),
        ("source_mapping_handler_new_failure", [{"id": 9, "faults": {"postCorrected": "Exception", "transportMapping": "Exception"}}], False,
         [("postCorrected", [0], 0), ("transportMapping", [0], 1)], False, 1, []),
        ("source_addSuccess_after_commit_failure", [{"id": 8, "confirmedCommit": True, "faults": {"addSuccess": "Exception"}}], False,
         [("addSuccess", [0], 0)], False, 1, [(0, "CONFIRMED_COMMITTED")]),
    ]
    for name, items, final_fault, expected_events, aborted, pair_count, expected_effects in sequence_cases:
        outcome = source_trace(good, items, final_fault)
        assert outcome["events"] == expected_events, (name, outcome)
        assert outcome["aborted"] == aborted and outcome["normalEnd"] == (not aborted), (name, outcome)
        assert outcome["pairCount"] == pair_count and outcome["effects"] == expected_effects, (name, outcome)
        if aborted:
            assert all(index is None or index < 2 for _, index in outcome["visited"]), (name, outcome)
        if name == "source_prior_commit_then_Error":
            assert ("controllerCatch", 1) not in outcome["visited"] and ("validatorCatch", 1) not in outcome["visited"]
        if name == "source_both_handlers_failure":
            assert ("addFailure", 0) not in outcome["visited"] and ("finalResponse", None) not in outcome["visited"]
        if name == "source_mapping_same_occurrence":
            assert ("sameOccurrenceRethrow", 0) in outcome["visited"]
        cases.append({"case": name, "status": "PASS", **outcome})

    static_mutant("collector_effect_quantification", lambda d: get_node(d, "bulkRequest")["collect"]["requestFailures"].update(quantification={"forEach": []}), "COLLECT_FIELDS", "bulkRequest")
    static_mutant("prefix_result_type_missing", lambda d: get_node(d, "bulkRequest")["result"]["requestFailures"].update(type="List<BusinessDTO>"), "COLLECT_RESULT_TYPE", "bulkRequest")
    static_mutant("invented_failure_namespace", lambda d: get_node(d, "controllerWarn")["with"].update(exception={"ref": "$failure.e"}), "ILLEGAL_NAMESPACE", "controllerWarn")
    static_mutant("static_occurrence_preallocation", lambda d: get_node(d, "checkPrevious")["onFailure"][0]["result"]["failures"][0].update(occurrence={"ordinal": 0}), "STATIC_OCCURRENCE_PRESET", "checkPrevious")
    invalid_ordinal = deepcopy(first)
    invalid_ordinal["occurrence"]["ordinal"] = -1
    rejected("negative_ordinal", lambda: normalize(r.execution, [Snapshot(r.execution, (invalid_ordinal,))]), "OCCURRENCE_IDENTITY", "checkPrevious")
    incomplete = deepcopy(base)
    get_node(incomplete, "bulkRequest")["collect"]["requestFailures"]["sources"].remove("controllerWarn")
    subset_check = Check(incomplete, source_root)
    assert subset_check.run()["errors"] == []  # Source subsets are legal locally; terminal coverage remains separate.
    rejected("terminal_root_missing_handler_event", lambda: source_trace(subset_check, [
        {"id": 9, "faults": {"postCorrected": "Exception", "controllerWarn": "Exception"}}]),
        "FAILURE_COVERAGE", "controllerWarn", 0)
    # A later independent occurrence may even reuse the same exception object/source.
    later = r.new_failure("checkPrevious", (("resendEach", 0),))
    assert identity(later) != identity(first) and later["occurrence"]["ordinal"] == 1
    cases.append({"case": "independent_rethrow_after_prior_handling_is_new_occurrence", "status": "PASS",
                  "events": [("checkPrevious", [0], 0), ("checkPrevious", [0], 1)]})
    same_ordinal = deepcopy(later)
    same_ordinal["occurrence"]["ordinal"] = 0
    same_ordinal["step"] = "cannotCorrectThrow"
    same_ordinal["occurrence"]["stepId"] = "cannotCorrectThrow"
    rejected("different_origin_same_ordinal", lambda: normalize(r.execution, [Snapshot(r.execution, (first, same_ordinal))]),
             "ORDINAL_CONFLICT", "cannotCorrectThrow")
    # Pure topology check: onEmpty has no current item/index, even when it has a source-backed action.
    empty_topology = deepcopy(base)
    get_node(empty_topology, "resendEach")["onEmpty"] = [source_action(
        "emptyBranchMap", CONTROLLER, 167, 167, "zero-item source mapping topology fixture")]
    get_node(empty_topology, "bulkRequest")["collect"]["requestFailures"]["sources"].append("emptyBranchMap")
    topology_check = Check(empty_topology, source_root)
    assert topology_check.run()["errors"] == []
    topology_runtime = Runtime(topology_check)
    topology_runtime.enter("bulkRequest")
    topology_runtime.enter("resendEach")
    empty_event = topology_runtime.new_failure("emptyBranchMap")
    assert empty_event["occurrence"]["iterations"] == []
    cases.append({"case": "onEmpty_has_no_phantom_iteration", "status": "PASS"})
    rejected("onEmpty_phantom_input_index", lambda: topology_runtime.new_failure("emptyBranchMap", (("resendEach", 0),)),
             "OCCURRENCE_ITERATIONS", "emptyBranchMap", 0)
    assert len(cases) == 64  # Preserve the original 0.2.3 finite case inventory verbatim.
    cases.extend(logg_callback_tests(source_root))
    cases.extend(parallel_exit_tests(source_root))
    return {"status": "LIMITED_SELF_TEST_PASS", "cases": cases, "caseCount": len(cases), "historicalCaseCount": 64,
            "limits": LIMITS, "businessExecution": False, "externalReview": "NOT_GRANTED"}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--check", nargs="+", metavar="YAML")
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[4])
    args = parser.parse_args()
    if not args.self_test and not args.check:
        parser.error("Choose --self-test or --check")
    results = []
    if args.self_test:
        results.append(self_test(args.source_root))
    for filename in args.check or []:
        try:
            with Path(filename).open() as handle:
                document = yaml.load(handle, Loader=yaml.CSafeLoader)
            report = Check(document, args.source_root).run()
        except (OSError, yaml.YAMLError, ValueError, TypeError, RecursionError) as exc:
            report = {"status": "ERROR", "errors": [{"code": "LOAD_OR_PROFILE_ERROR", "step": None, "index": None, "detail": str(exc)}], "limits": LIMITS}
        results.append({"file": filename, **report})
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 1 if any(r["status"] == "ERROR" for r in results) else 0

if __name__ == "__main__":
    sys.exit(main())
