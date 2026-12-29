import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "ground-truth" / "tools"


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SourceSemanticFrontendV2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frontend = load_module("source_semantic_frontend_v2", "source_semantic_frontend_v2.py")
        cls.audit = load_module("source_semantic_audit_scanner_v2", "source_semantic_audit_scanner_v2.py")

    def make_project(self, body: str):
        temp = tempfile.TemporaryDirectory()
        root = Path(temp.name)
        source = root / "src/main/kotlin/example/Pilot.kt"
        source.parent.mkdir(parents=True)
        source.write_text(body, encoding="utf-8")
        scope = {
            "schemaVersion": "2.0",
            "artifactKind": "SOURCE_SEMANTIC_SCOPE_V2",
            "projectRef": "fixture",
            "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW",
            "sourceSnapshot": {
                "algorithm": "sha256(sorted(relativePath + NUL + fileSha256 + newline))",
                "treeHash": "0" * 64,
                "fileCount": 1,
            },
            "allowedSourceSuffixes": [".kt", ".java"],
            "scanBoundary": {
                "includePrefixes": ["src/main"],
                "excludePrefixes": [],
                "packagePrefixes": ["example"],
                "maxCallDepth": 4,
            },
            "roots": [{
                "operationRef": "fixture.operation",
                "kind": "COMMAND",
                "rootSymbol": "example.Pilot.run",
                "rootLocation": {"sourcePath": "src/main/kotlin/example/Pilot.kt", "line": 5},
            }],
            "protectedBaseline": {
                "sourceTree": "0" * 64,
                "v1PilotTree": "0" * 64,
                "calibrationV2Tree": "0" * 64,
                "annotationsTree": "0" * 64,
                "v1SemanticImplementationTree": "0" * 64,
                "sourceFactImplementationTree": "0" * 64,
            },
            "constructionIsolation": {
                "status": "NOT_CONTAMINATED",
                "allowedInputs": ["source", "scope"],
                "prohibitedInputs": ["annotations", "V1", "calibration"],
                "forbiddenReadAudit": [],
            },
        }
        scope_path = root / "source-scope.yaml"
        scope_path.write_text(yaml.safe_dump(scope, sort_keys=False), encoding="utf-8")
        return temp, root, scope_path, source

    def test_source_mutation_changes_candidates_but_comment_does_not(self):
        original = """package example
class Pilot(private val store: Store) {
  @Transactional
  fun run(input: String) {
    if (input.isBlank()) throw IllegalArgumentException()
    store.save(input)
    unknownReceiver.send(input)
  }
}
"""
        temp, root, scope, source = self.make_project(original)
        self.addCleanup(temp.cleanup)
        first = self.frontend.extract(root, scope)
        self.assertTrue(first["candidates"])
        self.assertTrue(any(c["syntacticKind"] == "BRANCH" for c in first["candidates"]))
        self.assertTrue(any(c["resolutionStatus"] == "UNRESOLVED" for c in first["candidates"]))

        source.write_text(original.replace("store.save(input)", "store.delete(input)"), encoding="utf-8")
        changed = self.frontend.extract(root, scope)
        self.assertNotEqual(
            [(c["stableId"], c["snippetHash"]) for c in first["candidates"]],
            [(c["stableId"], c["snippetHash"]) for c in changed["candidates"]],
        )

        source.write_text(original.replace("class Pilot", "// harmless comment\nclass Pilot"), encoding="utf-8")
        commented = self.frontend.extract(root, scope)
        self.assertEqual(
            [(c["syntacticKind"], c["snippetHash"]) for c in first["candidates"]],
            [(c["syntacticKind"], c["snippetHash"]) for c in commented["candidates"]],
        )

    def test_stable_id_depends_on_required_source_tuple(self):
        base = {
            "sourcePath": "a.kt",
            "enclosingSymbol": "x.y",
            "sourceRange": {"start": {"line": 2, "column": 3}, "end": {"line": 2, "column": 9}},
            "syntacticRole": "CALL",
        }
        first = self.frontend.stable_candidate_id(**base)
        changed = copy.deepcopy(base)
        changed["syntacticRole"] = "BRANCH"
        self.assertNotEqual(first, self.frontend.stable_candidate_id(**changed))

    def test_audit_is_independent_and_overapproximates(self):
        body = """package example
class Pilot(private val client: RemoteClient) {
  fun run(input: String) {
    for (item in listOf(input)) {
      try { client.post(item) } catch (e: Exception) { throw e }
    }
  }
}
"""
        temp, root, scope, _, = self.make_project(body)
        self.addCleanup(temp.cleanup)
        audited = self.audit.scan(root, scope)
        kinds = {c["surfaceKind"] for c in audited["candidates"]}
        self.assertTrue({"LOOP", "CALL", "EXCEPTION"}.issubset(kinds))
        audit_source = (TOOLS / "source_semantic_audit_scanner_v2.py").read_text(encoding="utf-8")
        self.assertNotIn("source_semantic_frontend_v2", audit_source)
        self.assertNotIn("assemble_source_semantic_graph_v2", audit_source)

    def test_generic_tools_contain_no_pilot_business_registry(self):
        forbidden = [
            "CANDIDATE_SPECS",
            "fixed 51",
            "BehandlingController",
            "JournalførVedtaksbrevTask",
            "OpprettOppgaveTask",
        ]
        for filename in [
            "source_semantic_frontend_v2.py",
            "source_semantic_audit_scanner_v2.py",
            "assemble_source_semantic_graph_v2.py",
            "validate_source_semantic_graph_v2.py",
        ]:
            text = (TOOLS / filename).read_text(encoding="utf-8")
            for token in forbidden:
                self.assertNotIn(token, text, f"{token} leaked into {filename}")


if __name__ == "__main__":
    unittest.main()
