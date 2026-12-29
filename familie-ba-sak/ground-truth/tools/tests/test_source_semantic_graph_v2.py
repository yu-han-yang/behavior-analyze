import copy
import importlib.util
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "ground-truth" / "tools"
SPEC = ROOT / "ground-truth" / "spec" / "source-semantic-graph-format-v2.yaml"
PILOT = ROOT / "ground-truth" / "source-oracle-v2-pilot"


def load_validator():
    spec = importlib.util.spec_from_file_location(
        "validate_source_semantic_graph_v2",
        TOOLS / "validate_source_semantic_graph_v2.py",
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class SourceSemanticGraphV2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_validator()
        cls.registry = yaml.safe_load(SPEC.read_text(encoding="utf-8"))

    def schema_errors(self, value, kind):
        return self.validator.schema_errors(value, kind, self.registry)

    def test_schema_rejects_invalid_root_kind(self):
        scope = yaml.safe_load((PILOT / "source-scope.yaml").read_text(encoding="utf-8"))
        scope["roots"][0]["kind"] = "MAGIC"
        errors = self.schema_errors(scope, "SOURCE_SEMANTIC_SCOPE_V2")
        self.assertTrue(any("roots[0].kind" in error for error in errors), errors)

    def test_schema_rejects_invalid_outcome_and_scenario_defined_fact(self):
        paths = yaml.safe_load((PILOT / "scenario-paths.yaml").read_text(encoding="utf-8"))
        paths["paths"][0]["outcome"] = "MAYBE"
        paths["paths"][0]["writes"] = [{"invented": True}]
        errors = self.schema_errors(paths, "SCENARIO_PATHS_V2")
        self.assertTrue(any("outcome" in error for error in errors), errors)
        self.assertTrue(any("writes" in error for error in errors), errors)

    def test_schema_rejects_wrong_rollback_scope_and_missing_source_identity(self):
        graph = yaml.safe_load((PILOT / "source-semantic-graph.yaml").read_text(encoding="utf-8"))
        graph["writes"][0]["rollbackScope"] = "LOCAL_TRANSACTION"
        del graph["nodes"][0]["sourceIdentity"]
        errors = self.schema_errors(graph, "SOURCE_SEMANTIC_GRAPH_V2")
        self.assertTrue(any("rollbackScope" in error for error in errors), errors)
        self.assertTrue(any("sourceIdentity" in error for error in errors), errors)

    def test_schema_rejects_undeclared_graph_field(self):
        graph = yaml.safe_load((PILOT / "source-semantic-graph.yaml").read_text(encoding="utf-8"))
        graph["reviewedBy"] = "the author"
        errors = self.schema_errors(graph, "SOURCE_SEMANTIC_GRAPH_V2")
        self.assertTrue(any("reviewedBy" in error for error in errors), errors)

    def test_bundle_semantics_and_release_gate(self):
        result = self.validator.validate_bundle(PILOT, SPEC)
        self.assertEqual([], result["errors"], result["errors"])
        self.assertEqual("PASS", result["authorValidation"])
        self.assertEqual("PENDING_INDEPENDENT_REVIEW", result["releaseStatus"])
        self.assertFalse(result["releaseEligible"])

    def test_path_contradiction_call_contract_and_invented_correlation_fail(self):
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            for source in PILOT.glob("*.yaml"):
                (temp / source.name).write_bytes(source.read_bytes())
            paths = yaml.safe_load((temp / "scenario-paths.yaml").read_text(encoding="utf-8"))
            first_assignment = paths["paths"][0]["conditionAssignments"][0]
            paths["paths"][0]["conditionAssignments"].append({
                "conditionRef": first_assignment["conditionRef"],
                "value": "FALSE" if first_assignment["value"] == "TRUE" else "TRUE",
            })
            (temp / "scenario-paths.yaml").write_text(yaml.safe_dump(paths, sort_keys=False), encoding="utf-8")
            result = self.validator.validate_bundle(temp, SPEC)
            self.assertTrue(any("contradict" in error.lower() for error in result["errors"]), result["errors"])

            (temp / "scenario-paths.yaml").write_bytes((PILOT / "scenario-paths.yaml").read_bytes())
            graph = yaml.safe_load((temp / "source-semantic-graph.yaml").read_text(encoding="utf-8"))
            call_edge = next(edge for edge in graph["edges"] if edge["kind"] == "CALL")
            del call_edge["returnContinuationRef"]
            flow = graph["valueFlows"][0]
            flow["sinkValueRef"] = "value.invented"
            (temp / "source-semantic-graph.yaml").write_text(yaml.safe_dump(graph, sort_keys=False), encoding="utf-8")
            result = self.validator.validate_bundle(temp, SPEC)
            joined = "\n".join(result["errors"])
            self.assertIn("returnContinuationRef", joined)
            self.assertIn("value.invented", joined)

    def test_local_commit_after_rethrow_without_independent_boundary_fails(self):
        with tempfile.TemporaryDirectory() as temp_name:
            temp = Path(temp_name)
            for source in PILOT.glob("*.yaml"):
                (temp / source.name).write_bytes(source.read_bytes())
            graph = yaml.safe_load((temp / "source-semantic-graph.yaml").read_text(encoding="utf-8"))
            rethrow = next(exit_ for exit_ in graph["exits"] if exit_["kind"] == "RETHROW")
            rethrow["localDisposition"] = "PARTIAL_COMMIT"
            (temp / "source-semantic-graph.yaml").write_text(yaml.safe_dump(graph, sort_keys=False), encoding="utf-8")
            result = self.validator.validate_bundle(temp, SPEC)
            self.assertTrue(any("rethrow" in error.lower() for error in result["errors"]), result["errors"])

    def test_internal_or_self_filled_attestation_cannot_release(self):
        result = self.validator.validate_bundle(
            PILOT,
            SPEC,
            attestation_path=PILOT / "manual-adjudications.yaml",
        )
        self.assertFalse(result["releaseEligible"])
        self.assertTrue(any("external attestation" in error.lower() for error in result["releaseErrors"]))

    def test_deterministic_canonical_hash(self):
        first = self.validator.canonical_bundle_hash(PILOT)
        second = self.validator.canonical_bundle_hash(PILOT)
        self.assertEqual(first, second)
        self.assertEqual(64, len(first))


if __name__ == "__main__":
    unittest.main()
