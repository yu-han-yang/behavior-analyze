#!/usr/bin/env python3
"""Scope-driven Kotlin/Java syntax candidate frontend.

This module deliberately stops at syntax and source resolution. It does not assign
business outcomes, transaction dispositions, or review judgments.
"""

from __future__ import annotations

import argparse
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import yaml


SNAPSHOT_ALGORITHM = "sha256(sorted(relativePath + NUL + fileSha256 + newline))"
CONTROL_WORDS = {
    "if", "for", "while", "when", "catch", "switch", "return", "throw", "try",
    "super", "this", "synchronized",
}
LANGUAGE_CALLS = {
    "also", "apply", "buildList", "emptyList", "emptyMap", "filter", "first",
    "firstOrNull", "flatMap", "forEach", "getOrElse", "getOrNull", "isNullOrEmpty",
    "let", "listOf", "map", "mapOf", "mutableListOf", "mutableMapOf", "orEmpty",
    "require", "requireNotNull", "run", "runCatching", "sequenceOf", "setOf",
    "single", "takeIf", "toList", "toMap", "use", "with",
}
READ_VERBS = ("find", "get", "hent", "read", "load", "exists", "count", "lookup", "finn")
WRITE_VERBS = ("save", "lagre", "delete", "slett", "update", "oppdater", "insert", "persist")


@dataclass(frozen=True)
class Declaration:
    source_path: str
    package_name: str
    owner: str
    name: str
    symbol: str
    start_line: int
    start_column: int
    end_line: int
    body: str


