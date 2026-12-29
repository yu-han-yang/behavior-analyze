#!/usr/bin/env python3
from __future__ import annotations

import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "ground-truth" / "tools"
sys.path.insert(0, str(TOOLS))

from source_analysis import source_model  # noqa: E402
from validate_source_fact_cards_v2 import compute_equivalence_signature, validate_document  # noqa: E402


CONTROLLER = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#opprettBehandling"
SERVICE = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt#opprettBehandling"
AGGREGATE = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/Behandling.kt#Behandling"
CLIENT = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#patchOppgave"


def binding(name: str, expression: str | None = None) -> dict[str, str]:
    return {"name": name, "expression": expression or name}


def valid_fixture() -> dict:
    document = {
        "schemaVersion": "2.0",
        "artifactKind": "SOURCE_FACT_CARD_CALIBRATION_SET_V2",
        "projectRef": "familie-ba-sak",
        "sourceRevision": "working-tree",
        "releaseGate": "NOT_GROUND_TRUTH",
        "status": "SOURCE_VERIFIED",
        "verification": {
            "method": "SOURCE_TRACE_REVIEW",
            "reviewedEvidence": [CONTROLLER, SERVICE, CLIENT],
            "closedAlternativeRefs": ["alt.new", "alt.reuse"],
            "reviewerConclusion": "SOURCE_PATHS_CLOSED",
        },
        "operationRoots": [{
            "operationRef": "op.create-treatment",
            "kind": "HTTP",
            "sourceSymbol": CONTROLLER,
            "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt:49-50",
            "inputBindings": [binding("treatmentId", "nyBehandling.fagsakId")],
            "frameworkLifecycle": {"transactionOwner": "BehandlingService.opprettBehandling"},
            "triggerCondition": "POST behandling",
            "entryNodeRef": "node.entry",
        }],
        "executionNodes": [
            {
                "id": "node.entry", "kind": "VALIDATE", "sourceSymbol": CONTROLLER,
                "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt:50-58",
                "callKind": "ROOT", "transactionSegmentRef": "tx.local", "loopRef": None,
                "branchRef": None, "inputs": [binding("treatmentId")], "outputs": [binding("validatedId")],
            },
            {
                "id": "node.read", "kind": "READ", "sourceSymbol": SERVICE,
                "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:72-74",
                "callKind": "SERVICE_CALL", "transactionSegmentRef": "tx.local", "loopRef": None,
                "branchRef": "branch.existing", "inputs": [binding("validatedId")], "outputs": [binding("preStatus")],
            },
            {
                "id": "node.remote", "kind": "INTERACTION", "sourceSymbol": CLIENT,
                "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt:234-247",
                "callKind": "REMOTE_CALL", "transactionSegmentRef": "tx.remote", "loopRef": None,
                "branchRef": None, "inputs": [binding("remoteTaskId")], "outputs": [binding("patchedId")],
            },
            {
                "id": "node.write", "kind": "MUTATION", "sourceSymbol": SERVICE,
                "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:105-115",
                "callKind": "REPOSITORY_CALL", "transactionSegmentRef": "tx.db", "loopRef": None,
                "branchRef": "branch.existing", "inputs": [binding("preStatus")], "outputs": [binding("closedStatus")],
            },
            {
                "id": "node.return", "kind": "RETURN", "sourceSymbol": CONTROLLER,
                "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt:64-69",
                "callKind": "OPERATION_RETURN", "transactionSegmentRef": "tx.local", "loopRef": None,
                "branchRef": None, "inputs": [binding("closedStatus")], "outputs": [binding("responseId")],
            },
        ],
        "executionEdges": [
            {"id": "edge.entry-read", "from": "node.entry", "to": "node.read", "kind": "SYNC", "conditionRef": None,
             "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt:50-60", "valueBindings": [binding("validatedId")]},
            {"id": "edge.read-remote", "from": "node.read", "to": "node.remote", "kind": "BRANCH", "conditionRef": "alt.new",
             "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:76-105", "valueBindings": [binding("remoteTaskId")]},
            {"id": "edge.remote-write", "from": "node.remote", "to": "node.write", "kind": "SUCCESS", "conditionRef": None,
             "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:105-115", "valueBindings": [binding("patchedId")]},
            {"id": "edge.write-return", "from": "node.write", "to": "node.return", "kind": "SYNC", "conditionRef": None,
             "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt:60-69", "valueBindings": [binding("responseId")]},
        ],
        "branchConditions": [{
            "id": "branch.existing", "operationRootRef": "op.create-treatment",
            "expression": "return if (aktivBehandling == null || aktivBehandling.status == AVSLUTTET) {",
            "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:76",
            "alternatives": [
                {"id": "alt.new", "kind": "IF", "condition": "new instance", "nodeRefs": ["node.remote", "node.write"],
                 "disposition": "SCENARIO", "scenarioRefs": ["scenario.success"], "exclusionReason": None},
                {"id": "alt.reuse", "kind": "ELSE", "condition": "existing instance", "nodeRefs": [],
                 "disposition": "EXCLUDED", "scenarioRefs": [], "exclusionReason": "outside this minimal fixture",
                 "exclusionEvidence": SERVICE},
            ],
            "exhaustiveness": "SOURCE_EXHAUSTIVE", "mutuallyExclusive": True,
            "affectedNodes": ["node.read", "node.remote", "node.write"],
        }],
        "aggregateCatalog": [{
            "aggregateRef": "aggregate.treatment", "identityExpression": "behandling.id", "identityEvidence": AGGREGATE,
            "businessRole": "CORE",
            "stateDimensions": ["status"], "domainValues": {"status": ["OPEN", "CLOSED"]},
            "dynamicValueDimensions": ["deadline", "reasonText"],
            "persistenceMechanism": ["REPOSITORY_SAVE", "DIRTY_CHECKING"],
        }],
        "aggregateReads": [{
            "id": "read.status", "aggregateRef": "aggregate.treatment", "instanceRef": "treatmentId",
            "stateDimension": "status", "queryOrExpression": "finnAktivForFagsak", "possibleValues": ["OPEN", "CLOSED"],
            "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:72",
            "producesPreStateFor": ["write.status"],
        }],
        "aggregateWrites": [{
            "id": "write.status", "aggregateRef": "aggregate.treatment", "instanceRef": "treatmentId",
            "stateDimension": "status", "mechanism": "REPOSITORY_SAVE", "oldValue": "OPEN", "newValue": "CLOSED",
            "valueFlow": None, "conditionRef": "alt.new", "transactionSegmentRef": "tx.db",
            "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt:105-115",
            "nodeRef": "node.write",
        }],
        "interactions": [{
            "id": "interaction.patch-task", "callerServiceRef": "BehandlingService",
            "callerOperationRefs": ["op.create-treatment"], "callerComponentRef": "OppgaveService",
            "localClientComponentRef": "IntegrasjonClient", "targetServiceRef": "oppgave",
            "targetIdentityEvidence": CLIENT, "transport": "HTTP",
            "operation": {"kind": "HTTP_ENDPOINT", "name": "PATCH /oppgave/{id}/oppdater"},
            "requestBindings": [binding("remoteTaskId", "patchOppgave.id")],
            "correlationBindings": [{"from": "treatmentId", "to": "remoteTaskId"}],
            "responseBindings": [binding("patchedId", "OppgaveResponse.oppgaveId")],
            "successObservation": "OppgaveResponse", "failureModes": ["RessursException"],
            "recoveryBehavior": {"kind": "PROPAGATE", "interactionRef": None},
            "transactionSegmentRef": "tx.remote",
            "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt:234-247",
            "nodeRef": "node.remote",
        }],
        "transactionSegments": [
            {"id": "tx.local", "kind": "NO_TRANSACTION", "entryNode": "node.entry", "exitNode": "node.return",
             "includedNodes": ["node.entry", "node.read", "node.return"], "commitPoint": None,
             "rollbackScope": [], "nonRollbackableEffects": [], "evidence": [CONTROLLER]},
            {"id": "tx.remote", "kind": "REMOTE_BOUNDARY", "entryNode": "node.remote", "exitNode": "node.remote",
             "includedNodes": ["node.remote"], "commitPoint": "node.remote", "rollbackScope": [],
             "nonRollbackableEffects": ["interaction.patch-task"], "evidence": [CLIENT]},
            {"id": "tx.db", "kind": "DATABASE_TRANSACTION", "entryNode": "node.write", "exitNode": "node.write",
             "includedNodes": ["node.write"], "commitPoint": "node.write", "rollbackScope": ["write.status"],
             "nonRollbackableEffects": [], "evidence": [SERVICE]},
        ],
        "loops": [],
        "behaviorTargets": [{
            "id": "behavior.create-treatment", "goal": "Create and return a treatment",
            "operationRootRefs": ["op.create-treatment"], "observationBoundary": "BUSINESS_RETURN",
            "includedAggregateRefs": ["aggregate.treatment"], "includedInteractionRefs": ["interaction.patch-task"],
            "synchronousContinuationRefs": ["node.write", "node.return"],
            "exclusionBoundary": "only the new-instance partition is in this minimal fixture",
        }],
        "scenarioPartitions": [{
            "id": "scenario.success", "behaviorTargetRef": "behavior.create-treatment",
            "operationRootRef": "op.create-treatment", "pathConditionRefs": ["alt.new"],
            "orderedNodeRefs": ["node.entry", "node.read", "node.remote", "node.write", "node.return"],
            "stateBindings": {"treatmentStatus": {"aggregateRef": "aggregate.treatment", "instanceRef": "treatmentId", "stateDimension": "status"}},
            "initialState": {"treatmentStatus": "OPEN"},
            "transitions": [{"stateRef": "treatmentStatus", "aggregateWriteRef": "write.status", "from": "OPEN", "to": "CLOSED"}],
            "finalState": {"treatmentStatus": "CLOSED"},
            "interactionRefs": ["interaction.patch-task"], "transactionSegmentRefs": ["tx.local", "tx.remote", "tx.db"],
            "loopBindings": [], "outcome": "SUCCESS", "commitDisposition": "COMMITTED", "partialEffects": [],
            "equivalenceSignature": {}, "mergedPathVariants": [], "evidence": [CONTROLLER, SERVICE, CLIENT],
        }],
        "unresolved": [],
    }
    scenario = document["scenarioPartitions"][0]
    scenario["equivalenceSignature"] = compute_equivalence_signature(
        scenario,
        {item["id"]: item for item in document["executionNodes"]},
        {item["id"]: item for item in document["aggregateWrites"]},
        {item["id"]: item for item in document["interactions"]},
    )
    return document


