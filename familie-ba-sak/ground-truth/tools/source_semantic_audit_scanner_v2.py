#!/usr/bin/env python3
"""Independent, deliberately over-approximating source surface scanner."""

from __future__ import annotations

import argparse
import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import yaml


ALGORITHM = "sha256(sorted(relativePath + NUL + fileSha256 + newline))"


@dataclass(frozen=True)
class Region:
    path: str
    symbol: str
    name: str
    first_line: int
    last_line: int
    text: str


def _digest(value: str | bytes) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def _erase_comments(value: str) -> str:
    def retain_lines(match: re.Match[str]) -> str:
        return "".join("\n" if char == "\n" else " " for char in match.group(0))

    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", retain_lines, value, flags=re.DOTALL))


def _compact(value: str) -> str:
    return re.sub(r"\s+", " ", _erase_comments(value)).strip()


def _end_brace(value: str, opening: int) -> int:
    depth = 0
    quoted = False
    escaped = False
    for position in range(opening, len(value)):
        char = value[position]
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return position
    return len(value) - 1


def _line(value: str, offset: int) -> int:
    return value.count("\n", 0, offset) + 1


def _files(root: Path, scope: dict) -> list[Path]:
    boundary = scope["scanBoundary"]
    suffixes = set(scope["allowedSourceSuffixes"])
    excluded = tuple(boundary.get("excludePrefixes", []))
    found: set[Path] = set()
    for prefix in boundary["includePrefixes"]:
        base = root / prefix
        if not base.exists():
            continue
        for path in base.rglob("*"):
            relative = path.relative_to(root).as_posix()
            if path.is_file() and path.suffix in suffixes and not any(relative.startswith(x) for x in excluded):
                found.add(path)
    return sorted(found)


def _regions(path: Path, root: Path) -> list[Region]:
    value = _erase_comments(path.read_text(encoding="utf-8"))
    package = re.search(r"(?m)^\s*package\s+([\w.]+)", value)
    package_name = package.group(1) if package else ""
    owners = []
    for match in re.finditer(r"\b(?:class|interface|object|enum\s+class)\s+([^\W\d]\w*)", value):
        opening = value.find("{", match.end())
        if opening >= 0:
            owners.append((match.start(), _end_brace(value, opening), match.group(1)))
    method_pattern = re.compile(
        r"(?m)^[ \t]*(?:(?:@[^\n]+\n)[ \t]*)*"
        r"(?:(?:public|private|protected|internal|open|override|static|final|suspend)\s+)*"
        r"(?:fun\s+(?:[\w<>?.]+\.)?|[\w<>, ?.\[\]]+\s+)"
        r"([^\W\d]\w*)\s*\("
    )
    output = []
    for match in method_pattern.finditer(value):
        name = match.group(1)
        if name in {"if", "for", "while", "when", "catch", "switch"}:
            continue
        close_paren = value.find(")", match.end())
        if close_paren < 0:
            continue
        opening = value.find("{", close_paren)
        equal = value.find("=", close_paren, opening if opening >= 0 else len(value))
        if equal >= 0:
            line_end = value.find("\n", equal)
            end = len(value) if line_end < 0 else line_end
        elif opening >= 0:
            end = _end_brace(value, opening) + 1
        else:
            line_end = value.find("\n", close_paren)
            end = len(value) if line_end < 0 else line_end
        containing = [item for item in owners if item[0] < match.start() < item[1]]
        owner = min(containing, key=lambda item: item[1] - item[0])[2] if containing else ""
        symbol = ".".join(piece for piece in (package_name, owner, name) if piece)
        output.append(Region(
            path=path.relative_to(root).as_posix(),
            symbol=symbol,
            name=name,
            first_line=_line(value, match.start()),
            last_line=_line(value, end),
            text=value[match.start():end],
        ))
    return output


def _snapshot(root: Path) -> dict:
    paths = sorted(path for path in (root / "src").rglob("*") if path.is_file())
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(_digest(path.read_bytes()).encode("ascii"))
        digest.update(b"\n")
    return {"algorithm": ALGORITHM, "treeHash": digest.hexdigest(), "fileCount": len(paths)}


def _surface_kinds(line: str) -> list[str]:
    lower = line.lower()
    kinds = []
    if re.search(r"@\w+", line):
        kinds.append("ANNOTATION")
    if re.search(r"\b(?:if|when|switch)\b|\?:|\?\.", line):
        kinds.append("BRANCH")
    if re.search(r"\b(?:return|throw)\b", line):
        kinds.append("EXIT")
    if re.search(r"\b(?:try|catch|finally|throw)\b", line):
        kinds.append("EXCEPTION")
    if re.search(r"\b(?:for|while|do)\b|\.(?:forEach|map|flatMap|fold)\s*[({]", line):
        kinds.append("LOOP")
    if re.search(r"(?<![=!<>])=(?!=|>)|\.(?:add|remove|put|clear|copy|apply)\s*[({]", line):
        kinds.append("WRITE")
    if re.search(r"\b(?:repository|dao)\w*\.", lower):
        kinds.append("REPOSITORY")
    if re.search(r"\b(?:client|rest|http|rpc|graphql)\w*\.", lower):
        kinds.append("CLIENT")
    if re.search(r"\b(?:producer|publisher|kafka)\w*\.", lower):
        kinds.append("PRODUCER")
    if re.search(r"\b(?:task|event)\w*\.|\b(?:Task|Event)\s*\(", line):
        kinds.append("TASK_EVENT")
    return kinds