def _sha256(value: str | bytes) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def _remove_comments(text: str) -> str:
    def block(match: re.Match[str]) -> str:
        value = match.group(0)
        return "".join("\n" if char == "\n" else " " for char in value)

    text = re.sub(r"/\*.*?\*/", block, text, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", text)


def normalize_semantic_snippet(value: str) -> str:
    return re.sub(r"\s+", " ", _remove_comments(value)).strip()


def stable_candidate_id(
    sourcePath: str,
    enclosingSymbol: str,
    sourceRange: dict,
    syntacticRole: str,
) -> str:
    start = sourceRange["start"]
    end = sourceRange["end"]
    material = (
        f"{sourcePath}\0{enclosingSymbol}\0"
        f"{start['line']}:{start['column']}-{end['line']}:{end['column']}\0"
        f"{syntacticRole}"
    )
    return "candidate." + _sha256(material)[:24]


def _source_files(project_root: Path, scope: dict) -> list[Path]:
    boundary = scope["scanBoundary"]
    suffixes = set(scope["allowedSourceSuffixes"])
    excluded = tuple(boundary.get("excludePrefixes", []))
    result: set[Path] = set()
    for prefix in boundary["includePrefixes"]:
        base = project_root / prefix
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in suffixes:
                continue
            relative = path.relative_to(project_root).as_posix()
            if any(relative.startswith(value) for value in excluded):
                continue
            result.add(path)
    return sorted(result)


def source_snapshot(project_root: Path) -> dict:
    source_root = project_root / "src"
    files = sorted(path for path in source_root.rglob("*") if path.is_file())
    digest = hashlib.sha256()
    for path in files:
        relative = path.relative_to(project_root).as_posix()
        file_hash = _sha256(path.read_bytes())
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(file_hash.encode("ascii"))
        digest.update(b"\n")
    return {
        "algorithm": SNAPSHOT_ALGORITHM,
        "treeHash": digest.hexdigest(),
        "fileCount": len(files),
    }


def _matching_brace(text: str, opening: int) -> int:
    depth = 0
    in_string = False
    escaped = False
    for index in range(opening, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
    return len(text) - 1


def _line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _declarations(path: Path, project_root: Path) -> list[Declaration]:
    raw = path.read_text(encoding="utf-8")
    text = _remove_comments(raw)
    package_match = re.search(r"(?m)^\s*package\s+([\w.]+)", text)
    package_name = package_match.group(1) if package_match else ""
    classes: list[tuple[int, int, str]] = []
    class_pattern = re.compile(r"\b(?:class|interface|object|enum\s+class)\s+([A-Za-z_]\w*)")
    for match in class_pattern.finditer(text):
        opening = text.find("{", match.end())
        if opening >= 0:
            classes.append((match.start(), _matching_brace(text, opening), match.group(1)))

    patterns = [
        re.compile(
            r"(?m)^[ \t]*(?:@[A-Za-z_][\w.]*(?:\([^\n]*\))?\s*)*"
            r"(?:[A-Za-z_][\w<>?.]*\s+)*fun\s+(?:[A-Za-z_][\w<>?.]*\.)?"
            r"([A-Za-z_]\w*)\s*\("
        ),
        re.compile(
            r"(?m)^[ \t]*(?:@[A-Za-z_][\w.]*(?:\([^\n]*\))?\s*)*"
            r"(?:(?:public|private|protected|static|final|abstract|synchronized|native)\s+)*"
            r"[A-Za-z_][\w<>, ?.\[\]]+\s+([A-Za-z_]\w*)\s*\("
        ),
    ]
    found: dict[int, re.Match[str]] = {}
    for pattern in patterns:
        for match in pattern.finditer(text):
            if match.group(1) not in CONTROL_WORDS:
                found.setdefault(match.start(), match)

    declarations: list[Declaration] = []
    relative = path.relative_to(project_root).as_posix()
    for _, match in sorted(found.items()):
        signature_end = text.find(")", match.end())
        if signature_end < 0:
            continue
        opening = text.find("{", signature_end)
        equal = text.find("=", signature_end, opening if opening >= 0 else len(text))
        if equal >= 0:
            line_end = text.find("\n", equal)
            end = len(text) if line_end < 0 else line_end
        elif opening >= 0:
            end = _matching_brace(text, opening) + 1
        else:
            line_end = text.find("\n", signature_end)
            end = len(text) if line_end < 0 else line_end
        owner = ""
        containing = [entry for entry in classes if entry[0] < match.start() < entry[1]]
        if containing:
            owner = min(containing, key=lambda entry: entry[1] - entry[0])[2]
        name = match.group(1)
        symbol = ".".join(value for value in (package_name, owner, name) if value)
        start_line = _line_number(text, match.start())
        start_column = match.start() - text.rfind("\n", 0, match.start())
        declarations.append(Declaration(
            source_path=relative,
            package_name=package_name,
            owner=owner,
            name=name,
            symbol=symbol,
            start_line=start_line,
            start_column=start_column,
            end_line=_line_number(text, end),
            body=text[match.start():end],
        ))
    return declarations


def _candidate(
    operation_ref: str,
    declaration: Declaration,
    kind: str,
    snippet: str,
    line: int,
    column: int,
    dependencies: Iterable[str] = (),
    status: str = "RESOLVED",
) -> dict:
    normalized = normalize_semantic_snippet(snippet)
    end_column = max(column, column + max(1, len(snippet.rstrip("\n"))) - 1)
    source_range = {
        "start": {"line": line, "column": column},
        "end": {"line": line, "column": end_column},
    }
    return {
        "stableId": stable_candidate_id(
            declaration.source_path,
            declaration.symbol,
            source_range,
            kind,
        ),
        "operationRef": operation_ref,
        "sourcePath": declaration.source_path,
        "sourceRange": source_range,
        "enclosingSymbol": declaration.symbol,
        "syntacticKind": kind,
        "snippetHash": _sha256(normalized),
        "rawDependencies": sorted(set(dependencies)),
        "discoveryProvenance": "FRONTEND",
        "resolutionStatus": status,
        "sourceSnippet": normalized[:500],
    }


def _line_kinds(line: str) -> list[str]:
    kinds: list[str] = []
    stripped = line.strip()
    if not stripped:
        return kinds
    if re.search(r"\bif\s*\(|\bwhen\s*[{(]|\bswitch\s*\(", line):
        kinds.append("BRANCH")
    if "?:" in line:
        kinds.append("ELVIS")
    if "?." in line:
        kinds.append("SAFE_CALL")
    if re.search(r"\breturn(?:@\w+)?\b", line):
        kinds.append("RETURN")
    if re.search(r"\bthrow\b", line):
        kinds.append("THROW")
    if re.search(r"\btry\b", line):
        kinds.append("TRY")
    if re.search(r"\bcatch\s*\(", line):
        kinds.append("CATCH")
    if re.search(r"\bfinally\b", line):
        kinds.append("FINALLY")
    if re.search(r"\b(?:for|while|do)\b", line):
        kinds.append("LOOP")
    if re.search(r"\.(?:forEach|map|flatMap|fold|associate|onEach)\s*[({]", line):
        kinds.append("HIGHER_ORDER_LOOP")
    if re.search(r"(?<![=!<>])=(?!=|>)", line):
        kinds.append("ASSIGNMENT")
    if re.search(r"\.(?:copy|apply|also|let)\s*[({]", line):
        kinds.append("COPY_APPLY")
    if re.search(r"\.(?:add|addAll|remove|removeAll|put|putAll|clear)\s*\(", line):
        kinds.append("COLLECTION_MUTATION")
    if re.search(r"@(?:Transactional|Scheduled|KafkaListener|EventListener)\b", line):
        kinds.append("TRANSACTION_BOUNDARY" if "Transactional" in line else "ANNOTATION")
    if re.search(r"\b(?:enum\s+class|const\s+val)\b|=\s*(?:true|false|null)\b", line):
        kinds.append("ENUM_OR_DEFAULT")
    lowered = line.lower()
    if any(f".{verb}" in lowered for verb in READ_VERBS):
        kinds.append("REPOSITORY_READ")
    if any(f".{verb}" in lowered for verb in WRITE_VERBS):
        kinds.append("REPOSITORY_WRITE")
    if re.search(r"\b(?:http|rest|webclient|client|rpc|graphql)\w*\.", lowered):
        kinds.append("HTTP_RPC")
    if re.search(r"\b(?:producer|kafka|publisher)\w*\.", lowered):
        kinds.append("MESSAGE_PRODUCER")
    if re.search(r"\b(?:task|event)\w*\.", lowered) or re.search(r"\b(?:Task|Event)\s*\(", line):
        kinds.append("TASK_EVENT")
    return kinds


CALL_PATTERN = re.compile(
    r"(?:(?P<receiver>[A-Za-z_][\w?.]*)\s*\.\s*)?"
    r"(?P<name>[A-Za-z_]\w*)\s*\("
)


def _scan_declaration(
    operation_ref: str,
    declaration: Declaration,
    by_name: dict[str, list[Declaration]],
) -> tuple[list[dict], list[str]]:
    output = [_candidate(
        operation_ref,
        declaration,
        "DECLARATION",
        declaration.body.splitlines()[0],
        declaration.start_line,
        declaration.start_column,
    )]
    calls_to_follow: list[str] = []
    lines = declaration.body.splitlines()
    for offset, line in enumerate(lines):
        line_number = declaration.start_line + offset
        column = len(line) - len(line.lstrip()) + 1
        for kind in _line_kinds(line):
            output.append(_candidate(operation_ref, declaration, kind, line, line_number, column))
        if line.lstrip().startswith("@"):
            output.append(_candidate(operation_ref, declaration, "ANNOTATION", line, line_number, column))
        for match in CALL_PATTERN.finditer(line):
            name = match.group("name")
            if name in CONTROL_WORDS or (offset == 0 and name == declaration.name):
                continue
            targets = by_name.get(name, [])
            receiver = (match.group("receiver") or "").replace("?", "")
            dependencies = [name] + ([receiver] if receiver else [])
            if len(targets) == 1:
                kind, status = "CALL", "RESOLVED"
                calls_to_follow.append(name)
            elif len(targets) > 1:
                kind, status = "AMBIGUOUS_CALL", "AMBIGUOUS"
            elif receiver and receiver not in {"this", "super"}:
                kind, status = "DYNAMIC_DISPATCH", "UNRESOLVED"
            else:
                kind, status = "UNRESOLVED_TARGET", "UNRESOLVED"
            if name in LANGUAGE_CALLS and not targets:
                kind, status = "CALL", "RESOLVED"
            output.append(_candidate(
                operation_ref,
                declaration,
                kind,
                match.group(0),
                line_number,
                match.start() + 1,
                dependencies,
                status,
            ))
    deduplicated = {candidate["stableId"]: candidate for candidate in output}
    return list(deduplicated.values()), calls_to_follow


def extract(project_root: str | Path, scope_path: str | Path) -> dict:
    project_root = Path(project_root).resolve()
    scope = yaml.safe_load(Path(scope_path).read_text(encoding="utf-8"))
    declarations = [
        declaration
        for path in _source_files(project_root, scope)
        for declaration in _declarations(path, project_root)
    ]
    by_name: dict[str, list[Declaration]] = {}
    for declaration in declarations:
        by_name.setdefault(declaration.name, []).append(declaration)

    all_candidates: dict[tuple[str, str], dict] = {}
    reachable: set[tuple[str, str]] = set()
    max_depth = scope["scanBoundary"]["maxCallDepth"]
    for root in scope["roots"]:
        operation_ref = root["operationRef"]
        location = root["rootLocation"]
        target = [
            declaration for declaration in declarations
            if declaration.symbol == root["rootSymbol"]
        ]
        if not target:
            target = [
            declaration for declaration in declarations
            if declaration.source_path == location["sourcePath"]
            and declaration.start_line <= location["line"] <= declaration.end_line
            ]
        if not target:
            raise ValueError(f"root declaration not found: {root['rootSymbol']}")
        queue: list[tuple[Declaration, int]] = [(target[0], 0)]
        seen: set[tuple[str, int]] = set()
        while queue:
            declaration, depth = queue.pop(0)
            marker = (declaration.source_path, declaration.start_line)
            if marker in seen:
                continue
            seen.add(marker)
            reachable.add(marker)
            candidates, call_names = _scan_declaration(operation_ref, declaration, by_name)
            for candidate in candidates:
                all_candidates[(operation_ref, candidate["stableId"])] = candidate
            if depth >= max_depth:
                continue
            for name in call_names:
                targets = by_name.get(name, [])
                if len(targets) == 1:
                    queue.append((targets[0], depth + 1))

    candidates = sorted(
        all_candidates.values(),
        key=lambda item: (
            item["operationRef"],
            item["sourcePath"],
            item["sourceRange"]["start"]["line"],
            item["sourceRange"]["start"]["column"],
            item["syntacticKind"],
        ),
    )
    return {
        "schemaVersion": "2.0",
        "artifactKind": "EXTRACTED_SOURCE_CANDIDATES_V2",
        "projectRef": scope["projectRef"],
        "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW",
        "scopeRef": "source-scope.yaml",
        "sourceSnapshot": source_snapshot(project_root),
        "candidates": candidates,
        "statistics": {
            "candidateCount": len(candidates),
            "resolvedCount": sum(c["resolutionStatus"] == "RESOLVED" for c in candidates),
            "ambiguousCount": sum(c["resolutionStatus"] == "AMBIGUOUS" for c in candidates),
            "unresolvedCount": sum(c["resolutionStatus"] == "UNRESOLVED" for c in candidates),
            "reachableDeclarationCount": len(reachable),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = extract(args.project_root, args.scope)
    args.output.write_text(
        yaml.safe_dump(result, sort_keys=False, allow_unicode=True, width=120),
        encoding="utf-8",
    )
    print(
        f"frontend candidates={result['statistics']['candidateCount']} "
        f"reachable={result['statistics']['reachableDeclarationCount']} "
        f"unresolved={result['statistics']['unresolvedCount']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
