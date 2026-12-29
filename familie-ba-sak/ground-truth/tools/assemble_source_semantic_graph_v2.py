#!/usr/bin/env python3
"""Deterministic assembler for manually adjudicated semantic facts.

The assembler reads YAML records only. It must never inspect source code.
"""

from __future__ import annotations

import argparse
import copy
from pathlib import Path

import yaml


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _unique(items: list[dict], field: str, label: str) -> set[str]:
    values = [item[field] for item in items]
    if len(values) != len(set(values)):
        raise ValueError(f"duplicate {label} identifiers")
    return set(values)


def _sort_payload(payload: dict) -> dict:
    result = copy.deepcopy(payload)
    keys = {
        "operations": "operationRef",
        "nodes": "nodeRef",
        "edges": "edgeRef",
        "values": "valueRef",
        "conditions": "conditionRef",
        "reads": "readRef",
        "writes": "writeRef",
        "preStateProofs": "preStateProofRef",
        "valueFlows": "valueFlowRef",
        "interactions": "interactionRef",
        "transactionRegions": "transactionRef",
        "loops": "loopRef",
        "exits": "exitRef",
    }
    for name, key in keys.items():
        result[name] = sorted(result.get(name, []), key=lambda item: item[key])
    coverage = result["candidateCoverage"]
    for name in ("includedCandidateRefs", "excludedCandidateRefs", "queuedCandidateRefs"):
        coverage[name] = sorted(set(coverage[name]))
    return result


