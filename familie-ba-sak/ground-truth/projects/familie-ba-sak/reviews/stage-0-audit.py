#!/usr/bin/env python3
"""Read-only stage-0 inventory. Python 3 + PyYAML; no application execution.

Run from any directory:
  --verify-source     Source/dependency-metadata baseline only; valid in stages 0-6.
  --verify-preserved  Check only recorded pre-existing files; allow new files.
  --verify            Stage-0 inventory/contract snapshot; requires zero new definitions.
  --full              Include detailed inventory in stage-0 output.
The scanner supports the literal Spring mapping syntax present in this snapshot,
not arbitrary Kotlin. Unsupported mapping expressions fail rather than disappear.
"""
import collections
import hashlib
import json
import pathlib
import re
import subprocess
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[4]
GT = ROOT / "ground-truth/projects/familie-ba-sak"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def sha(data):
    return hashlib.sha256(data).hexdigest()


def norm(route):
    return "/" + "/".join(part for part in route.split("/") if part)


def without_comments(text):
    # Keep strings intact and preserve offsets/newlines for source anchors.
    token = re.compile(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*[\s\S]*?\*/')
    return token.sub(lambda m: re.sub(r"[^\n]", " ", m[0]) if m[0].startswith(("//", "/*")) else m[0], text)


def annotation(text, match):
    pos = match.end()
    while pos < len(text) and text[pos].isspace():
        pos += 1
    if pos == len(text) or text[pos] != "(":
        return "", match.end()
    start = pos + 1
    depth, quoted, escaped = 1, False, False
    for pos in range(start, len(text)):
        char = text[pos]
        if quoted:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                quoted = False
        elif char == '"':
            quoted = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if not depth:
                return text[start:pos], pos + 1
    raise ValueError("Unclosed annotation")


def paths(args):
    match = re.search(r"\b(?:path|value)\s*=\s*(\[[^\]]*\]|\"(?:\\.|[^\"\\])*\")", args)
    if match:
        return re.findall(r'"([^"\n]*)"', match[1])
    if re.match(r'\s*"', args):
        return [re.match(r'\s*"([^"\n]*)"', args)[1]]
    if re.search(r"\b(?:path|value)\s*=", args):
        raise ValueError("Nonliteral route: " + args)
    return [""]


def classify(entry):
    controller = entry["handler"].split(".")[0]
    if entry["source"]["path"].startswith("src/test/"):
        return "TEST", "src/test controller"
    if controller in {"TestVerktøyController", "PreprodController"}:
        return "TEST", "explicit test/preprod tooling controller"
    if controller == "SkatteetatenController" and any(p.endswith("/test") for p in entry["routes"]):
        return "TEST", "explicit /test mapping (deployment availability not inferred)"
    if controller in {"ForvalterController", "KonsistensavstemmingController", "SatsendringController"}:
        return "ADMIN_MAINTENANCE", "manual maintenance, reconciliation or rate-change batch entry"
    if controller in {"SaksstatistikkController", "StønadsstatistikkController", "InternStatistikkController"}:
        return "STATISTICS", "statistics controller"
    if controller in {"FeatureToggleController", "TilgangController"}:
        return "TECHNICAL", "feature-toggle/access support API"
    return "BUSINESS_INTEGRATION", "domain or external integration API; boundary classification only"


def source_baseline():
    files = []
    for p in sorted((ROOT / "src").rglob("*")):
        if p.is_file():
            files.append({"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p.read_bytes()), "bytes": p.stat().st_size})
    digest = sha("".join(f'{f["path"]}\0{f["sha256"]}\n' for f in files).encode())
    tracked = set(git("ls-files", "--full-name", "-z", "--", "src").decode().split("\0")) - {""}
    untracked = git("ls-files", "--others", "--exclude-standard", "-z", "--", "src").decode().split("\0")
    ignored = git("ls-files", "--others", "--ignored", "--exclude-standard", "-z", "--", "src").decode().split("\0")
    staged = git("diff", "--cached", "--binary", "--", "src")
    unstaged = git("diff", "--binary", "--", "src")
    baseline = {
        "gitRoot": git("rev-parse", "--show-toplevel").decode().strip(),
        "revision": git("rev-parse", "HEAD").decode().strip(),
        "trackedFileCount": len(tracked), "worktreeFileCount": len(files),
        "statusPorcelain": git("status", "--porcelain=v1", "--untracked-files=all", "--", "src").decode().splitlines(),
        "trackedChangedPaths": git("diff", "HEAD", "--name-only", "--", "src").decode().splitlines(),
        "untrackedPaths": [p for p in untracked if p], "ignoredPaths": [p for p in ignored if p],
        "stagedDiffSha256": sha(staged), "unstagedDiffSha256": sha(unstaged),
        "treeSha256": digest,
        "treeDigestAlgorithm": "SHA256 of UTF-8 concatenation, sorted project-relative path: path + NUL + lowercase file SHA256 + LF; all regular files in src, including resources/tests/untracked/ignored",
        "files": files,
    }
    return baseline


def audit():
    baseline = source_baseline()
    files = baseline["files"]
    index = yaml.safe_load((GT / "endpoint-facts/index.yaml").read_text())
    census = yaml.safe_load((GT / "census/operations.yaml").read_text())
    indexed = index["endpoints"]
    source = []
    mapping_count = 0
    for f in files:
        if pathlib.Path(f["path"]).suffix not in {".kt", ".java"}:
            continue
        text = without_comments((ROOT / f["path"]).read_text())
        matches = list(re.finditer(r"@(?P<kind>Get|Post|Put|Patch|Delete|Head|Options|Request)Mapping\b", text))
        mapping_count += len(matches)
        if not matches:
            continue
        cls = re.search(r"\bclass\s+(\w+)", text)
        assert cls, f["path"]
        base = [""]
        for m in matches:
            args, end = annotation(text, m)
            if m.start() < cls.start():
                assert m["kind"] == "Request", f["path"]
                base = paths(args)
                continue
            assert m["kind"] != "Request", "Review method RequestMapping: " + f["path"]
            fun = re.search(r"\bfun\s+(\w+)\s*\(", text[end:])
            assert fun, f["path"]
            full_routes = sorted({norm(b) .rstrip("/") + "/" + p.lstrip("/") if p else ("/" + b.lstrip("/")) for b in base for p in paths(args)})
            # Joining removes the separator duplication only, retaining declared trailing slash.
            entry = {"handler": cls[1] + "." + fun[1], "method": m["kind"].upper(),
                     "routes": full_routes, "source": {"path": f["path"],
                     "annotationLine": text.count("\n", 0, m.start()) + 1,
                     "handlerLine": text.count("\n", 0, end + fun.start()) + 1},
                     "declaredClassPaths": base, "declaredMethodPaths": paths(args)}
            entry["category"], entry["categoryReason"] = classify(entry)
            source.append(entry)
    def key(e):
        return e["source"]["path"], e["handler"]
    by_key = {key(e): e for e in indexed}
    assert len(by_key) == len(indexed), "Duplicate index source-handler identity"
    assert len({e["operationId"] for e in indexed}) == len(indexed), "Duplicate operationId"
    assert len({key(e) for e in source}) == len(source), "Overloaded handler requires explicit signature identity"
    findings = []
    differences = []
    for e in source:
        old = by_key.get(key(e))
        if old is None:
            findings.append({"kind": "SOURCE_NOT_INDEXED", "source": e})
            continue
        e["id"] = old["operationId"]
        e["legacyStatus"] = old["status"]
        e["card"] = old["card"]
        assert old["method"] == e["method"], e
        assert sorted(norm(p) for p in old["routes"]) == sorted(norm(p) for p in e["routes"]), e
        assert old["source"] == e["source"], (old["source"], e["source"])
        if old["routes"] != e["routes"]:
            differences.append({"id": e["id"], "indexRoutes": old["routes"], "sourceRoutes": e["routes"], "reason": "legacy trailing-slash normalization"})
    for k, e in by_key.items():
        if k not in {key(s) for s in source}:
            findings.append({"kind": "INDEX_NOT_IN_SOURCE", "id": e["operationId"]})
    http = [o for o in census["operations"] if o["kind"] == "HTTP"]
    census_by_id = {o["id"]: o for o in http}
    assert len(census_by_id) == len(http)
    assert set(census_by_id) == {e["operationId"] for e in indexed}
    for e in indexed:
        o = census_by_id[e["operationId"]]
        assert (o["handler"], o["method"], o["routes"]) == (e["handler"], e["method"], e["routes"])
        assert o["evidence"]["path"] == "familie-ba-sak/" + e["source"]["path"]
    anchor_issues = []
    for o in census["operations"]:
        ev = o["evidence"]
        p = ROOT / ev["path"].removeprefix("familie-ba-sak/")
        lines = p.read_text().splitlines()
        annotation_ok = "@" in lines[ev["annotationLine"] - 1]
        if o["kind"] == "IN_PROCESS_EVENT":
            annotation_ok = ev["annotation"] in p.read_text()
        if not annotation_ok or not re.search(r"\bfun\s+" + re.escape(o["handler"].split(".")[-1]) + r"\b", lines[ev["handlerLine"] - 1]):
            anchor_issues.append(o["id"])
    cards = []
    for p in sorted((GT / "endpoint-facts/controllers").glob("*.md")):
        for block in re.split(r"(?m)^## ", p.read_text())[1:]:
            handlers = re.findall(r"(?:Handler[:：]|\*\*Handler:\*\*)\s*[`\[]([^`\]]+)[`\]]", block.split("### 2.")[0])
            # Some cards put the handler in section 1 instead of front matter.
            assert len(handlers) == 1, (p.name, handlers)
            sections = [{"number": int(n), "title": t} for n, t in re.findall(r"(?m)^### (\d+)\.\s*(.*)", block)]
            cards.append({"card": p.relative_to(ROOT).as_posix(), "heading": block.splitlines()[0], "handler": handlers[0], "sections": sections})
    card_by_handler = {c["handler"]: c for c in cards}
    assert len(card_by_handler) == len(cards), "Duplicate fact card handler"
    assert set(card_by_handler) == {e["handler"] for e in indexed}, "Card/index handler mismatch"
    for e in indexed:
        assert card_by_handler[e["handler"]]["card"] == e["card"]
    route_owners = collections.defaultdict(list)
    for e in source:
        for route in e["routes"]:
            route_owners[(e["method"], route)].append(e.get("id", e["handler"]))
    duplicates = [{"method": m, "route": r, "owners": ids} for (m, r), ids in route_owners.items() if len(ids) > 1]
    manifest_path = GT / "source-manifest.yaml"
    if manifest_path.exists():
        recorded = yaml.safe_load(manifest_path.read_text())["migrationBoundary"]["preservedArtifactHashes"]
        artifact_files = [ROOT / item["path"] for item in recorded]
    else:
        # Initial inventory before the stage-0 manifest exists.
        artifact_files = [p for p in GT.rglob("*") if p.is_file() and p.name != ".DS_Store" and p.name not in {"source-manifest.yaml", "dsl-contract.md", "reconstruction-progress.yaml", "stage-0-handoff.md", "stage-0-audit.py"}]
    legacy_hashes = [{"path": p.relative_to(ROOT).as_posix(), "sha256": sha(p.read_bytes())} for p in sorted(artifact_files)]
    behavior_shape = yaml.safe_load((GT / "assembled-behaviors/behaviors.yaml").read_text())
    return {"baseline": baseline,
            "summary": {"operations": len(source), "mainOperations": sum(e["source"]["path"].startswith("src/main/") for e in source),
                        "testOperations": sum(e["source"]["path"].startswith("src/test/") for e in source),
                        "controllers": len({e["source"]["path"] for e in source}), "mappingAnnotationCount": mapping_count,
                        "methodRouteCombinations": len(route_owners), "aliasOperations": sum(len(e["routes"]) > 1 for e in source),
                        "categoryCounts": dict(collections.Counter(e["category"] for e in source)),
                        "legacyStatusCounts": dict(collections.Counter(e["status"] for e in indexed)),
                        "legacyBehaviorCount": len(behavior_shape["behaviors"]),
                        "censusKindCounts": dict(collections.Counter(o["kind"] for o in census["operations"])),
                        "cardCount": len(cards), "cardSectionShapes": dict(collections.Counter(",".join(str(s["number"]) for s in c["sections"]) for c in cards))},
            "endpoints": sorted(source, key=lambda e: e.get("id", e["handler"])),
            "routeSpellingDifferences": differences, "duplicateMethodRoutes": duplicates,
            "identityFindings": findings, "censusAnchorIssues": anchor_issues,
            "censusDeclaredScope": census["sourceScope"], "cards": cards,
            "legacyArtifactHashes": legacy_hashes,
            "legacyArtifactCountsByDirectory": dict(collections.Counter(p.relative_to(GT).parts[0] for p in artifact_files))}


def verify_source_baseline(baseline, manifest=None):
    if manifest is None:
        manifest = yaml.safe_load((GT / "source-manifest.yaml").read_text())
    assert manifest["sourceBaseline"] == baseline, "Source baseline drift"
    dependency = manifest["dependencyBaseline"]
    for item in dependency["checkedPaths"]:
        path = ROOT / item["path"]
        assert path.exists() == item["exists"], "Dependency metadata presence drift: " + item["path"]
        actual_hash = sha(path.read_bytes()) if path.is_file() else None
        assert actual_hash == item["sha256"], "Dependency metadata content drift: " + item["path"]
    return {"sourceBaseline": "PASS", "dependencyMetadataBaseline": "PASS",
            "resolvedDependencyVersions": dependency["resolvedDependencyVersions"],
            "runtimeBuildReproducibility": "NOT_ESTABLISHED"}


def verify_preserved_artifacts(manifest=None):
    if manifest is None:
        manifest = yaml.safe_load((GT / "source-manifest.yaml").read_text())
    recorded = manifest["migrationBoundary"]["preservedArtifactHashes"]
    for item in recorded:
        path = ROOT / item["path"]
        assert path.is_file(), "Recorded pre-existing artifact missing: " + item["path"]
        assert sha(path.read_bytes()) == item["sha256"], "Recorded pre-existing artifact changed: " + item["path"]
    return {"recordedFilesChecked": len(recorded), "status": "PASS", "additionalFilesAllowed": True}


def verify_artifacts(result):
    manifest = yaml.safe_load((GT / "source-manifest.yaml").read_text())
    progress = yaml.safe_load((GT / "reconstruction-progress.yaml").read_text())
    verify_source_baseline(result["baseline"], manifest)
    preserved = verify_preserved_artifacts(manifest)
    assert manifest["endpointScope"]["summary"] == result["summary"], "Inventory summary drift"
    assert manifest["migrationBoundary"]["preservedArtifactHashes"] == result["legacyArtifactHashes"], "Legacy artifact changed"
    assert manifest["indexReconciliation"]["routeSpellingDifferences"] == result["routeSpellingDifferences"]
    actual = {e["id"]: e for e in result["endpoints"]}
    saved = {e["id"]: e for e in manifest["endpoints"]}
    assert set(actual) == set(saved)
    for endpoint_id, e in actual.items():
        for field in ("source", "handler", "method", "routes", "category", "legacyStatus", "card"):
            assert e[field] == saved[endpoint_id][field], (endpoint_id, field)
    statuses = progress["endpoints"]
    assert len(statuses) == len({e["id"] for e in statuses}) == len(actual)
    assert {e["id"] for e in statuses} == set(actual)
    for e in statuses:
        prefix, position = e["inventoryRef"].rsplit("/", 1)
        assert prefix == "source-manifest.yaml#/endpoints"
        assert manifest["endpoints"][int(position)]["id"] == e["id"], "Inventory reference mismatch"
        assert e["definitionRef"] == saved[e["id"]]["definitionRef"]
    assert progress["sourceBaseline"]["treeSha256"] == result["baseline"]["treeSha256"]
    assert all(e["extraction"] == "PENDING" and e["structure"] == "PENDING" and e["semantics"] == "PENDING" for e in statuses)
    assert all(not e["definitionExists"] and not (GT / e["definitionRef"]).exists() for e in statuses)
    assert progress["endpointSummary"]["PENDING"] == len(actual)
    assert progress["endpointSummary"]["SOURCE_TRACED"] == progress["endpointSummary"]["definitionsCreated"] == 0
    assert progress["behaviorSummary"]["assembledUnderNewContract"] == 0
    assert not progress["nextStageExecuted"]
    assert set(progress["stages"]) == {"stage" + str(n) for n in range(7)}, "Seven-stage tracking incomplete"
    for n in range(7):
        stage = progress["stages"]["stage" + str(n)]
        assert stage["handoffRef"] == "reviews/stage-" + str(n) + "-handoff.md"
        review = stage["externalReview"]
        assert review["status"] in {"NOT_REQUESTED", "PENDING", "PASSED", "CHANGES_REQUESTED"}
        if review["status"] in {"PASSED", "CHANGES_REQUESTED"}:
            assert review["evidence"] and (GT / review["evidence"]).is_file(), "Missing external review evidence"
        if n:
            assert stage["status"] == "NOT_STARTED", "Use --verify-source after stage 0, not --verify"
            assert stage["dependsOn"] == "stage" + str(n - 1)
    assert not list((GT / "endpoint-facts/definitions").glob("*.yaml"))
    assert not (GT / "behavior-candidates.yaml").exists()
    contract = (GT / "dsl-contract.md").read_text()
    examples = re.findall(r"```yaml\n([\s\S]*?)\n```", contract)
    assert examples, "Contract YAML illustrations missing"
    for example in examples:
        yaml.safe_load(example)
    for name in ("ACTION", "DECISION", "SWITCH", "LOOP", "TRANSACTION", "ASYNC_SCHEDULE", "END", "CALL"):
        assert name in contract
    assert progress["dslVersion"] in contract, "Contract/progress version mismatch"
    return {"sourceBaseline": "PASS", "inventoryAndProgress": "PASS", "legacyFilesUnchanged": preserved["recordedFilesChecked"],
            "contractYamlIllustrationsParse": len(examples), "newDefinitions": 0, "newBehaviors": 0,
            "fullDslSchemaValidation": "NOT_IMPLEMENTED", "realFlowSemanticValidation": "NOT_PERFORMED",
            "externalReview": progress["stages"]["stage0"]["externalReview"]["status"]}


if __name__ == "__main__":
    modes = set(sys.argv[1:]) & {"--verify", "--verify-source", "--verify-preserved"}
    if len(modes) > 1:
        raise SystemExit("Choose one verification mode per run")
    unknown = set(sys.argv[1:]) - {"--verify", "--verify-source", "--verify-preserved", "--full"}
    if unknown:
        raise SystemExit("Unknown arguments: " + ", ".join(sorted(unknown)))
    if "--verify-source" in modes:
        print(json.dumps(verify_source_baseline(source_baseline()), ensure_ascii=False, indent=2))
        sys.exit(0)
    if "--verify-preserved" in modes:
        print(json.dumps(verify_preserved_artifacts(), ensure_ascii=False, indent=2))
        sys.exit(0)
    result = audit()
    if "--verify" in sys.argv:
        result["stage0Verification"] = verify_artifacts(result)
    print(json.dumps(result if "--full" in sys.argv else {k: v for k, v in result.items() if k not in {"endpoints", "cards", "legacyArtifactHashes", "baseline"}} | {"baseline": {k: v for k, v in result["baseline"].items() if k != "files"}}, ensure_ascii=False, indent=2))
    if result["identityFindings"] or result["duplicateMethodRoutes"] or result["censusAnchorIssues"]:
        sys.exit(1)
