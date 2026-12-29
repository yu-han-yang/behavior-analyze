#!/usr/bin/env python3
"""Regression suite for the failures exposed by annotator-a-v6-draft."""

from __future__ import annotations

import copy
import importlib.util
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
from validate_ground_truth import (  # noqa: E402
    ValidationResult,
    valid_fixture,
    validate_annotation_documents,
    validate_census_semantics,
    validate_correlation_binding,
    validate_non_circular_exclusion_text,
    validate_source_backed_state,
)


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


discover_operations = load_script("discover_operations")
discover_state_mutations = load_script("discover_state_mutations")
discover_outbound_interactions = load_script("discover_outbound_interactions")


class GenerationInfrastructureRegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.model = source_model(str(ROOT))
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="ground-truth-regression-")
        output = Path(cls.temp_dir.name)
        subprocess.run(
            [sys.executable, str(TOOLS / "discover_operations.py"), str(ROOT / "src"), str(output / "operations.yaml")],
            check=True,
            cwd=ROOT,
            env={**dict(__import__("os").environ), "PYTHONDONTWRITEBYTECODE": "1"},
        )
        subprocess.run(
            [
                sys.executable,
                str(TOOLS / "discover_state_mutations.py"),
                str(ROOT / "src"),
                str(output / "state-mutations.yaml"),
                "--project-id",
                "familie-ba-sak",
            ],
            check=True,
            cwd=ROOT,
            env={**dict(__import__("os").environ), "PYTHONDONTWRITEBYTECODE": "1"},
        )
        subprocess.run(
            [
                sys.executable,
                str(TOOLS / "discover_outbound_interactions.py"),
                str(ROOT / "src"),
                str(output / "outbound-interactions.yaml"),
                "--project-id",
                "familie-ba-sak",
            ],
            check=True,
            cwd=ROOT,
            env={**dict(__import__("os").environ), "PYTHONDONTWRITEBYTECODE": "1"},
        )
        cls.operations = yaml.safe_load((output / "operations.yaml").read_text(encoding="utf-8"))["operations"]
        cls.mutations = yaml.safe_load((output / "state-mutations.yaml").read_text(encoding="utf-8"))["stateMutationCandidates"]
        cls.interactions = yaml.safe_load((output / "outbound-interactions.yaml").read_text(encoding="utf-8"))["outboundInteractionCandidates"]

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp_dir.cleanup()

    def assert_source_path(self, start: str, target: str) -> None:
        path = self.model.path([start], target)
        self.assertIsNotNone(path, f"missing path {start} -> {target}")
        self.assertGreaterEqual(len(path or []), 2)

    def test_kotlin_transitive_controller_paths(self) -> None:
        self.assert_source_path(
            "src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt#opprettRevurderingKlage",
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt#opprettBehandling",
        )
        self.assert_source_path(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#opprettBehandling",
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt#opprettBehandling",
        )

    def test_interface_dispatch_extension_and_overload_resolution(self) -> None:
        self.assert_source_path(
            "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt#doTask",
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiKlient.kt#iverksettOppdrag",
        )
        extension = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiService.kt#skalIverksettesMotOppdrag"
        self.assert_source_path(
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiService.kt#iverksettOppdrag",
            extension,
        )
        overloaded = self.model.declarations_for_evidence(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt#opprettKlage"
        )
        self.assertEqual({len(item.parameters) for item in overloaded}, {2})
        controller = next(
            item
            for item in self.model.declarations.values()
            if item.owner == "KlageController" and item.name == "opprettKlage"
        )
        controller_overload_targets = {
            self.model.declarations[key].start_line
            for key in self.model.edges[controller.key]
            if self.model.declarations[key].owner == "KlageService" and self.model.declarations[key].name == "opprettKlage"
        }
        self.assertEqual(controller_overload_targets, {49})
        first_overload = next(item for item in overloaded if item.start_line == 49)
        chained_overload_targets = {
            self.model.declarations[key].start_line
            for key in self.model.edges[first_overload.key]
            if self.model.declarations[key].owner == "KlageService" and self.model.declarations[key].name == "opprettKlage"
        }
        self.assertEqual(chained_overload_targets, {55})

    def test_trailing_lambda_chained_property_and_same_class_calls_remain_reachable(self) -> None:
        self.assert_source_path(
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt#endreBehandlingstema",
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#patchOppgave",
        )
        self.assert_source_path(
            "src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt#doTask",
            "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/JournalførVedtaksbrev.kt#journalførVedtaksbrev",
        )
        self.assert_source_path(
            "src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt#doTask",
            "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#journalførDokument",
        )

    def test_scope_functions_dirty_checking_and_implicit_receiver(self) -> None:
        implicit = [item for item in self.mutations if item["candidateKind"] == "IMPLICIT_RECEIVER_STATE_ASSIGNMENT"]
        paths = {(item["evidencePath"], item["symbol"], item["operation"]) for item in implicit}
        self.assertIn(
            (
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakService.kt",
                "settKorrigertVedtakPåBehandlingTilInaktiv",
                "aktiv",
            ),
            paths,
        )
        self.assertIn(
            (
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingService.kt",
                "settKorrigeringPåBehandlingTilInaktiv",
                "aktiv",
            ),
            paths,
        )
        dirty = [item for item in self.mutations if item["persistenceSemantics"] == "JPA_DIRTY_CHECKING_POSSIBLE"]
        self.assertTrue(any(item["evidencePath"].endswith("KorrigertEtterbetalingService.kt") for item in dirty))
        implicit = [item for item in self.mutations if item["candidateKind"] == "IMPLICIT_RECEIVER_STATE_ASSIGNMENT"]
        self.assertFalse(any(item["evidencePath"].endswith("SentryConfiguration.kt") for item in implicit))
        self.assertFalse(
            any(item["operation"] in {"contentType", "accept"} and "RestClient.kt" in item["evidencePath"] for item in implicit),
            "HTTP header builders must not become persistence candidates",
        )

    def test_repository_lifecycle_and_persistent_collection_candidates(self) -> None:
        brevmottaker = {
            (item["symbol"], item["operation"])
            for item in self.mutations
            if item["evidencePath"].endswith("BrevmottakerService.kt")
        }
        self.assertIn(("leggTilBrevmottaker", "save"), brevmottaker)
        self.assertIn(("fjernBrevmottaker", "deleteById"), brevmottaker)
        collections = [item for item in self.mutations if item["candidateKind"] == "PERSISTENT_COLLECTION_MUTATION"]
        self.assertTrue(any(item["receiver"] == "behandlingStegTilstand" for item in collections))
        self.assertFalse(any(item["receiver"] == "MDC" for item in collections), "technical maps must not become persistent collections")

    def test_task_handlers_and_on_completion_are_independent_operations(self) -> None:
        ids = {item["id"] for item in self.operations}
        for task in (
            "behandle-fodselshendelse-task",
            "iverksett-mot-oppdrag-task",
            "journalfor-vedtaksbrev-task",
            "ferdigstill-behandling-task",
            "henlegg-behandling-task",
        ):
            self.assertIn(f"op.task-handler.{task}.do-task", ids)
        self.assertIn("op.task-completion.iverksett-mot-oppdrag-task.on-completion", ids)
        self.assertIn("op.task-completion.status-fra-oppdrag-task.on-completion", ids)

    def test_wrapper_transport_groups_cover_required_remote_domains(self) -> None:
        candidate_ids = [item["id"] for item in self.interactions]
        self.assertEqual(len(candidate_ids), len(set(candidate_ids)))
        groups: dict[str, list[dict]] = {}
        for item in self.interactions:
            if item.get("semanticBoundaryKey"):
                groups.setdefault(item["semanticBoundaryKey"], []).append(item)

        def assert_merged(wrapper_operation: str, wrapper_path_suffix: str) -> None:
            wrapper = next(
                item
                for item in self.interactions
                if item["candidateKind"] == "LOCAL_CLIENT_CALL"
                and item["operationHint"] == wrapper_operation
                and item["evidencePath"].endswith(wrapper_path_suffix)
            )
            members = groups.get(wrapper.get("semanticBoundaryKey"), [])
            self.assertTrue(any(item["boundaryStrength"] == "DIRECT" for item in members), wrapper)

        assert_merged("opprettKlage", "KlageService.kt")
        assert_merged("iverksettOppdrag", "ØkonomiService.kt")
        assert_merged("journalførDokument", "JournalførVedtaksbrev.kt")
        assert_merged("sendBarnetrygdBisysMelding", "SendMeldingTilBisysTask.kt")
        assert_merged("opprettOppgave", "OppgaveService.kt")

    def test_duplicate_interaction_claims_and_semantic_identities_are_rejected(self) -> None:
        interactions = {
            interaction_id: {
                "targetServiceRef": "remote-service",
                "transport": "REST",
                "operation": "createRecord",
                "censusRefs": ["candidate.direct"],
                "usageDisposition": {"kind": "REFERENCED_BY_BEHAVIOR"},
            }
            for interaction_id in ("oi-create-record", "oi-create-record-copy")
        }
        candidates = {
            "candidate.direct": {
                "id": "candidate.direct",
                "candidateKind": "DIRECT_REMOTE_CALL",
                "semanticBoundaryKey": "transport:create-record",
            }
        }
        result = ValidationResult()
        validate_census_semantics({}, {}, interactions, {}, candidates, result, None)
        self.assertTrue(any("duplicated across Interactions" in error for error in result.errors))
        self.assertTrue(any("duplicate semantic Interaction identity" in error for error in result.errors))

    def test_persistent_task_types_include_on_completion_chain(self) -> None:
        task_types = {
            item.get("taskTypeHint")
            for item in self.interactions
            if item["evidencePath"].endswith("IverksettMotOppdragTask.kt")
        }
        self.assertIn("StatusFraOppdragTask", task_types)
        self.assertIn("SendMeldingTilBisysTask", task_types)

    def test_real_correlation_binding_requires_source_value_flow(self) -> None:
        valid = ValidationResult()
        validate_correlation_binding(
            {
                "localField": "fagsak.id",
                "targetField": "eksternFagsakId",
                "semanticKey": "fagsakId",
                "evidence": ["src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt#opprettKlage"],
            },
            "binding",
            valid,
            ROOT,
            {},
        )
        self.assertFalse(valid.errors, valid.errors)
        invalid = ValidationResult()
        validate_correlation_binding(
            {
                "localField": "invented.id",
                "targetField": "remote.magicId",
                "semanticKey": "genericId",
                "evidence": ["src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt#opprettKlage"],
            },
            "binding",
            invalid,
            ROOT,
            {},
        )
        self.assertTrue(invalid.errors)

    def test_cross_service_behavior_does_not_require_local_transition(self) -> None:
        operations, _mutations, interactions, _behaviors = valid_fixture()
        trigger = operations["operations"][0]
        trigger["businessStateChange"] = False
        trigger["effectScope"] = "CROSS_SERVICE"
        mutation_doc = {"schemaVersion": "2.4", "projectRef": "example", "annotationStatus": "IN_PROGRESS", "stateMutations": []}
        behavior = {
            "schemaVersion": "2.4",
            "projectRef": "example",
            "annotationStatus": "IN_PROGRESS",
            "behavior": {
                "id": "gt.example.complete-work",
                "projectRef": "example",
                "name": "Notify remote system",
                "goal": "Publish a source-proven business notification.",
                "effectScope": "CROSS_SERVICE",
                "triggers": [{"operationRef": "op.example.complete", "role": "PRIMARY", "evidence": ["src/main/Example.kt#complete"]}],
                "scenarios": [{
                    "id": "publish",
                    "kind": "MAIN",
                    "stateBindings": {},
                    "initialState": {},
                    "steps": [{"id": "publish", "kind": "INTERACTION", "interactionRef": "oi-notify", "evidence": ["src/main/Example.kt#publish"]}],
                    "finalState": {},
                    "outcome": {"kind": "ACCEPTED", "commitDisposition": "ASYNC_ACCEPTED", "evidence": ["src/main/Example.kt#publish"]},
                    "evidence": ["src/main/Example.kt#complete"],
                }],
                "branchCoverage": [{
                    "id": "publish",
                    "condition": "unconditional publish",
                    "sourceCondition": {"kind": "UNCONDITIONAL", "expression": "publish()", "sourceLocation": "src/main/Example.kt:6"},
                    "expectedInitialState": {},
                    "effectRefs": {"stateMutationRefs": [], "interactionRefs": ["oi-notify"]},
                    "disposition": "SCENARIO",
                    "scenarioRefs": ["publish"],
                    "evidence": ["src/main/Example.kt#complete"],
                }],
                "evidence": ["src/main/Example.kt#complete"],
                "review": {"status": "UNREVIEWED", "contaminationStatus": "CLEAN"},
            },
        }
        result = validate_annotation_documents(operations, mutation_doc, interactions, [("cross-service.yaml", behavior)])
        self.assertFalse(result.errors, result.errors)

    def test_circular_exclusion_and_invented_state_are_rejected(self) -> None:
        circular = ValidationResult()
        validate_non_circular_exclusion_text(
            "This is not a Behavior because the Mutation was excluded.", "reason", circular
        )
        self.assertTrue(circular.errors)
        invented = ValidationResult()
        validate_source_backed_state("MAGIC_DONE", "status = DONE", None, "stateAfter", invented, post_state=True)
        self.assertTrue(invented.errors)
        authentic = ValidationResult()
        validate_source_backed_state("INACTIVE", "aktiv = false", None, "stateAfter", authentic, post_state=True)
        validate_source_backed_state(
            "ACTIVE",
            "finnAktivtKorrigertVedtakPåBehandling(behandling.id)",
            "QUERY_RESULT",
            "stateBefore",
            authentic,
            post_state=False,
        )
        validate_source_backed_state(
            "NON_EXISTENT", "if (existing != null)", "GUARD", "stateBefore", authentic, post_state=False
        )
        self.assertFalse(authentic.errors)

    def test_validator_self_test_preserves_state_chain_and_duplicate_guards(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(TOOLS / "validate_ground_truth.py"), "--self-test"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            env={**dict(__import__("os").environ), "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)


if __name__ == "__main__":
    unittest.main()
