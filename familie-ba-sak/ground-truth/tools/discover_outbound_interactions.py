#!/usr/bin/env python3
"""Build an independent syntax-level census of outbound-boundary candidates.

Candidates include direct HTTP/GraphQL/RPC calls, local client-wrapper calls,
message publication, in-process events, and persisted asynchronous tasks.  The
scanner does not guess the authoritative remote service or Behavior membership.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, asdict, replace
from pathlib import Path
from typing import Iterable

import yaml

from source_analysis import source_model


SOURCE_SUFFIXES = {".kt", ".java"}
KOTLIN_FUN = re.compile(r"\b(?:override\s+)?(?:suspend\s+)?fun\s+(?P<name>`[^`]+`|[A-Za-z_À-ž][\wÀ-ž]*)\s*\(")
JAVA_METHOD = re.compile(
    r"\b(?:public|private|protected)\s+(?:static\s+)?(?:final\s+)?[\w<>,.?\[\]À-ž]+\s+"
    r"(?P<name>[A-Za-z_À-ž][\wÀ-ž]*)\s*\("
)
CLASS_DECLARATION = re.compile(r"\b(?:class|object|interface)\s+(?P<name>[A-Za-z_À-ž][\wÀ-ž]*)")
DIRECT_HTTP = re.compile(
    r"\b(?P<receiver>(?:[A-Za-z_À-ž][\wÀ-ž.]*?)?(?:restTemplate|restOperations|webClient|integrasjonClient|httpClient)[\wÀ-ž.]*)"
    r"\.(?P<method>exchange|getForObject|getForEntity|postForObject|postForEntity|execute|get|post|put|patch|delete)\s*\("
)
CLIENT_CALL = re.compile(
    r"\b(?P<receiver>[A-Za-z_À-ž][\wÀ-ž.]*(?:Klient|klient|Client|client|Producer|producer)[\wÀ-ž.]*)"
    r"\.(?P<method>[A-Za-z_À-ž][\wÀ-ž]*)\s*\("
)
SERVICE_CALL = re.compile(
    r"\b(?P<receiver>[A-Za-z_À-ž][\wÀ-ž.]*(?:Service|service)[\wÀ-ž.]*)"
    r"\.(?P<method>[A-Za-z_À-ž][\wÀ-ž]*)\s*\("
)
MESSAGE_PUBLISH = re.compile(
    r"\b(?P<receiver>[\wÀ-ž.]*kafka[\wÀ-ž]*template[\wÀ-ž.]*)"
    r"\.(?P<method>send[A-Za-z_À-ž\w]*|publish[A-Za-z_À-ž\w]*)\s*\(",
    re.IGNORECASE,
)
PERSISTENT_TASK = re.compile(
    r"\b(?P<receiver>(?:[A-Za-z_À-ž][\wÀ-ž.]*?)?(?:taskRepository|taskService|TaskRepository|TaskService)[\wÀ-ž.]*)"
    r"\.(?P<method>save|saveAll|insert|persist)\s*\("
)
IN_PROCESS_EVENT = re.compile(
    r"\b(?P<receiver>(?:[A-Za-z_À-ž][\wÀ-ž.]*?)?(?:applicationEventPublisher|eventPublisher)[\wÀ-ž.]*)"
    r"\.(?P<method>publishEvent|publish)\s*\("
)
DECLARED_CLIENT = re.compile(r"@FeignClient\b|\b(?:RestOperations|RestTemplate|WebClient|GraphQlClient)\b")
INHERITED_HTTP_HELPER = re.compile(
    r"\b(?P<method>exchange|getForObject|getForEntity|postForObject|postForEntity|putForEntity|deleteForEntity|postForLocation|execute)"
    r"\s*(?:<[^>]+>)?\s*\("
)


@dataclass(frozen=True)
class Candidate:
    id: str
    candidateKind: str
    transportHint: str
    receiver: str
    operationHint: str
    boundaryStrength: str
    evidencePath: str
    symbol: str
    line: int
    snippet: str
    semanticBoundaryKey: str | None = None
    taskTypeHint: str | None = None
    disposition: str = "UNCLASSIFIED"
    reviewStatus: str = "UNREVIEWED"


def slug(value: str) -> str:
    replacements = {"Ø": "O", "ø": "o", "Å": "A", "å": "a", "Æ": "Ae", "æ": "ae"}
    for source, target in replacements.items():
        value = value.replace(source, target)
    return re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()


def evidence_path(path: Path, source_root: Path) -> str:
    repository_root = source_root.parent if source_root.name == "src" else source_root
    return path.relative_to(repository_root).as_posix()


def nearest_symbol(lines: list[str], line_index: int) -> str:
    for index in range(line_index, -1, -1):
        line = lines[index]
        for pattern in (KOTLIN_FUN, JAVA_METHOD):
            match = pattern.search(line)
            if match:
                return match.group("name").strip("`")
    for line in lines:
        match = CLASS_DECLARATION.search(line)
        if match:
            return match.group("name")
    return "file"


def candidate_id(kind: str, relative: str, line: int, operation: str) -> str:
    stem = relative.removesuffix(Path(relative).suffix)
    return f"oic.{slug(kind)}.{slug(stem)}.{line}.{slug(operation)}"


def clean_snippet(line: str) -> str:
    return " ".join(line.strip().split())[:240]


def matches_for_line(line: str, *, has_rest_boundary: bool) -> Iterable[tuple[str, str, str, re.Match[str] | tuple[str, str]]]:
    if match := PERSISTENT_TASK.search(line):
        yield "PERSISTENT_TASK", "PERSISTENT_TASK", "DIRECT", match
    if match := MESSAGE_PUBLISH.search(line):
        yield "MESSAGE_PUBLISH", "KAFKA", "DIRECT", match
    if match := IN_PROCESS_EVENT.search(line):
        yield "IN_PROCESS_EVENT", "IN_PROCESS_EVENT", "DIRECT", match
    if match := DIRECT_HTTP.search(line):
        yield "DIRECT_REMOTE_CALL", "REST", "DIRECT", match
    elif has_rest_boundary and (match := INHERITED_HTTP_HELPER.search(line)):
        yield "DIRECT_REMOTE_CALL", "REST", "DIRECT", ("this", match.group("method"))
    if match := CLIENT_CALL.search(line):
        receiver = match.group("receiver")
        if not any(token in receiver.lower() for token in ("resttemplate", "restoperations", "webclient", "httpclient", "eventpublisher")):
            yield "LOCAL_CLIENT_CALL", "UNRESOLVED", "WRAPPER_CALL", match
    if match := SERVICE_CALL.search(line):
        yield "POTENTIAL_WRAPPER_CALL", "UNRESOLVED", "WRAPPER_CALL", match


def scan_file(path: Path, source_root: Path) -> list[Candidate]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return []
    lines = text.splitlines()
    relative = evidence_path(path, source_root)
    has_rest_boundary = any(token in text for token in ("AbstractRestClient", "RestOperations", "RestTemplate", "WebClient"))
    candidates: list[Candidate] = []
    seen: set[tuple[str, int, str, str]] = set()
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("*") or stripped.startswith("import "):
            continue
        for kind, transport, strength, match in matches_for_line(line, has_rest_boundary=has_rest_boundary):
            if isinstance(match, tuple):
                receiver, operation = match
            else:
                receiver = match.group("receiver")
                operation = match.group("method")
            identity = (kind, index + 1, receiver, operation)
            if identity in seen:
                continue
            seen.add(identity)
            candidates.append(
                Candidate(
                    id=candidate_id(kind, relative, index + 1, operation),
                    candidateKind=kind,
                    transportHint=transport,
                    receiver=receiver,
                    operationHint=operation,
                    boundaryStrength=strength,
                    evidencePath=relative,
                    symbol=nearest_symbol(lines, index),
                    line=index + 1,
                    snippet=clean_snippet(line),
                )
            )
        if DECLARED_CLIENT.search(line) and ("class " in line or "interface " in line or "@FeignClient" in line):
            symbol = nearest_symbol(lines, index)
            kind = "DECLARED_REMOTE_CLIENT"
            identity = (kind, index + 1, symbol, "declaration")
            if identity not in seen:
                seen.add(identity)
                candidates.append(
                    Candidate(
                        id=candidate_id(kind, relative, index + 1, symbol),
                        candidateKind=kind,
                        transportHint="UNRESOLVED",
                        receiver=symbol,
                        operationHint="client-declaration",
                        boundaryStrength="DECLARATION",
                        evidencePath=relative,
                        symbol=symbol,
                        line=index + 1,
                        snippet=clean_snippet(line),
                    )
                )
    return candidates


def candidate_evidence(candidate: Candidate) -> str:
    return f"{candidate.evidencePath}#{candidate.symbol}"


def infer_task_type(candidate: Candidate, project_root: Path) -> str | None:
    if candidate.candidateKind != "PERSISTENT_TASK":
        return None
    try:
        text = (project_root / candidate.evidencePath).read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    line = text.splitlines()[candidate.line - 1] if candidate.line <= len(text.splitlines()) else candidate.snippet
    argument_match = re.search(r"\.\s*(?:save|saveAll|insert|persist)\s*\(\s*([A-Za-z_À-ž][\wÀ-ž.]*)", line)
    argument = argument_match.group(1) if argument_match else ""
    if ".opprettTask" in line or ".lagTask" in line:
        factory = re.search(r"([A-Z][A-Za-z0-9_À-ž]*)\.(?:opprettTask\w*|lagTask)\s*\(", line)
        if factory:
            return factory.group(1)
    if argument:
        prefix = "\n".join(text.splitlines()[: candidate.line])
        assignment = list(re.finditer(rf"\b(?:val|var)\s+{re.escape(argument)}\s*=", prefix))
        if assignment:
            segment = prefix[assignment[-1].start() :]
            task_type = re.search(r"\btype\s*=\s*([A-Za-z_À-ž][\wÀ-ž.]*)", segment)
            if task_type:
                return task_type.group(1).removesuffix(".TASK_STEP_TYPE")
            constructor = re.search(r"([A-Z][A-Za-z0-9_À-ž]*)\.(?:opprettTask\w*|lagTask)\s*\(", segment)
            if constructor:
                return constructor.group(1)
    return None


def add_semantic_boundary_keys(candidates: list[Candidate], project_root: Path) -> list[Candidate]:
    model = source_model(str(project_root.resolve()))
    direct = [
        candidate
        for candidate in candidates
        if candidate.candidateKind in {"DIRECT_REMOTE_CALL", "MESSAGE_PUBLISH", "IN_PROCESS_EVENT"}
    ]
    output: list[Candidate] = []
    for candidate in candidates:
        task_type = infer_task_type(candidate, project_root)
        if task_type:
            output.append(replace(candidate, semanticBoundaryKey=f"persistent-task:{slug(task_type)}", taskTypeHint=task_type))
            continue
        if candidate in direct:
            key = f"transport:{slug(candidate.evidencePath)}:{slug(candidate.symbol)}:{slug(candidate.operationHint)}"
            output.append(replace(candidate, semanticBoundaryKey=key))
            continue
        if candidate.candidateKind in {"LOCAL_CLIENT_CALL", "POTENTIAL_WRAPPER_CALL"}:
            reachable: list[tuple[int, Candidate]] = []
            exact_boundaries = [boundary for boundary in direct if boundary.symbol == candidate.operationHint]
            candidate_boundaries = exact_boundaries
            if not candidate_boundaries and candidate.candidateKind == "LOCAL_CLIENT_CALL":
                candidate_boundaries = direct
            for boundary in candidate_boundaries:
                path = model.path([candidate_evidence(candidate)], candidate_evidence(boundary), max_depth=8)
                if path:
                    reachable.append((len(path), boundary))
            if reachable:
                boundary = min(reachable, key=lambda item: (item[0], item[1].id))[1]
                key = f"transport:{slug(boundary.evidencePath)}:{slug(boundary.symbol)}:{slug(boundary.operationHint)}"
                output.append(replace(candidate, candidateKind="LOCAL_CLIENT_CALL", semanticBoundaryKey=key))
                continue
            if candidate.candidateKind == "POTENTIAL_WRAPPER_CALL":
                continue
        output.append(candidate)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path, help="project src directory")
    parser.add_argument("output", type=Path)
    parser.add_argument("--project-id", default=None)
    args = parser.parse_args()

    source_root = args.source_root.resolve()
    scan_root = source_root / "main" if (source_root / "main").is_dir() else source_root
    files = sorted(path for path in scan_root.rglob("*") if path.suffix in SOURCE_SUFFIXES)
    candidates = [candidate for path in files for candidate in scan_file(path, source_root)]
    project_root = source_root.parent if source_root.name == "src" else source_root
    candidates = add_semantic_boundary_keys(candidates, project_root)
    candidates.sort(key=lambda item: (item.evidencePath, item.line, item.candidateKind, item.id))
    by_kind: dict[str, int] = {}
    for candidate in candidates:
        by_kind[candidate.candidateKind] = by_kind.get(candidate.candidateKind, 0) + 1

    document = {
        "censusVersion": "1.0",
        "projectId": args.project_id or source_root.parent.name,
        "status": "SOURCE_INVENTORY",
        "sourceScope": {
            "root": "src",
            "scannedRoot": scan_root.relative_to(source_root.parent).as_posix(),
            "rule": "Syntax-only outbound-boundary candidates with source-derived wrapper/transport and task-type grouping; no prior Behavior, DSL, prompt, skill, or annotation output was read.",
        },
        "reviewPolicy": {
            "semanticClassificationGenerated": False,
            "note": "Wrapper and direct-boundary candidates may converge on one Interaction but every candidate needs a censusRefs adjudication.",
        },
        "summary": {"total": len(candidates), "byKind": dict(sorted(by_kind.items())), "unclassified": len(candidates)},
        "outboundInteractionCandidates": [asdict(candidate) for candidate in candidates],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(yaml.safe_dump(document, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")


if __name__ == "__main__":
    main()