def assemble(pilot_dir: str | Path) -> tuple[dict, dict]:
    pilot = Path(pilot_dir)
    scope = _load(pilot / "source-scope.yaml")
    frontend = _load(pilot / "extracted-source-candidates.yaml")
    audit = _load(pilot / "audit-surface-candidates.yaml")
    reconciliation = _load(pilot / "candidate-reconciliation.yaml")
    adjudications = _load(pilot / "manual-adjudications.yaml")
    review_queue = _load(pilot / "review-queue.yaml")

    expected_lifecycle = "PENDING_INDEPENDENT_REVIEW"
    inputs = [scope, frontend, audit, reconciliation, adjudications, review_queue]
    if any(item.get("lifecycleStatus") != expected_lifecycle for item in inputs):
        raise ValueError("all assembly inputs must remain PENDING_INDEPENDENT_REVIEW")
    snapshot = scope["sourceSnapshot"]
    if frontend["sourceSnapshot"] != snapshot or audit["sourceSnapshot"] != snapshot:
        raise ValueError("source snapshot mismatch between scope and scanners")

    frontend_ids = _unique(frontend["candidates"], "stableId", "frontend candidate")
    audit_ids = _unique(audit["candidates"], "auditId", "audit candidate")
    adjudication_items = adjudications["items"]
    adjudication_ids = _unique(adjudication_items, "adjudicationId", "adjudication")
    by_candidate = {item["candidateRef"]: item for item in adjudication_items}
    if set(by_candidate) != frontend_ids:
        missing = sorted(frontend_ids - set(by_candidate))
        extra = sorted(set(by_candidate) - frontend_ids)
        raise ValueError(
            f"frontend adjudication must be total; missing={missing[:5]} extra={extra[:5]}"
        )

    reconciliation_items = reconciliation["items"]
    reconciled_ids = [item["auditCandidateRef"] for item in reconciliation_items]
    if set(reconciled_ids) != audit_ids or len(reconciled_ids) != len(audit_ids):
        raise ValueError("audit reconciliation must cover every audit candidate exactly once")

    review_ids = _unique(review_queue["items"], "reviewRef", "review queue")
    for item in adjudication_items:
        disposition = item["disposition"]
        if disposition == "UNRESOLVED_IN_REVIEW_QUEUE":
            if item.get("reviewQueueRef") not in review_ids:
                raise ValueError(f"queued adjudication lacks open review item: {item['adjudicationId']}")
        elif item.get("reviewQueueRef"):
            raise ValueError(f"non-queued adjudication carries reviewQueueRef: {item['adjudicationId']}")
        if disposition == "INCLUDED" and not item["sourceEvidence"]:
            raise ValueError(f"included adjudication lacks source evidence: {item['adjudicationId']}")

    for item in reconciliation_items:
        resolution = item["resolution"]
        refs = item["frontendCandidateRefs"]
        if any(ref not in frontend_ids for ref in refs):
            raise ValueError(f"reconciliation has unknown frontend reference: {item['auditCandidateRef']}")
        if resolution == "FRONTEND_MATCH" and not refs:
            raise ValueError(f"frontend match is empty: {item['auditCandidateRef']}")
        if resolution in {"MANUAL_INCLUDED", "MANUAL_EXCLUDED"}:
            if item.get("adjudicationRef") not in adjudication_ids:
                raise ValueError(f"manual reconciliation lacks adjudication: {item['auditCandidateRef']}")
        if resolution == "REVIEW_QUEUE" and item.get("reviewQueueRef") not in review_ids:
            raise ValueError(f"audit-only surface lacks Review Queue item: {item['auditCandidateRef']}")

    payload = _sort_payload(adjudications["graphBlueprint"])
    included = sorted(
        item["candidateRef"] for item in adjudication_items if item["disposition"] == "INCLUDED"
    )
    excluded = sorted(
        item["candidateRef"]
        for item in adjudication_items
        if item["disposition"] == "EXCLUDED_WITH_SOURCE_REASON"
    )
    queued = sorted(
        item["candidateRef"]
        for item in adjudication_items
        if item["disposition"] == "UNRESOLVED_IN_REVIEW_QUEUE"
    )
    expected_coverage = {
        "includedCandidateRefs": included,
        "excludedCandidateRefs": excluded,
        "queuedCandidateRefs": queued,
    }
    if payload["candidateCoverage"] != expected_coverage:
        raise ValueError("graph candidateCoverage does not equal manual adjudication dispositions")

    graph = {
        "schemaVersion": "2.0",
        "artifactKind": "SOURCE_SEMANTIC_GRAPH_V2",
        "projectRef": scope["projectRef"],
        "lifecycleStatus": expected_lifecycle,
        "scopeRef": "source-scope.yaml",
        "sourceSnapshot": snapshot,
        "reviewQueueRef": "review-queue.yaml",
        **payload,
    }
    path_items = sorted(
        copy.deepcopy(adjudications["pathBlueprint"]),
        key=lambda item: item["pathRef"],
    )
    operation_path_counts = {}
    for item in path_items:
        operation_path_counts[item["operationRef"]] = operation_path_counts.get(item["operationRef"], 0) + 1
    paths = {
        "schemaVersion": "2.0",
        "artifactKind": "SCENARIO_PATHS_V2",
        "projectRef": scope["projectRef"],
        "lifecycleStatus": expected_lifecycle,
        "graphRef": "source-semantic-graph.yaml",
        "paths": path_items,
        "statistics": {
            "pathCount": len(path_items),
            "operationPathCounts": dict(sorted(operation_path_counts.items())),
        },
    }
    return graph, paths


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot-dir", type=Path, required=True)
    parser.add_argument("--graph-output", type=Path)
    parser.add_argument("--paths-output", type=Path)
    args = parser.parse_args()
    graph, paths = assemble(args.pilot_dir)
    graph_output = args.graph_output or args.pilot_dir / "source-semantic-graph.yaml"
    paths_output = args.paths_output or args.pilot_dir / "scenario-paths.yaml"
    graph_output.write_text(
        yaml.safe_dump(graph, sort_keys=False, allow_unicode=True, width=120),
        encoding="utf-8",
    )
    paths_output.write_text(
        yaml.safe_dump(paths, sort_keys=False, allow_unicode=True, width=120),
        encoding="utf-8",
    )
    print(
        f"assembled operations={len(graph['operations'])} nodes={len(graph['nodes'])} "
        f"edges={len(graph['edges'])} paths={len(paths['paths'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
