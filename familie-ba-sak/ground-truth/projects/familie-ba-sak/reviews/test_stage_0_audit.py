"""Read-only regression checks; all negative cases change in-memory manifests only."""
import copy
import json
import pathlib
import runpy
import subprocess
import sys
import unittest


class StageZeroAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = pathlib.Path(__file__).with_name("stage-0-audit.py")
        cls.api = runpy.run_path(str(cls.script))
        cls.manifest = cls.api["yaml"].safe_load((cls.api["GT"] / "source-manifest.yaml").read_text())
        cls.baseline = cls.api["source_baseline"]()

    def test_source_baseline_matches(self):
        result = self.api["verify_source_baseline"](self.baseline, self.manifest)
        self.assertEqual(result["sourceBaseline"], "PASS")
        self.assertEqual(result["resolvedDependencyVersions"], "UNKNOWN")

    def test_source_drift_is_rejected(self):
        baseline = copy.deepcopy(self.baseline)
        baseline["treeSha256"] = "0" * 64
        with self.assertRaisesRegex(AssertionError, "Source baseline drift"):
            self.api["verify_source_baseline"](baseline, self.manifest)

    def test_dependency_presence_drift_is_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["dependencyBaseline"]["checkedPaths"][0]["exists"] = True
        with self.assertRaisesRegex(AssertionError, "Dependency metadata presence drift"):
            self.api["verify_source_baseline"](self.baseline, manifest)

    def test_additional_review_files_do_not_change_preserved_set(self):
        recorded = self.manifest["migrationBoundary"]["preservedArtifactHashes"]
        self.assertNotIn(str(pathlib.Path(__file__).relative_to(self.api["ROOT"])), [x["path"] for x in recorded])
        result = self.api["verify_preserved_artifacts"](self.manifest)
        self.assertEqual(result["recordedFilesChecked"], len(recorded))
        self.assertTrue(result["additionalFilesAllowed"])

    def test_existing_file_content_change_is_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["migrationBoundary"]["preservedArtifactHashes"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(AssertionError, "Recorded pre-existing artifact changed"):
            self.api["verify_preserved_artifacts"](manifest)

    def test_existing_file_deletion_is_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        manifest["migrationBoundary"]["preservedArtifactHashes"][0]["path"] = "ground-truth/projects/familie-ba-sak/reviews/nonexistent-regression-fixture"
        with self.assertRaisesRegex(AssertionError, "Recorded pre-existing artifact missing"):
            self.api["verify_preserved_artifacts"](manifest)

    def test_source_only_cli_does_not_run_stage_zero_inventory(self):
        result = subprocess.run([sys.executable, str(self.script), "--verify-source"], capture_output=True, text=True, check=True)
        output = json.loads(result.stdout)
        self.assertEqual(output["sourceBaseline"], "PASS")
        self.assertNotIn("inventoryAndProgress", output)

    def test_mutually_exclusive_modes_are_rejected(self):
        result = subprocess.run([sys.executable, str(self.script), "--verify-source", "--verify"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Choose one verification mode", result.stderr)


if __name__ == "__main__":
    unittest.main()