def refresh_signature(document: dict) -> None:
    nodes = {item["id"]: item for item in document["executionNodes"]}
    writes = {item["id"]: item for item in document["aggregateWrites"]}
    interactions = {item["id"]: item for item in document["interactions"]}
    for scenario in document["scenarioPartitions"]:
        scenario["equivalenceSignature"] = compute_equivalence_signature(scenario, nodes, writes, interactions)


class SourceFactCardV2SemanticTest(unittest.TestCase):
    maxDiff = None

    def assert_valid(self, document: dict | None = None) -> None:
        result = validate_document(document or valid_fixture(), ROOT, strict=True)
        self.assertEqual(result.errors, [], result.errors)
        self.assertEqual(result.warnings, [], result.warnings)

    def assert_invalid_then_valid(self, mutate, message: str) -> None:
        bad = valid_fixture()
        mutate(bad)
        result = validate_document(bad, ROOT, strict=False)
        self.assertTrue(any(message in item for item in result.errors), result.errors)
        self.assert_valid()

    def test_00_minimal_typed_fixture_is_valid(self) -> None:
        self.assert_valid()

    def test_01_undeclared_aggregate_write_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["aggregateWrites"][0].update(aggregateRef="aggregate.missing"), "undeclared Aggregate")

    def test_02_undeclared_state_dimension_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["aggregateWrites"][0].update(stateDimension="invented"), "undeclared stateDimension")

    def test_03_illegal_enum_value_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["aggregateWrites"][0].update(newValue="MAGIC"), "finite domain")

    def test_04_placeholder_state_fails(self) -> None:
        def mutate(d):
            d["aggregateCatalog"][0]["domainValues"]["status"].append("CURRENT_STATUS")
            d["aggregateWrites"][0]["oldValue"] = "CURRENT_STATUS"
        self.assert_invalid_then_valid(mutate, "placeholder")

    def test_05_initial_state_mismatch_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["scenarioPartitions"][0]["initialState"].update(treatmentStatus="CLOSED"), "first transition from")

    def test_06_discontinuous_transition_chain_fails(self) -> None:
        def mutate(d):
            d["scenarioPartitions"][0]["transitions"].append(copy.deepcopy(d["scenarioPartitions"][0]["transitions"][0]))
        self.assert_invalid_then_valid(mutate, "not continuous")

    def test_07_final_state_mismatch_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["scenarioPartitions"][0]["finalState"].update(treatmentStatus="OPEN"), "last transition to")

    def test_08_branch_owned_by_wrong_operation_fails(self) -> None:
        def mutate(d):
            other = copy.deepcopy(d["operationRoots"][0])
            other["operationRef"] = "op.other"
            d["operationRoots"].append(other)
            d["branchConditions"][0]["operationRootRef"] = "op.other"
        self.assert_invalid_then_valid(mutate, "different Operation")

    def test_09_duplicate_branch_in_scenario_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["scenarioPartitions"][0]["pathConditionRefs"].append("alt.new"), "repeated in one Scenario")

    def test_10_service_boundary_is_not_a_terminal(self) -> None:
        def mutate(d):
            d["scenarioPartitions"][0]["orderedNodeRefs"] = ["node.entry", "node.read"]
        self.assert_invalid_then_valid(mutate, "truncated before")

    def test_11_post_and_recovery_get_cannot_be_one_interaction(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["interactions"][0]["operation"].update(name="POST /journal then GET /journal"), "combines more than one")

    def test_12_two_event_types_cannot_be_one_interaction(self) -> None:
        def mutate(d):
            d["interactions"][0]["operation"] = {"kind": "EVENT_TYPE", "name": "SAKSTATISTIKK+BEHANDLINGSTATISTIKK", "eventTypes": ["SAK", "BEHANDLING"]}
            d["interactions"][0]["operationEvidence"] = {"sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt:64-65"}
        self.assert_invalid_then_valid(mutate, "combines more than one")

    def test_13_fabricated_task_type_fails(self) -> None:
        def mutate(d):
            d["interactions"][0]["operation"] = {"kind": "TASK_TYPE", "name": "SyntheticTask"}
            d["interactions"][0]["operationEvidence"] = {"sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt:64-65"}
        self.assert_invalid_then_valid(mutate, "not the exact source value")

    def test_14_missing_correlation_value_flow_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["interactions"][0].update(correlationBindings=[]), "real input/output value-flow")

    def test_15_remote_success_cannot_be_full_rollback(self) -> None:
        def mutate(d):
            scenario = d["scenarioPartitions"][0]
            scenario.update(outcome="TECHNICAL_FAILURE", commitDisposition="FULL_ROLLBACK")
            refresh_signature(d)
        self.assert_invalid_then_valid(mutate, "FULL_ROLLBACK impossible")

    def test_16_first_and_middle_loop_failure_cannot_merge(self) -> None:
        def mutate(d):
            d["loops"] = [{
                "id": "loop.tasks", "operationRootRef": "op.create-treatment", "collectionExpression": "oppgaver",
                "itemIdentity": "oppgave.id", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt:169-179",
                "zeroItemPath": "node.return", "perItemEntry": "node.remote", "perItemExit": "node.write",
                "itemBranchRefs": [], "completedItemEffects": ["interaction.patch-task"],
                "failurePositions": ["FIRST_ITEM", "MIDDLE_ITEM"], "continuationAfterLoop": "node.return",
            }]
            d["executionNodes"][2]["loopRef"] = "loop.tasks"
            scenario = d["scenarioPartitions"][0]
            scenario["loopBindings"] = [{"loopRef": "loop.tasks", "failurePosition": "FIRST_ITEM", "completedItemCount": 0, "completedItemEffects": []}]
            refresh_signature(d)
            first = copy.deepcopy(scenario["equivalenceSignature"])
            middle = copy.deepcopy(first)
            middle["loopProgress"][0].update(failurePosition="MIDDLE_ITEM", completedItemCount=1, completedItemEffects=["interaction.patch-task"])
            scenario["mergedPathVariants"] = [{"pathRef": "first", "effectSignature": first}, {"pathRef": "middle", "effectSignature": middle}]
        self.assert_invalid_then_valid(mutate, "non-equivalent effect signature")

    def test_17_task_completion_without_do_task_causality_fails(self) -> None:
        def mutate(d):
            root = copy.deepcopy(d["operationRoots"][0])
            root.update(operationRef="op.completion", kind="TASK_COMPLETION")
            d["operationRoots"].append(root)
        self.assert_invalid_then_valid(mutate, "doTask causality")

    def test_18_callback_first_save_failure_cannot_claim_completed_effect(self) -> None:
        def mutate(d):
            scenario = d["scenarioPartitions"][0]
            scenario.update(outcome="TECHNICAL_FAILURE", commitDisposition="FULL_ROLLBACK", partialEffects=["write.status"])
            d["transactionSegments"][1]["nonRollbackableEffects"] = []
            refresh_signature(d)
        self.assert_invalid_then_valid(mutate, "partialEffects require PARTIAL_FAILURE")

    def test_19_callback_second_save_failure_lists_first_effect(self) -> None:
        def mutate(d):
            scenario = d["scenarioPartitions"][0]
            scenario.update(outcome="PARTIAL_FAILURE", commitDisposition="PARTIAL_COMMIT", partialEffects=[])
            refresh_signature(d)
        self.assert_invalid_then_valid(mutate, "committed or non-rollbackable")

    def test_20_optional_task_true_false_cannot_merge(self) -> None:
        def mutate(d):
            scenario = d["scenarioPartitions"][0]
            expected = copy.deepcopy(scenario["equivalenceSignature"])
            without_task = copy.deepcopy(expected)
            expected["taskNodeRefs"] = ["node.synthetic-task"]
            scenario["mergedPathVariants"] = [
                {"pathRef": "task-created", "effectSignature": expected},
                {"pathRef": "task-skipped", "effectSignature": without_task},
            ]
        self.assert_invalid_then_valid(mutate, "non-equivalent effect signature")

    def test_21_no_remote_call_is_not_whole_behavior_noop(self) -> None:
        def mutate(d):
            d["scenarioPartitions"][0].update(outcome="NO_OP", commitDisposition="NO_LOCAL_CHANGE")
            refresh_signature(d)
        self.assert_invalid_then_valid(mutate, "does not make an effectful Behavior NO_OP")

    def test_22_catch_recovery_is_not_technical_failure(self) -> None:
        def mutate(d):
            d["branchConditions"][0]["alternatives"][0].update(kind="CATCH", rethrows=False)
            d["scenarioPartitions"][0].update(outcome="TECHNICAL_FAILURE")
            refresh_signature(d)
        self.assert_invalid_then_valid(mutate, "is RECOVERED")

    def test_23_different_aggregate_instances_cannot_merge(self) -> None:
        def mutate(d):
            scenario = d["scenarioPartitions"][0]
            expected = copy.deepcopy(scenario["equivalenceSignature"])
            other = copy.deepcopy(expected)
            other["instanceRefs"] = ["oldTreatmentId"]
            scenario["mergedPathVariants"] = [
                {"pathRef": "new", "effectSignature": expected},
                {"pathRef": "old", "effectSignature": other},
            ]
        self.assert_invalid_then_valid(mutate, "non-equivalent effect signature")

    def test_24_branch_evidence_cannot_be_reused_across_operations(self) -> None:
        def mutate(d):
            other = copy.deepcopy(d["operationRoots"][0])
            other["operationRef"] = "op.other"
            d["operationRoots"].append(other)
            branch = copy.deepcopy(d["branchConditions"][0])
            branch["id"] = "branch.cross-operation"
            branch["operationRootRef"] = "op.other"
            branch["alternatives"][0]["id"] = "alt.other-a"
            branch["alternatives"][1]["id"] = "alt.other-b"
            d["branchConditions"].append(branch)
        self.assert_invalid_then_valid(mutate, "reused across Operations")

    def test_25_ferdigstill_service_return_is_not_operation_terminal(self) -> None:
        def mutate(d):
            node = d["executionNodes"][-1]
            node.update(
                sourceSymbol="src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/FerdigstillBehandling.kt#utførStegOgAngiNeste",
                sourceLocation="src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/FerdigstillBehandling.kt:60-63",
                callKind="SERVICE_CALL",
            )
        self.assert_invalid_then_valid(mutate, "ordinary Service/Step boundary")

    def test_26_zero_structured_aggregate_reads_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d.update(aggregateReads=[]), "structured Aggregate read")

    def test_27_mutation_without_transaction_segment_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["executionNodes"][3].update(transactionSegmentRef=None), "not covered by its transaction segment")

    def test_28_source_verified_with_open_branch_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["verification"].update(closedAlternativeRefs=["alt.new"]), "every source branch alternative")

    def test_29_fail_on_warnings_changes_cli_exit_status(self) -> None:
        document = valid_fixture()
        document["status"] = "PARTIALLY_VERIFIED"
        with tempfile.TemporaryDirectory(prefix="sfc-v2-warning-") as directory:
            path = Path(directory) / "fixture.yaml"
            path.write_text(yaml.safe_dump(document, allow_unicode=True), encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, str(TOOLS / "validate_source_fact_cards_v2.py"), str(path), "--project-root", str(ROOT), "--fail-on-warnings"],
                cwd=ROOT, text=True, capture_output=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
        self.assertEqual(completed.returncode, 1, completed.stdout + completed.stderr)
        self.assertIn("WARNING", completed.stdout)
        self.assert_valid()

    def test_30_unresolved_fails_in_strict_mode(self) -> None:
        document = valid_fixture()
        document.update(status="PARTIALLY_VERIFIED", unresolved=[{"id": "u1", "question": "where does retry resume?"}])
        result = validate_document(document, ROOT, strict=True)
        self.assertTrue(any("strict mode forbids unresolved" in item for item in result.errors), result.errors)
        self.assert_valid()

    def test_31_missing_interaction_caller_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["interactions"][0].update(callerServiceRef=""), "identify caller")

    def test_32_unknown_correlation_binding_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["interactions"][0].update(correlationBindings=[{"from": "invented", "to": "remoteTaskId"}]), "declared input")

    def test_33_interaction_transaction_mismatch_fails(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["interactions"][0].update(transactionSegmentRef="tx.missing"), "reference a transaction segment")

    def test_34_scenario_interaction_set_must_match_graph(self) -> None:
        self.assert_invalid_then_valid(lambda d: d["scenarioPartitions"][0].update(interactionRefs=[]), "must equal Interaction effects")

    def test_35_branch_alternative_requires_scenario_or_exclusion(self) -> None:
        def mutate(d):
            d["branchConditions"][0]["alternatives"][0].update(scenarioRefs=[], disposition="SCENARIO")
        self.assert_invalid_then_valid(mutate, "must reference at least one Scenario")

    def test_36_scenario_effect_order_is_signature_material(self) -> None:
        def mutate(d):
            scenario = d["scenarioPartitions"][0]
            variant = copy.deepcopy(scenario["equivalenceSignature"])
            variant["orderedNodeRefs"] = list(reversed(variant["orderedNodeRefs"]))
            scenario["mergedPathVariants"] = [{"pathRef": "wrong-order", "effectSignature": variant}]
        self.assert_invalid_then_valid(mutate, "non-equivalent effect signature")

    def test_37_dynamic_date_must_use_value_flow(self) -> None:
        bad = valid_fixture()
        bad["aggregateWrites"][0].update(
            stateDimension="deadline", oldValue="CURRENT_DEADLINE", newValue="REQUESTED_DEADLINE", valueFlow=None,
        )
        result = validate_document(bad, ROOT)
        self.assertTrue(any("dynamic values must use valueFlow" in item for item in result.errors), result.errors)

        good = valid_fixture()
        good["aggregateReads"][0].update(stateDimension="deadline", possibleValues=[])
        good["aggregateWrites"][0].update(
            stateDimension="deadline", oldValue=None, newValue=None,
            valueFlow={"fromExpression": "aktivSettPåVent.frist", "toExpression": "frist"},
        )
        state = good["scenarioPartitions"][0]
        state["stateBindings"]["treatmentStatus"]["stateDimension"] = "deadline"
        state["initialState"]["treatmentStatus"] = "aktivSettPåVent.frist"
        state["transitions"][0].update(**{"from": "aktivSettPåVent.frist", "to": "frist"})
        state["finalState"]["treatmentStatus"] = "frist"
        refresh_signature(good)
        self.assert_valid(good)

    def test_38_loop_middle_failure_requires_completed_effects(self) -> None:
        def mutate(d):
            d["loops"] = [{
                "id": "loop.tasks", "operationRootRef": "op.create-treatment", "collectionExpression": "oppgaver",
                "itemIdentity": "oppgave.id", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt:169-179",
                "zeroItemPath": "node.return", "perItemEntry": "node.remote", "perItemExit": "node.write", "itemBranchRefs": [],
                "completedItemEffects": ["interaction.patch-task"], "failurePositions": ["MIDDLE_ITEM"], "continuationAfterLoop": "node.return",
            }]
            d["executionNodes"][2]["loopRef"] = "loop.tasks"
            d["scenarioPartitions"][0]["loopBindings"] = [{
                "loopRef": "loop.tasks", "failurePosition": "MIDDLE_ITEM", "completedItemCount": 1, "completedItemEffects": [],
            }]
            refresh_signature(d)
        self.assert_invalid_then_valid(mutate, "mid-loop failure must record")

    def test_39_task_do_and_completion_cannot_share_transaction(self) -> None:
        def mutate(d):
            do_root = copy.deepcopy(d["operationRoots"][0])
            do_root.update(operationRef="op.task-do", kind="TASK_DO")
            completion = copy.deepcopy(d["operationRoots"][0])
            completion.update(
                operationRef="op.task-completion", kind="TASK_COMPLETION", predecessorOperationRef="op.task-do",
                activationCondition="doTask succeeded and committed", doTaskCommitRequirement="COMMITTED", retryRelation="completion retries independently",
            )
            d["operationRoots"].extend([do_root, completion])
        self.assert_invalid_then_valid(mutate, "must not share one transaction")

    def test_40_exception_message_object_is_not_a_persisted_business_aggregate(self) -> None:
        def mutate(d):
            d["aggregateCatalog"][0].update(
                aggregateRef="aggregate.exception-message", identityExpression="exception",
                identityEvidence="src/main/kotlin/no/nav/familie/ba/sak/common/Feil.kt#EksternTjenesteFeil",
                businessRole="TECHNICAL", persistenceMechanism=[],
            )
            d["aggregateReads"][0]["aggregateRef"] = "aggregate.exception-message"
            d["aggregateWrites"][0]["aggregateRef"] = "aggregate.exception-message"
            d["scenarioPartitions"][0]["stateBindings"]["treatmentStatus"]["aggregateRef"] = "aggregate.exception-message"
        self.assert_invalid_then_valid(mutate, "persisted business Aggregate")


class CurrentSourceTypedRegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = source_model(str(ROOT))

    def assert_path(self, start: str, target: str) -> None:
        path = self.model.path([start], target)
        self.assertIsNotNone(path, f"missing typed call path {start} -> {target}")
        self.assertGreaterEqual(len(path or []), 2)

    def test_create_treatment_continues_through_service(self) -> None:
        self.assert_path(CONTROLLER, SERVICE)

    def test_create_treatment_optional_task_is_reachable(self) -> None:
        self.assert_path(CONTROLLER, "src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt#opprettTask")

    def test_create_treatment_application_info_is_reachable(self) -> None:
        self.assert_path(CONTROLLER, "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/BehandlingSøknadsinfoService.kt#lagreNedSøknadsinfo")

    def test_create_treatment_person_basis_is_reachable(self) -> None:
        self.assert_path(CONTROLLER, "src/main/kotlin/no/nav/familie/ba/sak/kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt#hentSøkerOgBarnPåBehandlingThrows")

    def test_complaint_reassessment_continues_into_creation(self) -> None:
        self.assert_path(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt#validerOgOpprettRevurderingKlage",
            SERVICE,
        )

    def test_complaint_refusal_and_catch_are_distinct_typed_source_regions(self) -> None:
        public = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt#validerOgOpprettRevurderingKlage"
        )[0]
        recovered = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt#opprettRevurderingKlage"
        )[0]
        self.assertNotEqual(public.key, recovered.key)
        self.assertIn("KanIkkeOppretteRevurdering", public.body)
        self.assertIn("catch (e: Exception)", recovered.body)
        self.assertIn(recovered.key, self.model.edges[public.key])

    def test_journal_post_and_conflict_get_are_distinct_calls(self) -> None:
        journal = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/UtgåendeJournalføringService.kt#journalførDokument"
        self.assert_path(journal, "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#journalførDokument")
        self.assert_path(journal, "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#hentJournalposterForBruker")

    def test_oppdrag_do_task_reaches_remote_transport(self) -> None:
        self.assert_path(
            "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#doTask",
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiKlient.kt#iverksettOppdrag",
        )

    def test_oppdrag_callback_is_separate_and_orders_two_saves(self) -> None:
        do_task = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#doTask"
        )[0]
        completion = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#onCompletion"
        )[0]
        self.assertNotEqual(do_task.key, completion.key)
        self.assertLess(completion.body.index("save(statusFraOppdragTask)"), completion.body.index("save(sendMeldingTilBisysTask)"))
        self.assert_path(
            completion.evidence,
            "src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt#save",
        )

    def test_oppdrag_generator_no_payment_and_conflict_are_one_typed_flow_with_distinct_outcomes(self) -> None:
        generator = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiService.kt#oppdaterTilkjentYtelseMedUtbetalingsoppdragOgIverksett"
        )[0]
        boundary = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiService.kt#iverksettOppdrag"
        )[0]
        self.assertIn(boundary.key, self.model.edges[generator.key])
        self.assertIn("!utbetalingsoppdrag.skalIverksettesMotOppdrag()", boundary.body)
        self.assertIn("HttpStatus.CONFLICT", boundary.body)
        self.assertIn("throw exception", boundary.body)

    def test_journal_has_journal_phase_before_task_phase(self) -> None:
        operation = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/JournalførVedtaksbrev.kt#utførStegOgAngiNeste"
        )[0]
        journal_call = operation.body.index("journalførVedtaksbrev(")
        task_phase = operation.body.index("lagTaskForÅDistribuereVedtaksbrev(")
        self.assertLess(journal_call, task_phase)
        self.assert_path(
            operation.evidence,
            "src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt#save",
        )

    def test_hold_flow_reaches_per_task_remote_read_and_update_wrapper(self) -> None:
        start = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt#settBehandlingPåVent"
        loop = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#forlengFristÅpneOppgaverPåBehandling"
        self.assert_path(start, loop)
        declaration = self.model.declarations_for_evidence(loop)[0]
        self.assertIn("hentOppgave(dbOppgave.gsakId.toLong())", declaration.body)
        self.assertIn("gammelOppgave.id == null", declaration.body)
        self.assertIn("oppgaveErAvsluttet -> {}", declaration.body)
        self.assertIn("integrasjonClient.oppdaterOppgave", declaration.body)
        self.assert_path(
            loop,
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#finnOppgaveMedId",
        )
        self.assert_path(
            loop,
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#oppdaterOppgave",
        )

    def test_hold_reason_domain_is_current_singleton(self) -> None:
        source = (ROOT / "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVent.kt").read_text(encoding="utf-8")
        enum_body = source.split("enum class SettPåVentÅrsak", 1)[1].split("}", 1)[0]
        constants = [line.strip().split("(", 1)[0] for line in enum_body.splitlines() if line.strip().startswith("AVVENTER_")]
        self.assertEqual(constants, ["AVVENTER_DOKUMENTASJON"])

    def test_henlegg_service_continues_synchronously_to_ferdigstill(self) -> None:
        self.assert_path(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt#håndterHenleggBehandling",
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/FerdigstillBehandling.kt#utførStegOgAngiNeste",
        )

    def test_statistics_publish_operations_are_distinct_typed_declarations(self) -> None:
        prefix = "src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkEventPublisher.kt#"
        treatment = self.model.declarations_for_evidence(prefix + "publiserBehandlingsstatistikk")[0]
        case = self.model.declarations_for_evidence(prefix + "publiserSaksstatistikk")[0]
        self.assertNotEqual(treatment.key, case.key)
        self.assertNotEqual(treatment.parameters[0].name, case.parameters[0].name)

    def test_ferdigstill_continues_to_snike_i_koen(self) -> None:
        self.assert_path(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/FerdigstillBehandling.kt#utførStegOgAngiNeste",
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/SnikeIKøenService.kt#reaktiverBehandlingPåMaskinellVent",
        )

    def test_henlegg_reaches_letter_and_task_operations(self) -> None:
        start = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/HenleggBehandling.kt#utførStegOgAngiNeste"
        self.assert_path(start, "src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#sendManueltBrev")
        self.assert_path(start, "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#ferdigstillOppgaver")

    def test_henlegg_letter_reaches_journal_db_record_distribution_task_and_technical_unlink(self) -> None:
        start = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/HenleggBehandling.kt#utførStegOgAngiNeste"
        self.assert_path(start, "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#journalførDokument")
        self.assert_path(start, "src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt#save")
        self.assert_path(start, "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#fjernBehandlesAvApplikasjon")
        letter = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt#sendManueltBrev"
        )[0]
        self.assertIn("journalføringRepository.save", letter.body)
        self.assertIn("DbJournalpost", letter.body)

    def test_also_patch_call_is_a_typed_edge(self) -> None:
        self.assert_path(
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#patchOppgaverForBehandling",
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#patchOppgave",
        )

    def test_corrected_save_and_deactivate_are_independent_operations(self) -> None:
        for file_name, save_name, deactivate_name in (
            ("korrigertvedtak/KorrigertVedtakService.kt", "lagreKorrigertVedtak", "settKorrigertVedtakPåBehandlingTilInaktiv"),
            ("korrigertetterbetaling/KorrigertEtterbetalingService.kt", "lagreKorrigertEtterbetaling", "settKorrigeringPåBehandlingTilInaktiv"),
        ):
            prefix = f"src/main/kotlin/no/nav/familie/ba/sak/kjerne/{file_name}#"
            save = self.model.declarations_for_evidence(prefix + save_name)
            deactivate = self.model.declarations_for_evidence(prefix + deactivate_name)
            self.assertTrue(save and deactivate)
            self.assertNotEqual(save[0].key, deactivate[0].key)


if __name__ == "__main__":
    unittest.main()
