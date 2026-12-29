#!/usr/bin/env python3
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "ground-truth" / "tools"
sys.path.insert(0, str(TOOLS))

from validate_source_fact_cards import assembly_preview, validate_document  # noqa: E402


CARDS = ROOT / "ground-truth" / "projects" / "familie-ba-sak" / "calibration" / "source-fact-cards.yaml"


class SourceFactCardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.document = yaml.safe_load(CARDS.read_text(encoding="utf-8"))

    def validate(self, document):
        return validate_document(document, ROOT)

    def test_calibration_set_is_source_valid(self) -> None:
        result = self.validate(self.document)
        self.assertEqual(result.errors, [])
        self.assertEqual(result.warnings, [])

    def test_preview_is_explicitly_not_ground_truth_and_has_multiple_outcome_classes(self) -> None:
        preview = assembly_preview(self.document)
        self.assertEqual(preview["releaseGate"], "NOT_GROUND_TRUTH")
        self.assertGreater(preview["totals"]["requiredScenarios"], preview["totals"]["cards"])
        self.assertEqual(preview["totals"]["behaviorTargets"], 14)
        complaint = next(item for item in preview["behaviors"] if item["behaviorTarget"] == "create-complaint-reassessment")
        self.assertEqual(set(complaint["scenarioOutcomeCounts"]), {"SUCCESS", "BUSINESS_FAILURE", "RECOVERED"})

    def test_related_operations_are_not_merged_into_one_behavior(self) -> None:
        preview = assembly_preview(self.document)
        targets = {item["behaviorTarget"] for item in preview["behaviors"]}
        self.assertTrue(
            {
                "place-treatment-on-hold",
                "update-treatment-hold",
                "resume-treatment",
                "save-corrected-decision",
                "deactivate-corrected-decision",
                "save-corrected-back-payment",
                "deactivate-corrected-back-payment",
            }
            <= targets
        )

    def test_scenario_partition_cannot_be_assigned_to_multiple_behaviors(self) -> None:
        document = copy.deepcopy(self.document)
        card = next(item for item in document["cards"] if item["id"] == "sfc.treatment-hold.lifecycle")
        duplicate = card["assembly"]["behaviorTargets"]["place-treatment-on-hold"][0]
        card["assembly"]["behaviorTargets"]["resume-treatment"].append(duplicate)
        result = self.validate(document)
        self.assertTrue(any("assigned to more than one Behavior" in error for error in result.errors))

    def test_relational_state_placeholders_are_rejected(self) -> None:
        document = copy.deepcopy(self.document)
        mutation = next(effect for card in document["cards"] for effect in card["effects"] if effect["kind"] == "MUTATION")
        mutation["stateBefore"] = "CURRENT_FRIST"
        mutation["stateAfter"] = "REQUESTED_FRIST"
        result = self.validate(document)
        self.assertTrue(any("relational/wildcard state is forbidden" in error for error in result.errors))

    def test_disguised_relational_state_placeholders_are_rejected(self) -> None:
        document = copy.deepcopy(self.document)
        mutation = next(effect for card in document["cards"] for effect in card["effects"] if effect["kind"] == "MUTATION")
        mutation["stateBefore"] = "CONCRETE_PREVIOUS_STATUS"
        mutation["stateAfter"] = "READY_OR_CLOSED"
        result = self.validate(document)
        self.assertTrue(any("relational/wildcard state is forbidden" in error for error in result.errors))

    def test_value_flow_must_be_quoted_from_mutation_evidence(self) -> None:
        document = copy.deepcopy(self.document)
        mutation = next(
            effect
            for card in document["cards"]
            for effect in card["effects"]
            if effect.get("valueFlow") is not None
        )
        mutation["valueFlow"]["sourceAfterExpression"] = "invented.source.value"
        result = self.validate(document)
        self.assertTrue(any("expression is not present in the mutation evidence" in error for error in result.errors))

    def test_fabricated_task_type_is_rejected(self) -> None:
        document = copy.deepcopy(self.document)
        task = next(effect for card in document["cards"] for effect in card["effects"] if effect["kind"] == "TASK")
        task["taskType"] = "SyntheticTaskType"
        result = self.validate(document)
        self.assertTrue(any("must contain the exact taskType literal" in error for error in result.errors))

    def test_fabricated_aggregate_domain_value_is_rejected(self) -> None:
        document = copy.deepcopy(self.document)
        hold = next(item for item in document["aggregateCalibrations"] if item["aggregateRef"] == "SettPåVent")
        reason = next(item for item in hold["stateDimensions"] if item["name"] == "reason")
        reason["domainValues"].append("AUTOMATICALLY_INVENTED_REASON")
        result = self.validate(document)
        self.assertTrue(any("is not declared" in error for error in result.errors))

    def test_uncovered_branch_is_rejected(self) -> None:
        document = copy.deepcopy(self.document)
        card = document["cards"][1]
        omitted = card["branches"][0]["id"]
        for partition in card["assembly"]["requiredScenarioPartitions"]:
            partition["branchRefs"] = [ref for ref in partition["branchRefs"] if ref != omitted]
        result = self.validate(document)
        self.assertTrue(any("branches not assigned to scenario partitions" in error for error in result.errors))

    def test_generic_observable_result_is_rejected(self) -> None:
        document = copy.deepcopy(self.document)
        interaction = next(effect for card in document["cards"] for effect in card["effects"] if effect["kind"] == "INTERACTION")
        interaction["locallyObservableResult"]["success"] = "call succeeds"
        result = self.validate(document)
        self.assertTrue(any("must be concrete and source-specific" in error for error in result.errors))


if __name__ == "__main__":
    unittest.main()
