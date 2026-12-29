#!/usr/bin/env python3
"""Build a syntax-only registry for fixed source trees under one parent folder."""

from __future__ import annotations

import argparse
from pathlib import Path


SOURCE_EXTENSIONS = {
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".go": "Go",
    ".cs": "CSharp",
    ".rb": "Ruby",
    ".php": "PHP",
    ".rs": "Rust",
}

ENTRYPOINT_SIGNALS = {
    "HTTP": ("@RestController", "@RequestMapping", "@GetMapping", "@PostMapping", "@app.route", "router.get(", "router.post("),
    "EVENT_CONSUMER": ("@KafkaListener", "@RabbitListener", "@JmsListener", "consumer.subscribe", "ConsumerRecord"),
    "SCHEDULED_JOB": ("@Scheduled", "@EnableScheduling", "cron(", "schedule("),
    "TASK_HANDLER": ("@TaskStepBeskrivelse", "AsyncTaskStep", "TaskHandler"),
    "GRAPHQL": ("@QueryMapping", "@MutationMapping", "GraphQLResolver"),
    "RPC": ("@GrpcService", "BindableService", "ImplBase"),
    "CLI_OR_BOOTSTRAP": ("fun main(", "public static void main(", "CommandLineRunner", "ApplicationRunner"),
}


def scalar(value: str) -> str:
    if value == "" or any(char in value for char in ':#{}[],&*!|>\'"%@`'):
        return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
    return value


def inspect_project(root: Path) -> dict:
    source_root = root / "src"
    files = [path for path in source_root.rglob("*") if path.is_file()]
    languages = sorted({SOURCE_EXTENSIONS[path.suffix.lower()] for path in files if path.suffix.lower() in SOURCE_EXTENSIONS})
    entrypoint_kinds: set[str] = set()
    code_files = [path for path in files if path.suffix.lower() in SOURCE_EXTENSIONS]
    for path in code_files:
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for kind, signals in ENTRYPOINT_SIGNALS.items():
            if any(signal in text for signal in signals):
                entrypoint_kinds.add(kind)
    return {
        "id": root.name,
        "root": root.as_posix(),
        "sourceRoot": "src",
        "sourceFileCount": len(files),
        "languages": languages,
        "entrypointKinds": sorted(entrypoint_kinds),
        "projectType": "UNCLASSIFIED",
        "pilot": root.name == "familie-ba-sak",
        "classificationStatus": "UNREVIEWED",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("parent", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    parent = args.parent.resolve()
    projects = [inspect_project(path) for path in sorted(parent.iterdir()) if path.is_dir() and (path / "src").is_dir()]
    lines = [
        'registryVersion: "1.0"',
        "sourcePolicy: FIXED_SOURCE_TREES",
        "versionTrackingRequired: false",
        "status: SOURCE_TREE_REGISTRY",
        f"projectCount: {len(projects)}",
        "projects:",
    ]
    for project in projects:
        lines.extend(
            [
                f"  - id: {scalar(project['id'])}",
                f"    root: {scalar(project['root'])}",
                "    sourceRoot: src",
                f"    sourceFileCount: {project['sourceFileCount']}",
                f"    projectType: {project['projectType']}",
                f"    pilot: {'true' if project['pilot'] else 'false'}",
                f"    classificationStatus: {project['classificationStatus']}",
                "    languages:",
            ]
        )
        lines.extend(f"      - {scalar(language)}" for language in project["languages"])
        lines.append("    entrypointKinds:")
        lines.extend(f"      - {kind}" for kind in project["entrypointKinds"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
