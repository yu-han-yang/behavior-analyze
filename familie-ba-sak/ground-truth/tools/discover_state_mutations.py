#!/usr/bin/env python3
"""Build an independent syntax-level census of persistent-write candidates.

The scanner deliberately does not infer Aggregate types, concrete before/after
states, or Behavior membership.  It only creates a stable source inventory that
an isolated annotator must adjudicate through ``censusRefs``.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

import yaml

from source_analysis import matching_delimiter


SOURCE_SUFFIXES = {".kt", ".java"}
PERSIST_METHODS = "save|saveAll|saveAndFlush|delete|deleteAll|deleteById|insert|update|persist|merge|remove"
REPOSITORY_CALL = re.compile(
    rf"\b(?P<receiver>[A-Za-z_À-ž][\wÀ-ž.]*(?:Repository|repository|Dao|dao)[\wÀ-ž.]*)"
    rf"\.(?P<method>{PERSIST_METHODS})\s*\("
)
GENERIC_PERSIST_CALL = re.compile(
    rf"\b(?P<receiver>entityManager|mongoTemplate|jdbcTemplate|dslContext)\.(?P<method>{PERSIST_METHODS})\s*\("
)
TASK_WRITE = re.compile(
    r"\b(?P<receiver>(?:[A-Za-z_À-ž][\wÀ-ž.]*?)?(?:taskRepository|taskService|TaskRepository|TaskService)[\wÀ-ž.]*)"
    r"\.(?P<method>save|saveAll|insert|persist)\s*\("
)
STATE_ASSIGNMENT = re.compile(
    r"\b(?P<receiver>[A-Za-z_À-ž][\wÀ-ž.]*)\."
    r"(?P<field>[A-Za-z_À-ž][\wÀ-ž]*)\s*(?<![=!<>])=(?!=)\s*(?P<value>.+)"
)
COLLECTION_MUTATION = re.compile(
    r"\b(?P<receiver>[A-Za-z_À-ž][\wÀ-ž.]*)\."
    r"(?P<method>add|addAll|remove|removeAll|removeIf|retainAll|clear|put|putAll)\s*\("
)
COLLECTION_OPERATOR = re.compile(
    r"\b(?P<receiver>[A-Za-z_À-ž][\wÀ-ž.]*)\s*(?P<method>\+=|-=)\s*(?P<value>.+)"
)
IMPLICIT_ASSIGNMENT = re.compile(
    r"(?m)^\s*(?!val\b|var\b|this\[)(?P<field>[A-Za-z_À-ž][\wÀ-ž]*)\s*(?<![=!<>])=(?!=)\s*(?P<value>.+)$"
)
SCOPE_RECEIVER = re.compile(
    r"(?P<receiver>(?:[A-Za-z_À-ž][\wÀ-ž.]*\([^{}\n;]*\)|[A-Za-z_À-ž][\wÀ-ž.]*))"
    r"\?*\.(?P<scope>apply|run)\s*(?:<[^>{}]+>)?\s*\{"
)
MODIFYING_QUERY = re.compile(r"@Modifying\b|\b(?:UPDATE|DELETE\s+FROM|INSERT\s+INTO)\b", re.IGNORECASE)
FUNCTION_DECLARATION = re.compile(
    r"\b(?:override\s+)?(?:suspend\s+)?(?:fun|void|public|private|protected)\s+"
    r"(?P<name>`[^`]+`|[A-Za-z_À-ž][\wÀ-ž]*)\s*\("
)
KOTLIN_FUN = re.compile(r"\b(?:override\s+)?(?:suspend\s+)?fun\s+(?P<name>`[^`]+`|[A-Za-z_À-ž][\wÀ-ž]*)\s*\(")
JAVA_METHOD = re.compile(
    r"\b(?:public|private|protected)\s+(?:static\s+)?(?:final\s+)?[\w<>,.?\[\]À-ž]+\s+"
    r"(?P<name>[A-Za-z_À-ž][\wÀ-ž]*)\s*\("
)
CLASS_DECLARATION = re.compile(r"\b(?:class|object|interface)\s+(?P<name>[A-Za-z_À-ž][\wÀ-ž]*)")


@dataclass(frozen=True)
class Candidate:
    id: str
    candidateKind: str
    receiver: str
    operation: str
    evidencePath: str
    symbol: str
    line: int
    snippet: str
    persistenceSemantics: str = "DIRECT_PERSISTENCE_OR_REVIEW_REQUIRED"
    scopeFunction: str | None = None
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
        for pattern in (KOTLIN_FUN, JAVA_METHOD, FUNCTION_DECLARATION):
            match = pattern.search(line)
            if match:
                return match.group("name").strip("`")
    for line in lines:
        match = CLASS_DECLARATION.search(line)
        if match:
            return match.group("name")
    return "file"


def clean_snippet(line: str) -> str:
    return " ".join(line.strip().split())[:240]


def mask_string_literals(line: str, in_triple_quote: bool) -> tuple[str, bool]:
    """Mask Kotlin/Java string contents so JPQL/SQL predicates are not writes."""
    output = list(line)
    index = 0
    quote: str | None = None
    escaped = False
    while index < len(line):
        if line.startswith('"""', index):
            for offset in range(index, min(index + 3, len(output))):
                output[offset] = " "
            in_triple_quote = not in_triple_quote
            index += 3
            continue
        if in_triple_quote:
            output[index] = " "
            index += 1
            continue
        char = line[index]
        if quote is not None:
            output[index] = " "
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue
        if char in {'"', "'"}:
            quote = char
            output[index] = " "
        index += 1
    return "".join(output), in_triple_quote


