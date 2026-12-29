#!/usr/bin/env python3
"""Small, dependency-free Kotlin/Java source model used by Ground Truth tools.

This is deliberately a conservative analyser rather than a compiler.  It keeps
receiver types, declaration signatures, interface implementations and Kotlin
extension receivers so that negative reachability claims cannot be accepted
merely because a call crossed a method, interface or scope-function boundary.
"""

from __future__ import annotations

import re
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Iterable


SOURCE_SUFFIXES = {".kt", ".java"}
CONTROL_CALLS = {"if", "for", "when", "while", "catch", "return", "throw", "super", "this"}
SCOPE_FUNCTIONS = {"apply", "also", "let", "run", "with"}


def split_top_level(value: str, delimiter: str = ",") -> list[str]:
    parts: list[str] = []
    start = 0
    depths = {"(": 0, "[": 0, "{": 0, "<": 0}
    closing = {")": "(", "]": "[", "}": "{", ">": "<"}
    quote: str | None = None
    escaped = False
    for index, char in enumerate(value):
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in {'"', "'"}:
            quote = char
        elif char in depths:
            depths[char] += 1
        elif char in closing and depths[closing[char]]:
            depths[closing[char]] -= 1
        elif char == delimiter and not any(depths.values()):
            parts.append(value[start:index].strip())
            start = index + 1
    tail = value[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def matching_delimiter(text: str, start: int, opening: str, closing: str) -> int | None:
    depth = 0
    quote: str | None = None
    escaped = False
    line_comment = False
    block_comment = 0
    index = start
    while index < len(text):
        char = text[index]
        pair = text[index : index + 2]
        if line_comment:
            if char == "\n":
                line_comment = False
            index += 1
            continue
        if block_comment:
            if pair == "/*":
                block_comment += 1
                index += 2
                continue
            if pair == "*/":
                block_comment -= 1
                index += 2
                continue
            index += 1
            continue
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif text.startswith(quote, index):
                index += len(quote)
                quote = None
                continue
            index += 1
            continue
        if pair == "//":
            line_comment = True
            index += 2
            continue
        if pair == "/*":
            block_comment = 1
            index += 2
            continue
        if text.startswith('"""', index):
            quote = '"""'
            index += 3
            continue
        if char in {'"', "'"}:
            quote = char
        elif char == opening:
            depth += 1
        elif char == closing:
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def find_body_brace(text: str, start: int) -> int | None:
    quote: str | None = None
    escaped = False
    paren_depth = 0
    index = start
    while index < len(text):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif text.startswith(quote, index):
                index += len(quote)
                quote = None
                continue
            index += 1
            continue
        if text.startswith('"""', index):
            quote = '"""'
            index += 3
            continue
        if char in {'"', "'"}:
            quote = char
        elif char == "(":
            paren_depth += 1
        elif char == ")" and paren_depth:
            paren_depth -= 1
        elif char == "{" and paren_depth == 0:
            return index
        index += 1
    return None


def simple_type(value: str | None) -> str | None:
    if not value:
        return None
    value = re.sub(r"\b(?:in|out)\s+", "", value).strip()
    value = value.rstrip("?")
    value = re.sub(r"<.*>", "", value)
    return value.rsplit(".", 1)[-1].strip() or None


@dataclass(frozen=True)
class Parameter:
    name: str
    type_name: str | None
    has_default: bool


@dataclass(frozen=True)
class Declaration:
    path: str
    owner: str | None
    name: str
    receiver_type: str | None
    parameters: tuple[Parameter, ...]
    return_type: str | None
    start_line: int
    end_line: int
    body: str
    header: str
    annotations: str

    @property
    def key(self) -> tuple[str, str, int]:
        return self.path, self.name, self.start_line

    @property
    def evidence(self) -> str:
        return f"{self.path}#{self.name}"

    @property
    def transactional(self) -> bool:
        return "@Transactional" in self.annotations


@dataclass(frozen=True)
class CallSite:
    caller: tuple[str, str, int]
    receiver: str | None
    name: str
    positional_count: int
    named_arguments: tuple[str, ...]
    positional_types: tuple[str | None, ...]
    named_argument_types: tuple[tuple[str, str | None], ...]
    line: int


@dataclass(frozen=True)
class ClassInfo:
    name: str
    path: str
    start: int
    end: int
    supertypes: tuple[str, ...]
    properties: tuple[tuple[str, str], ...]


KOTLIN_FUN = re.compile(
    r"(?m)^\s*(?P<annotations>(?:(?:@[A-Za-z_][\w.]*(?:\([^\n]*\))?\s*)*))"
    r"(?:(?:public|private|protected|internal|open|final|override|suspend|operator|inline|tailrec|infix|external)\s+)*"
    r"fun\s+(?:<[^>{}\n]+>\s*)?(?:(?P<receiver>[A-Za-z_][\w.<>?]*)\s*\.)?`?(?P<name>[A-Za-z_À-ž][\wÀ-ž]*)`?\s*\("
)
JAVA_METHOD = re.compile(
    r"(?m)^\s*(?P<annotations>(?:(?:@[A-Za-z_][\w.]*(?:\([^\n]*\))?\s*)*))"
    r"(?:(?:public|private|protected|static|final|synchronized|abstract|native|default|strictfp)\s+)*"
    r"(?P<return>[A-Za-z_$][\w.$<>?, \[\]]*)\s+(?P<name>[A-Za-z_$][\w$]*)\s*\("
)
CLASS_DECL = re.compile(
    r"(?m)^\s*(?:(?:data|sealed|enum|annotation|open|abstract|internal|public|private)\s+)*"
    r"(?P<kind>class|interface|object)\s+(?P<name>[A-Za-z_À-ž][\wÀ-ž]*)"
)


def _parameter_list(text: str, open_paren: int, close_paren: int, kotlin: bool) -> tuple[Parameter, ...]:
    output: list[Parameter] = []
    for raw in split_top_level(text[open_paren + 1 : close_paren]):
        raw = re.sub(r"@[A-Za-z_][\w.]*(?:\([^)]*\))?\s*", "", raw).strip()
        if not raw:
            continue
        has_default = "=" in raw
        left = raw.split("=", 1)[0].strip()
        if kotlin:
            match = re.search(r"(?:\b(?:vararg|noinline|crossinline|val|var)\s+)*([A-Za-z_À-ž][\wÀ-ž]*)\s*:\s*([^=]+)$", left)
            if match:
                output.append(Parameter(match.group(1), simple_type(match.group(2)), has_default))
        else:
            tokens = left.replace("...", " ").split()
            if len(tokens) >= 2:
                output.append(Parameter(tokens[-1], simple_type(tokens[-2]), has_default))
    return tuple(output)


def _class_infos(text: str, relative: str) -> list[ClassInfo]:
    infos: list[ClassInfo] = []
    for match in CLASS_DECL.finditer(text):
        brace = find_body_brace(text, match.end())
        if brace is None:
            continue
        end = matching_delimiter(text, brace, "{", "}") or len(text) - 1
        header = text[match.start() : brace]
        constructor_properties: list[tuple[str, str]] = []
        paren = header.find("(")
        inheritance_header = header
        if paren >= 0:
            close = matching_delimiter(header, paren, "(", ")")
            if close is not None:
                inheritance_header = header[close + 1 :]
                for parameter in _parameter_list(header, paren, close, True):
                    if re.search(rf"\b(?:val|var)\s+{re.escape(parameter.name)}\b", header[paren:close]):
                        if parameter.type_name:
                            constructor_properties.append((parameter.name, parameter.type_name))
        if ":" in inheritance_header:
            super_text = inheritance_header.split(":", 1)[1]
            supertypes = tuple(
                type_name for raw in split_top_level(super_text) if (type_name := simple_type(raw.split("(", 1)[0]))
            )
        else:
            supertypes = ()
        infos.append(ClassInfo(match.group("name"), relative, match.start(), end, supertypes, tuple(constructor_properties)))
    return infos


def _owner_at(classes: list[ClassInfo], offset: int) -> str | None:
    owners = [info for info in classes if info.start <= offset <= info.end]
    return min(owners, key=lambda info: info.end - info.start).name if owners else None


def _declarations(text: str, relative: str, classes: list[ClassInfo], kotlin: bool) -> list[Declaration]:
    pattern = KOTLIN_FUN if kotlin else JAVA_METHOD
    output: list[Declaration] = []
    matches = list(pattern.finditer(text))
    for match_index, match in enumerate(matches):
        open_paren = text.find("(", match.end() - 1)
        close_paren = matching_delimiter(text, open_paren, "(", ")")
        if close_paren is None:
            continue
        cursor = close_paren + 1
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        return_type = simple_type(match.groupdict().get("return"))
        if kotlin and cursor < len(text) and text[cursor] == ":":
            type_match = re.match(r":\s*([A-Za-z_][\w.<>?]*)", text[cursor:])
            if type_match:
                return_type = simple_type(type_match.group(1))
                cursor += type_match.end()
        next_brace = text.find("{", cursor)
        next_equal = text.find("=", cursor)
        next_newline = text.find("\n", cursor)
        candidates = [value for value in (next_brace, next_equal, next_newline) if value >= 0]
        first = min(candidates) if candidates else len(text)
        if first == next_brace:
            body_end = matching_delimiter(text, next_brace, "{", "}") or len(text) - 1
            body = text[next_brace + 1 : body_end]
        elif kotlin and first == next_equal:
            owner = _owner_at(classes, match.start())
            owner_end = next((info.end for info in classes if info.name == owner and info.start <= match.start() <= info.end), len(text))
            body_end = matches[match_index + 1].start() if match_index + 1 < len(matches) else owner_end
            body = text[next_equal + 1 : body_end]
        else:
            body_end = close_paren
            body = ""
        output.append(
            Declaration(
                path=relative,
                owner=_owner_at(classes, match.start()),
                name=match.group("name"),
                receiver_type=simple_type(match.groupdict().get("receiver")),
                parameters=_parameter_list(text, open_paren, close_paren, kotlin),
                return_type=return_type,
                start_line=text.count("\n", 0, match.start()) + 1,
                end_line=text.count("\n", 0, body_end) + 1,
                body=body,
                header=text[match.start() : close_paren + 1],
                annotations=match.groupdict().get("annotations", "") or "",
            )
        )
    return output


def _call_sites(
    declaration: Declaration,
    owner_properties: dict[str, str],
    return_types: dict[tuple[str, str], set[str]],
) -> list[CallSite]:
    body = declaration.body
    variable_types = dict(owner_properties)
    variable_types.update({parameter.name: parameter.type_name for parameter in declaration.parameters if parameter.type_name})
    for match in re.finditer(r"\b(?:val|var)\s+([A-Za-z_]\w*)\s*:\s*([A-Za-z_][\w.<>?]*)", body):
        type_name = simple_type(match.group(2))
        if type_name:
            variable_types[match.group(1)] = type_name
    for match in re.finditer(r"\b(?:val|var)\s+([A-Za-z_]\w*)\s*=\s*([A-Z][A-Za-z0-9_]*)\s*\(", body):
        variable_types.setdefault(match.group(1), match.group(2))
    for match in re.finditer(
        r"\b(?:val|var)\s+([A-Za-z_À-ž][\wÀ-ž]*)\s*=\s*([A-Za-z_À-ž][\wÀ-ž]*)\.([A-Za-z_À-ž][\wÀ-ž]*)\s*\(",
        body,
    ):
        open_paren = body.find("(", match.end() - 1)
        close_paren = matching_delimiter(body, open_paren, "(", ")")
        suffix = body[close_paren + 1 :] if close_paren is not None else ""
        chained_member = re.match(r"\s*\.\s*([A-Za-z_À-ž][\wÀ-ž]*)", suffix)
        # `val behandling = vedtakService.hent(id).behandling` has the type of
        # the property, not the return type of `hent`.  Treating it as Vedtak
        # made otherwise valid downstream calls fail signature resolution.
        if chained_member and chained_member.group(1) not in SCOPE_FUNCTIONS:
            continue
        receiver_type = variable_types.get(match.group(2))
        possible = return_types.get((receiver_type or "", match.group(3)), set())
        if len(possible) == 1:
            variable_types.setdefault(match.group(1), next(iter(possible)))

    scope_receivers: list[tuple[int, int, str, str]] = []
    scope_pattern = re.compile(
        r"(?P<receiver>[A-Za-z_À-ž][\wÀ-ž.]*)\?*\.(?P<scope>apply|also|let|run)\s*\{\s*(?:(?P<parameter>[A-Za-z_À-ž][\wÀ-ž]*)\s*->)?"
    )
    for scope_match in scope_pattern.finditer(body):
        open_brace = body.find("{", scope_match.start())
        close_brace = matching_delimiter(body, open_brace, "{", "}")
        root = scope_match.group("receiver").split(".", 1)[0]
        receiver_type = variable_types.get(root)
        if close_brace is not None and receiver_type:
            parameter = scope_match.group("parameter") or ("it" if scope_match.group("scope") in {"also", "let"} else "this")
            scope_receivers.append((open_brace, close_brace, parameter, receiver_type))

    pattern = re.compile(r"(?:(?P<receiver>\b[A-Za-z_À-ž][\wÀ-ž.]*)\s*\.)?`?(?P<name>[A-Za-z_À-ž][\wÀ-ž]*)`?\s*\(")
    calls: list[CallSite] = []

    def expression_type(expression: str) -> str | None:
        value = expression.strip()
        if re.fullmatch(r'"(?:[^"\\]|\\.)*"', value):
            return "String"
        root_match = re.fullmatch(r"([A-Za-z_À-ž][\wÀ-ž]*)", value)
        if root_match and root_match.group(1) in variable_types:
            return variable_types[root_match.group(1)]
        constructor = re.match(r"([A-Z][A-Za-z0-9_À-ž]*)\s*\(", value)
        return constructor.group(1) if constructor else None

    for match in pattern.finditer(body):
        name = match.group("name")
        if name in CONTROL_CALLS or name == declaration.name and body[max(0, match.start() - 5) : match.start()].strip().endswith("fun"):
            continue
        open_paren = body.find("(", match.end() - 1)
        close_paren = matching_delimiter(body, open_paren, "(", ")")
        if close_paren is None:
            continue
        args = [
            argument
            for argument in split_top_level(body[open_paren + 1 : close_paren])
            if argument.strip() and not argument.lstrip().startswith("//")
        ]
        named = tuple(
            argument.split("=", 1)[0].strip()
            for argument in args
            if re.match(r"^[A-Za-z_]\w*\s*=", argument)
        )
        positional_expressions = [argument for argument in args if not re.match(r"^[A-Za-z_]\w*\s*=", argument)]
        after_call = body[close_paren + 1 :]
        has_trailing_lambda = bool(re.match(r"\s*\{", after_call))
        if has_trailing_lambda:
            positional_expressions.append("{ lambda }")
        named_types = tuple(
            (argument.split("=", 1)[0].strip(), expression_type(argument.split("=", 1)[1]))
            for argument in args
            if re.match(r"^[A-Za-z_]\w*\s*=", argument)
        )
        receiver = match.group("receiver")
        if receiver:
            root = receiver.split(".", 1)[0]
            scoped_type = next(
                (type_name for start, end, parameter, type_name in reversed(scope_receivers) if start < match.start() < end and root == parameter),
                None,
            )
            receiver = variable_types.get(root) or scoped_type or (root if root[:1].isupper() else receiver)
        else:
            receiver = next(
                (type_name for start, end, parameter, type_name in reversed(scope_receivers) if start < match.start() < end and parameter == "this"),
                None,
            )
        calls.append(
            CallSite(
                caller=declaration.key,
                receiver=simple_type(receiver),
                name=name,
                positional_count=len(positional_expressions),
                named_arguments=named,
                positional_types=tuple(expression_type(argument) for argument in positional_expressions),
                named_argument_types=named_types,
                line=declaration.start_line + body.count("\n", 0, match.start()),
            )
        )
    return calls


class SourceModel:
    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self.declarations: dict[tuple[str, str, int], Declaration] = {}
        self.by_name: dict[str, list[Declaration]] = defaultdict(list)
        self.by_owner_name: dict[tuple[str, str], list[Declaration]] = defaultdict(list)
        self.classes: dict[str, ClassInfo] = {}
        for path in sorted((self.project_root / "src").rglob("*")):
            if path.suffix not in SOURCE_SUFFIXES or not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            relative = path.relative_to(self.project_root).as_posix()
            classes = _class_infos(text, relative)
            for info in classes:
                self.classes[info.name] = info
            for declaration in _declarations(text, relative, classes, path.suffix == ".kt"):
                self.declarations[declaration.key] = declaration
                self.by_name[declaration.name].append(declaration)
                if declaration.owner:
                    self.by_owner_name[(declaration.owner, declaration.name)].append(declaration)

        self.subtypes: dict[str, set[str]] = defaultdict(set)
        for info in self.classes.values():
            for parent in info.supertypes:
                self.subtypes[parent].add(info.name)
        self.edges: dict[tuple[str, str, int], set[tuple[str, str, int]]] = defaultdict(set)
        return_types: dict[tuple[str, str], set[str]] = defaultdict(set)
        for declaration in self.declarations.values():
            if declaration.owner and declaration.return_type:
                return_types[(declaration.owner, declaration.name)].add(declaration.return_type)
        for declaration in self.declarations.values():
            owner_properties = dict(self.classes.get(declaration.owner).properties) if declaration.owner in self.classes else {}
            for call in _call_sites(declaration, owner_properties, return_types):
                self.edges[declaration.key].update(target.key for target in self.resolve_call(declaration, call))

    def compatible_owners(self, type_name: str | None) -> set[str]:
        if not type_name:
            return set()
        output = {type_name}
        queue = deque([type_name])
        while queue:
            current = queue.popleft()
            for child in self.subtypes.get(current, set()):
                if child not in output:
                    output.add(child)
                    queue.append(child)
        return output

    def signature_matches(self, declaration: Declaration, call: CallSite) -> bool:
        names = {parameter.name for parameter in declaration.parameters}
        if not set(call.named_arguments) <= names:
            return False
        required = sum(not parameter.has_default for parameter in declaration.parameters)
        supplied = call.positional_count + len(call.named_arguments)
        if not required <= supplied <= len(declaration.parameters):
            return False
        for supplied_type, parameter in zip(call.positional_types, declaration.parameters):
            if supplied_type and parameter.type_name and supplied_type not in self.compatible_owners(parameter.type_name):
                return False
        parameters_by_name = {parameter.name: parameter for parameter in declaration.parameters}
        for argument_name, supplied_type in call.named_argument_types:
            parameter = parameters_by_name.get(argument_name)
            if supplied_type and parameter and parameter.type_name and supplied_type not in self.compatible_owners(parameter.type_name):
                return False
        return True

    def resolve_call(self, caller: Declaration, call: CallSite) -> list[Declaration]:
        candidates = list(self.by_name.get(call.name, []))
        if call.receiver:
            compatible = self.compatible_owners(call.receiver)
            typed_candidates = [
                declaration
                for declaration in candidates
                if declaration.owner in compatible or declaration.receiver_type in compatible
            ]
            if call.receiver in self.classes or call.receiver in self.subtypes:
                candidates = typed_candidates
            elif typed_candidates:
                candidates = typed_candidates
            else:
                return []
        else:
            local = self.by_owner_name.get((caller.owner or "", call.name), [])
            if local:
                candidates = list(local)
            else:
                same_file_top_level = [
                    declaration
                    for declaration in candidates
                    if declaration.path == caller.path and declaration.owner is None
                ]
                receiver_compatible_extensions: list[Declaration] = []
                if caller.owner:
                    compatible = self.compatible_owners(caller.owner)
                    receiver_compatible_extensions = [
                        declaration
                        for declaration in candidates
                        if declaration.receiver_type in compatible
                    ]
                scoped = same_file_top_level or receiver_compatible_extensions
                if scoped:
                    candidates = scoped
                else:
                    # An unqualified call may name an imported top-level helper or a
                    # standard-library function.  Without import ownership, linking
                    # it to the only same-named project method creates false paths.
                    candidates = []
        matched = [declaration for declaration in candidates if self.signature_matches(declaration, call)]
        return matched

    def declarations_for_evidence(self, evidence: str) -> list[Declaration]:
        if "#" not in evidence:
            return []
        path, symbol = evidence.replace("\\", "/").split("#", 1)
        leaf = symbol.split(".")[-1].split("(")[0].strip("` ")
        return [declaration for declaration in self.by_name.get(leaf, []) if declaration.path == path]

    def path(self, starts: Iterable[str], target: str, max_depth: int = 24) -> list[str] | None:
        targets = {declaration.key for declaration in self.declarations_for_evidence(target)}
        if not targets:
            return None
        queue: deque[tuple[tuple[str, str, int], list[str], int]] = deque()
        for evidence in starts:
            for declaration in self.declarations_for_evidence(evidence):
                queue.append((declaration.key, [evidence], 0))
        visited: set[tuple[str, str, int]] = set()
        while queue:
            node, path, depth = queue.popleft()
            if node in visited or depth > max_depth:
                continue
            visited.add(node)
            if node in targets:
                return path[:-1] + [target] if path else [target]
            for next_node in sorted(self.edges.get(node, set())):
                if next_node in visited:
                    continue
                declaration = self.declarations[next_node]
                queue.append((next_node, [*path, target if next_node in targets else declaration.evidence], depth + 1))
        return None

    def edge_exists(self, caller: str, callee: str) -> bool:
        caller_keys = {item.key for item in self.declarations_for_evidence(caller)}
        callee_keys = {item.key for item in self.declarations_for_evidence(callee)}
        return any(self.edges.get(caller_key, set()) & callee_keys for caller_key in caller_keys)

    def reachable_keys(self, starts: Iterable[str], max_depth: int = 24) -> set[tuple[str, str, int]]:
        queue: deque[tuple[tuple[str, str, int], int]] = deque(
            (declaration.key, 0)
            for evidence in starts
            for declaration in self.declarations_for_evidence(evidence)
        )
        visited: set[tuple[str, str, int]] = set()
        while queue:
            node, depth = queue.popleft()
            if node in visited or depth > max_depth:
                continue
            visited.add(node)
            queue.extend((next_node, depth + 1) for next_node in self.edges.get(node, set()) if next_node not in visited)
        return visited


@lru_cache(maxsize=8)
def source_model(project_root_text: str) -> SourceModel:
    return SourceModel(Path(project_root_text))