CALL = re.compile(r"(?:(?P<receiver>[^\W\d]\w*(?:\??\.[^\W\d]\w*)*)\s*\.\s*)?(?P<name>[^\W\d]\w*)\s*\(")


def _record(operation: str, region: Region, kind: str, snippet: str, line: int, column: int) -> dict:
    compact = _compact(snippet)
    identity = f"{operation}\0{region.path}\0{line}:{column}\0{kind}\0{compact}"
    return {
        "auditId": "audit." + _digest(identity)[:24],
        "operationRef": operation,
        "sourcePath": region.path,
        "sourceRange": {
            "start": {"line": line, "column": column},
            "end": {"line": line, "column": column + max(1, len(snippet.rstrip())) - 1},
        },
        "enclosingSymbol": region.symbol,
        "surfaceKind": kind,
        "snippetHash": _digest(compact),
        "discoveryProvenance": "AUDIT",
        "sourceSnippet": compact[:500],
    }


def scan(project_root: str | Path, scope_path: str | Path) -> dict:
    root = Path(project_root).resolve()
    scope = yaml.safe_load(Path(scope_path).read_text(encoding="utf-8"))
    regions = [region for path in _files(root, scope) for region in _regions(path, root)]
    names: dict[str, list[Region]] = {}
    for region in regions:
        names.setdefault(region.name, []).append(region)
    max_depth = scope["scanBoundary"]["maxCallDepth"]
    emitted: dict[tuple[str, str], dict] = {}
    reachable: set[tuple[str, int]] = set()
    for root_item in scope["roots"]:
        operation = root_item["operationRef"]
        location = root_item["rootLocation"]
        matches = [
            region for region in regions if region.symbol == root_item["rootSymbol"]
        ]
        if not matches:
            matches = [
            region for region in regions
            if region.path == location["sourcePath"] and region.first_line <= location["line"] <= region.last_line
            ]
        if not matches:
            raise ValueError(f"audit root declaration not found: {root_item['rootSymbol']}")
        queue = [(matches[0], 0)]
        visited = set()
        while queue:
            region, depth = queue.pop(0)
            marker = (region.path, region.first_line)
            if marker in visited:
                continue
            visited.add(marker)
            reachable.add(marker)
            declaration = _record(operation, region, "DECLARATION", region.text.splitlines()[0], region.first_line, 1)
            emitted[(operation, declaration["auditId"])] = declaration
            for offset, line_text in enumerate(region.text.splitlines()):
                line_number = region.first_line + offset
                column = len(line_text) - len(line_text.lstrip()) + 1
                for kind in _surface_kinds(line_text):
                    item = _record(operation, region, kind, line_text, line_number, column)
                    emitted[(operation, item["auditId"])] = item
                for match in CALL.finditer(line_text):
                    name = match.group("name")
                    if name in {"if", "for", "while", "when", "catch", "switch"} or (offset == 0 and name == region.name):
                        continue
                    item = _record(operation, region, "CALL", match.group(0), line_number, match.start() + 1)
                    emitted[(operation, item["auditId"])] = item
                    receiver = match.group("receiver") or ""
                    if receiver and not names.get(name):
                        unresolved = _record(
                            operation, region, "UNRESOLVED_RECEIVER", match.group(0), line_number, match.start() + 1
                        )
                        emitted[(operation, unresolved["auditId"])] = unresolved
                    if depth < max_depth and len(names.get(name, [])) == 1:
                        queue.append((names[name][0], depth + 1))
    candidates = sorted(
        emitted.values(),
        key=lambda item: (
            item["operationRef"], item["sourcePath"],
            item["sourceRange"]["start"]["line"], item["sourceRange"]["start"]["column"],
            item["surfaceKind"],
        ),
    )
    return {
        "schemaVersion": "2.0",
        "artifactKind": "AUDIT_SURFACE_CANDIDATES_V2",
        "projectRef": scope["projectRef"],
        "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW",
        "scopeRef": "source-scope.yaml",
        "sourceSnapshot": _snapshot(root),
        "candidates": candidates,
        "statistics": {
            "candidateCount": len(candidates),
            "reachableDeclarationCount": len(reachable),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = scan(args.project_root, args.scope)
    args.output.write_text(
        yaml.safe_dump(result, sort_keys=False, allow_unicode=True, width=120),
        encoding="utf-8",
    )
    print(
        f"audit candidates={result['statistics']['candidateCount']} "
        f"reachable={result['statistics']['reachableDeclarationCount']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