def candidate_id(kind: str, relative: str, line: int, operation: str) -> str:
    return f"smc.{slug(kind)}.{slug(relative.removesuffix(Path(relative).suffix))}.{line}.{slug(operation)}"


def matches_for_line(line: str) -> Iterable[tuple[str, re.Match[str]]]:
    if match := TASK_WRITE.search(line):
        yield "PERSISTENT_TASK_WRITE", match
    if match := REPOSITORY_CALL.search(line):
        if "task" not in match.group("receiver").lower():
            yield "REPOSITORY_WRITE", match
    if match := GENERIC_PERSIST_CALL.search(line):
        yield "PERSISTENCE_API_WRITE", match
    if "@Query" not in line and (match := STATE_ASSIGNMENT.search(line)):
        yield "STATE_FIELD_ASSIGNMENT", match
    if match := COLLECTION_MUTATION.search(line):
        yield "PERSISTENT_COLLECTION_MUTATION", match
    if match := COLLECTION_OPERATOR.search(line):
        yield "PERSISTENT_COLLECTION_MUTATION", match


def transactional_symbol(lines: list[str], line_index: int) -> bool:
    for index in range(line_index, -1, -1):
        if KOTLIN_FUN.search(lines[index]) or JAVA_METHOD.search(lines[index]):
            return any("@Transactional" in lines[probe] for probe in range(max(0, index - 8), index + 1))
    return False


def implicit_receiver_candidates(text: str, lines: list[str], relative: str) -> list[Candidate]:
    candidates: list[Candidate] = []
    for scope_match in SCOPE_RECEIVER.finditer(text):
        open_brace = text.find("{", scope_match.start())
        close_brace = matching_delimiter(text, open_brace, "{", "}")
        if close_brace is None:
            continue
        block = text[open_brace + 1 : close_brace]
        receiver = scope_match.group("receiver").strip()
        scope = scope_match.group("scope")
        for assignment in IMPLICIT_ASSIGNMENT.finditer(block):
            absolute = open_brace + 1 + assignment.start()
            line = text.count("\n", 0, absolute) + 1
            field = assignment.group("field")
            source_line = lines[line - 1]
            if source_line.lstrip().startswith(("//", "*")):
                continue
            candidates.append(
                Candidate(
                    id=candidate_id("IMPLICIT_RECEIVER_STATE_ASSIGNMENT", relative, line, field),
                    candidateKind="IMPLICIT_RECEIVER_STATE_ASSIGNMENT",
                    receiver=receiver,
                    operation=field,
                    evidencePath=relative,
                    symbol=nearest_symbol(lines, line - 1),
                    line=line,
                    snippet=clean_snippet(source_line),
                    persistenceSemantics="JPA_DIRTY_CHECKING_POSSIBLE" if transactional_symbol(lines, line - 1) else "IMPLICIT_RECEIVER_WRITE",
                    scopeFunction=scope,
                )
            )
    return candidates


