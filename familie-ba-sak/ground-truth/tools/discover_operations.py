#!/usr/bin/env python3
"""Discover framework-declared Spring/Kotlin entrypoints below a fixed src tree.

The output is a syntax-level source inventory. It deliberately performs no
business classification, so later Ground Truth annotation remains blind.
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path


MAPPING_METHODS = {
    "GetMapping": "GET",
    "PostMapping": "POST",
    "PutMapping": "PUT",
    "PatchMapping": "PATCH",
    "DeleteMapping": "DELETE",
}

@dataclass(frozen=True)
class Annotation:
    name: str
    raw: str
    start: int
    end: int
    line: int


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def annotations(text: str, wanted: set[str]) -> list[Annotation]:
    found: list[Annotation] = []
    pattern = re.compile(r"@([A-Za-z_][A-Za-z0-9_]*)")
    for match in pattern.finditer(text):
        name = match.group(1)
        if name not in wanted:
            continue
        end = match.end()
        while end < len(text) and text[end].isspace() and text[end] != "\n":
            end += 1
        if end < len(text) and text[end] == "(":
            depth = 0
            quote = None
            escaped = False
            pos = end
            while pos < len(text):
                char = text[pos]
                if quote:
                    if escaped:
                        escaped = False
                    elif char == "\\":
                        escaped = True
                    elif char == quote:
                        quote = None
                else:
                    if char in ('"', "'"):
                        quote = char
                    elif char == "(":
                        depth += 1
                    elif char == ")":
                        depth -= 1
                        if depth == 0:
                            pos += 1
                            break
                pos += 1
            end = pos
        else:
            newline = text.find("\n", end)
            end = len(text) if newline < 0 else newline
        found.append(
            Annotation(
                name=name,
                raw=" ".join(text[match.start() : end].split()),
                start=match.start(),
                end=end,
                line=line_number(text, match.start()),
            )
        )
    return found


def quoted_strings(value: str) -> list[str]:
    return [item.replace('\\"', '"').replace("\\\\", "\\") for item in re.findall(r'"((?:\\.|[^"\\])*)"', value)]


def source_path(path: Path, source_root: Path) -> str:
    """Return an evidence path rooted at the repository, including src/."""
    return path.relative_to(source_root.parents[1]).as_posix()


def annotation_paths(raw: str) -> list[str]:
    body_match = re.search(r"\((.*)\)", raw, re.S)
    if not body_match:
        return [""]
    body = body_match.group(1)
    for field in ("path", "value"):
        list_match = re.search(rf"\b{field}\s*=\s*\[(.*?)\]", body, re.S)
        if list_match:
            values = quoted_strings(list_match.group(1))
            return values or [""]
        scalar_match = re.search(rf'\b{field}\s*=\s*"((?:\\.|[^"\\])*)"', body, re.S)
        if scalar_match:
            return [scalar_match.group(1)]
    prefix = re.split(r"\b(?:produces|consumes|headers|params|method|name)\s*=", body, maxsplit=1)[0]
    values = quoted_strings(prefix)
    return values or [""]


def normalize_route(base: str, method_path: str) -> str:
    pieces = [piece.strip("/") for piece in (base, method_path) if piece and piece != "/"]
    route = "/" + "/".join(pieces)
    route = re.sub(r"/{2,}", "/", route)
    return route if route else "/"


def next_function(text: str, offset: int) -> tuple[str, int] | None:
    match = re.search(r"\b(?:override\s+)?(?:suspend\s+)?fun\s+(`[^`]+`|[A-Za-z_À-ž][\wÀ-ž]*)\s*\(", text[offset:])
    if not match:
        return None
    name = match.group(1).strip("`")
    absolute = offset + match.start()
    return name, line_number(text, absolute)


def class_name(text: str) -> tuple[str, int] | None:
    match = re.search(r"\b(?:class|object)\s+([A-Za-z_À-ž][\wÀ-ž]*)", text)
    if not match:
        return None
    return match.group(1), match.start()


def const_strings(text: str) -> dict[str, str]:
    return dict(re.findall(r'\bconst\s+val\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*"([^"]+)"', text))


def resolve_annotation_value(raw: str, field: str, constants: dict[str, str]) -> str | None:
    quoted = re.search(rf'\b{field}\s*=\s*"([^"]+)"', raw)
    if quoted:
        return quoted.group(1)
    token = re.search(rf"\b{field}\s*=\s*([\wÀ-ž.]+)", raw)
    if token:
        expression = token.group(1)
        constant_name = expression.rsplit(".", 1)[-1]
        return constants.get(constant_name, expression)
    return None


def stable_id(kind: str, cls: str, handler: str) -> str:
    def slug(value: str) -> str:
        value = value.replace("På", "Pa").replace("på", "pa")
        value = value.replace("Ø", "O").replace("ø", "o")
        value = value.replace("Å", "A").replace("å", "a")
        value = value.replace("Æ", "Ae").replace("æ", "ae")
        value = re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", value)
        value = re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()
        return value

    return f"op.{kind.lower().replace('_', '-')}.{slug(cls)}.{slug(handler)}"


def controller_operations(path: Path, source_root: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    if "@RestController" not in text:
        return []
    class_info = class_name(text)
    if not class_info:
        return []
    cls, class_offset = class_info
    wanted = set(MAPPING_METHODS) | {"RequestMapping"}
    anns = annotations(text, wanted)
    base_annotations = [ann for ann in anns if ann.name == "RequestMapping" and ann.end <= class_offset]
    base_paths = annotation_paths(base_annotations[-1].raw) if base_annotations else [""]
    method_annotations = [ann for ann in anns if ann.start > class_offset]
    operations: list[dict] = []
    for index, ann in enumerate(method_annotations):
        fn = next_function(text, ann.end)
        if not fn:
            continue
        next_ann_start = method_annotations[index + 1].start if index + 1 < len(method_annotations) else len(text)
        fn_match = re.search(r"\b(?:override\s+)?(?:suspend\s+)?fun\s+", text[ann.end:])
        if not fn_match or ann.end + fn_match.start() > next_ann_start:
            continue
        handler, handler_line = fn
        if ann.name in MAPPING_METHODS:
            method = MAPPING_METHODS[ann.name]
        else:
            method_match = re.search(r"RequestMethod\.([A-Z]+)", ann.raw)
            method = method_match.group(1) if method_match else "ANY"
        method_paths = annotation_paths(ann.raw)
        routes = sorted({normalize_route(base, sub) for base in base_paths for sub in method_paths})
        relative = source_path(path, source_root)
        operations.append(
            {
                "id": stable_id("http", cls, handler),
                "kind": "HTTP",
                "handler": f"{cls}.{handler}",
                "method": method,
                "routes": routes,
                "evidencePath": relative,
                "annotationLine": ann.line,
                "handlerLine": handler_line,
                "annotation": ann.raw,
            }
        )
    return operations


def scheduled_operations(path: Path, source_root: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    class_info = class_name(text)
    if not class_info:
        return []
    cls, _ = class_info
    relative = source_path(path, source_root)
    operations: list[dict] = []
    for ann in annotations(text, {"Scheduled"}):
        fn = next_function(text, ann.end)
        if not fn:
            continue
        handler, handler_line = fn
        operations.append(
            {
                "id": stable_id("scheduled-job", cls, handler),
                "kind": "SCHEDULED_JOB",
                "handler": f"{cls}.{handler}",
                "schedule": ann.raw,
                "evidencePath": relative,
                "annotationLine": ann.line,
                "handlerLine": handler_line,
                "annotation": ann.raw,
            }
        )
    return operations


def task_operations(path: Path, source_root: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    class_info = class_name(text)
    if not class_info:
        return []
    cls, _ = class_info
    anns = annotations(text, {"TaskStepBeskrivelse"})
    if not anns:
        return []
    ann = anns[0]
    constants = const_strings(text)
    relative = source_path(path, source_root)
    task_type = resolve_annotation_value(ann.raw, "taskStepType", constants)
    description = resolve_annotation_value(ann.raw, "beskrivelse", constants)
    operations: list[dict] = []
    lifecycle_methods = (("doTask", "TASK_HANDLER", "task-handler"), ("onCompletion", "TASK_COMPLETION", "task-completion"))
    for handler, kind, id_kind in lifecycle_methods:
        fn_match = re.search(rf"\boverride\s+fun\s+{handler}\s*\(", text[ann.end:])
        if not fn_match:
            continue
        handler_line = line_number(text, ann.end + fn_match.start())
        operations.append(
            {
                "id": stable_id(id_kind, cls, handler),
                "kind": kind,
                "handler": f"{cls}.{handler}",
                "channel": task_type or "UNRESOLVED",
                "description": description or "",
                "evidencePath": relative,
                "annotationLine": ann.line,
                "handlerLine": handler_line,
                "annotation": ann.raw,
            }
        )
    return operations


def kafka_operations(path: Path, source_root: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    class_info = class_name(text)
    if not class_info:
        return []
    cls, _ = class_info
    relative = source_path(path, source_root)
    operations: list[dict] = []
    for ann in annotations(text, {"KafkaListener"}):
        fn = next_function(text, ann.end)
        if not fn:
            continue
        handler, handler_line = fn
        topic_match = re.search(r"\btopics\s*=\s*\[(.*?)\]", ann.raw)
        topics = quoted_strings(topic_match.group(1)) if topic_match else []
        operations.append(
            {
                "id": stable_id("event-consumer", cls, handler),
                "kind": "EVENT_CONSUMER",
                "handler": f"{cls}.{handler}",
                "topics": topics or ["UNRESOLVED"],
                "evidencePath": relative,
                "annotationLine": ann.line,
                "handlerLine": handler_line,
                "annotation": ann.raw,
            }
        )
    return operations


def in_process_event_operations(path: Path, source_root: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    match = re.search(r"ApplicationListener\s*<\s*([A-Za-z_À-ž][\wÀ-ž.]*)\s*>", text)
    if not match:
        return []
    class_info = class_name(text)
    if not class_info:
        return []
    cls, _ = class_info
    fn_match = re.search(r"override\s+fun\s+onApplicationEvent\s*\(", text)
    if not fn_match:
        return []
    relative = source_path(path, source_root)
    line = line_number(text, fn_match.start())
    handler = "onApplicationEvent"
    return [
        {
            "id": stable_id("in-process-event", cls, handler),
            "kind": "IN_PROCESS_EVENT",
            "handler": f"{cls}.{handler}",
            "eventType": match.group(1),
            "evidencePath": relative,
            "annotationLine": line,
            "handlerLine": line,
            "annotation": f"ApplicationListener<{match.group(1)}>",
        }
    ]


def yaml_scalar(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    text = str(value)
    if text == "" or re.search(r"[:#{}\[\],&*!|>'\"%@`]", text) or text.strip() != text or "\n" in text:
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    return text


def emit_operation(operation: dict) -> list[str]:
    lines = [f"  - id: {yaml_scalar(operation['id'])}", f"    kind: {operation['kind']}", f"    handler: {yaml_scalar(operation['handler'])}"]
    for field in ("method", "channel", "description", "schedule", "eventType"):
        if field in operation and operation[field] != "":
            lines.append(f"    {field}: {yaml_scalar(operation[field])}")
    for field in ("routes", "topics"):
        if field in operation:
            lines.append(f"    {field}:")
            lines.extend(f"      - {yaml_scalar(item)}" for item in operation[field])
    lines.extend(
        [
            "    disposition: UNCLASSIFIED",
            "    reviewStatus: UNREVIEWED",
            "    evidence:",
            f"      path: {yaml_scalar(operation['evidencePath'])}",
            f"      annotationLine: {operation['annotationLine']}",
            f"      handlerLine: {operation['handlerLine']}",
            f"      annotation: {yaml_scalar(operation['annotation'])}",
        ]
    )
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    source_root = args.source_root.resolve()
    files = sorted(list(source_root.rglob("*.kt")) + list(source_root.rglob("*.java")))
    operations: list[dict] = []
    for path in files:
        operations.extend(controller_operations(path, source_root))
        operations.extend(scheduled_operations(path, source_root))
        operations.extend(task_operations(path, source_root))
        operations.extend(kafka_operations(path, source_root))
        operations.extend(in_process_event_operations(path, source_root))

    unique: dict[tuple[str, str, str], dict] = {}
    for operation in operations:
        discriminator = operation.get("method") or operation.get("channel") or operation.get("schedule") or operation.get("eventType") or ""
        unique[(operation["kind"], operation["handler"], str(discriminator))] = operation
    operations = sorted(unique.values(), key=lambda item: (item["kind"], item["evidencePath"], item["handler"], item.get("method", "")))

    by_kind: dict[str, int] = {}
    for operation in operations:
        by_kind[operation["kind"]] = by_kind.get(operation["kind"], 0) + 1

    lines = [
        'censusVersion: "1.0"',
        "projectId: familie-ba-sak",
        "status: SOURCE_INVENTORY",
        "sourceScope:",
        "  root: src",
        "  scannedRoot: src/main",
        "  rule: Only framework syntax under src/main was used; no prior behavior, DSL, prompt, skill, or report was read as inventory evidence.",
        "reviewPolicy:",
        "  semanticClassificationGenerated: false",
        "  requiredFinalStatuses: [VERIFIED, EXCLUDED, UNKNOWN_CONFIRMED]",
        "  note: Every entry remains UNCLASSIFIED until a blind annotator traces its source call chain.",
        "summary:",
        f"  total: {len(operations)}",
        "  byKind:",
    ]
    lines.extend(f"    {key}: {by_kind[key]}" for key in sorted(by_kind))
    lines.append(f"  unclassified: {len(operations)}")
    lines.append("operations:")
    for operation in operations:
        lines.extend(emit_operation(operation))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