def scan_file(path: Path, source_root: Path, persistent_collection_fields: set[str] | None = None) -> list[Candidate]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return []
    lines = text.splitlines()
    relative = evidence_path(path, source_root)
    candidates: list[Candidate] = []
    seen: set[tuple[str, int, str, str]] = set()
    pending_modifying = False
    in_triple_quote = False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("*"):
            continue
        scan_line, in_triple_quote = mask_string_literals(line, in_triple_quote)
        if "@Modifying" in scan_line:
            pending_modifying = True
        for kind, match in matches_for_line(scan_line):
            receiver = match.groupdict().get("receiver", "")
            operation = match.groupdict().get("method") or match.groupdict().get("field") or "write"
            if kind == "PERSISTENT_COLLECTION_MUTATION":
                collection_field = receiver.split(".")[-1]
                if collection_field not in (persistent_collection_fields or set()):
                    continue
            identity = (kind, index + 1, receiver, operation)
            if identity in seen:
                continue
            seen.add(identity)
            candidates.append(
                Candidate(
                    id=candidate_id(kind, relative, index + 1, operation),
                    candidateKind=kind,
                    receiver=receiver,
                    operation=operation,
                    evidencePath=relative,
                    symbol=nearest_symbol(lines, index),
                    line=index + 1,
                    snippet=clean_snippet(line),
                    persistenceSemantics=(
                        "JPA_DIRTY_CHECKING_POSSIBLE"
                        if kind in {"STATE_FIELD_ASSIGNMENT", "PERSISTENT_COLLECTION_MUTATION"} and transactional_symbol(lines, index)
                        else "DIRECT_PERSISTENCE_OR_REVIEW_REQUIRED"
                    ),
                )
            )
        if pending_modifying and (KOTLIN_FUN.search(scan_line) or JAVA_METHOD.search(scan_line)):
            symbol = nearest_symbol(lines, index)
            kind = "DECLARATIVE_MODIFYING_QUERY"
            candidates.append(
                Candidate(
                    id=candidate_id(kind, relative, index + 1, symbol),
                    candidateKind=kind,
                    receiver="repository-declaration",
                    operation=symbol,
                    evidencePath=relative,
                    symbol=symbol,
                    line=index + 1,
                    snippet=clean_snippet(line),
                    persistenceSemantics="DECLARATIVE_DATABASE_WRITE",
                )
            )
            pending_modifying = False
        elif MODIFYING_QUERY.search(scan_line) and "@Query" in scan_line and not pending_modifying:
            symbol = nearest_symbol(lines, index)
            kind = "DECLARATIVE_WRITE_QUERY"
            candidates.append(
                Candidate(
                    id=candidate_id(kind, relative, index + 1, symbol),
                    candidateKind=kind,
                    receiver="repository-query",
                    operation=symbol,
                    evidencePath=relative,
                    symbol=symbol,
                    line=index + 1,
                    snippet=clean_snippet(line),
                    persistenceSemantics="DECLARATIVE_DATABASE_WRITE",
                )
            )
    persistence_context = bool(
        "@Transactional" in text
        or re.search(r"\b[A-Za-z_À-ž][\wÀ-ž]*(?:Repository|repository|Dao|dao)\b", text)
        or re.search(r"\.(?:save|saveAll|saveAndFlush|delete|deleteAll|deleteById|persist|merge)\s*\(", text)
    )
    if persistence_context:
        candidates.extend(implicit_receiver_candidates(text, lines, relative))
    unique = {candidate.id: candidate for candidate in candidates}
    return list(unique.values())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path, help="project src directory")
    parser.add_argument("output", type=Path)
    parser.add_argument("--project-id", default=None)
    args = parser.parse_args()

    source_root = args.source_root.resolve()
    scan_root = source_root / "main" if (source_root / "main").is_dir() else source_root
    files = sorted(path for path in scan_root.rglob("*") if path.suffix in SOURCE_SUFFIXES)
    persistent_collection_fields: set[str] = set()
    persistent_field_pattern = re.compile(
        r"@(?:OneToMany|ManyToMany|ElementCollection)\b[\s\S]{0,500}?\b(?:val|var)\s+([A-Za-z_À-ž][\wÀ-ž]*)\s*:",
    )
    for path in files:
        try:
            persistent_collection_fields.update(persistent_field_pattern.findall(path.read_text(encoding="utf-8")))
        except (OSError, UnicodeError):
            continue
    candidates = [
        candidate
        for path in files
        for candidate in scan_file(path, source_root, persistent_collection_fields)
    ]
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
            "rule": "Syntax-only persistent-write candidates, including Kotlin implicit receivers, transactional dirty checking and collection mutations; no prior Behavior, DSL, prompt, skill, or annotation output was read.",
        },
        "reviewPolicy": {
            "semanticClassificationGenerated": False,
            "note": "Every candidate must be linked by annotation censusRefs and adjudicated from its source call chain.",
        },
        "summary": {"total": len(candidates), "byKind": dict(sorted(by_kind.items())), "unclassified": len(candidates)},
        "stateMutationCandidates": [asdict(candidate) for candidate in candidates],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(yaml.safe_dump(document, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")


if __name__ == "__main__":
    main()
