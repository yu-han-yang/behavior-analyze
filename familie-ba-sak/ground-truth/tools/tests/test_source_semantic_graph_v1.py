#!/usr/bin/env python3
from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "ground-truth" / "tools"
sys.path.insert(0, str(TOOLS))

from source_analysis import source_model  # noqa: E402
from validate_source_semantic_graph_v1 import compute_effect_signature, stable_id, validate_bundle  # noqa: E402

CONTROLLER_PATH = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt"
CONTROLLER = f"{CONTROLLER_PATH}#opprettBehandling"
SERVICE_PATH = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt"
SERVICE = f"{SERVICE_PATH}#opprettBehandling"
JOURNAL_TASK_PATH = "src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt"
JOURNAL_TASK = f"{JOURNAL_TASK_PATH}#doTask"
JOURNAL_STEP_PATH = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/JournalførVedtaksbrev.kt"
JOURNAL_STEP = f"{JOURNAL_STEP_PATH}#utførStegOgAngiNeste"
CLIENT_PATH = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt"
OPPGAVE_TASK_PATH = "src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt"
OPPGAVE_TASK = f"{OPPGAVE_TASK_PATH}#doTask"
OPPGAVE_SERVICE_PATH = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt"
OPPGAVE_SERVICE = f"{OPPGAVE_SERVICE_PATH}#opprettOppgave"


def identity(path: str, symbol: str, lines: str, role: str) -> dict[str, str]:
    return {"sourcePath": path, "enclosingSymbol": symbol, "sourceRange": lines, "semanticRole": role}


def make_node(kind: str, path: str, symbol: str, line: int, role: str) -> dict:
    source_identity = identity(path, symbol, str(line), role)
    return {
        "id": stable_id("node", source_identity), "operationRef": "op.fixture", "kind": kind,
        "sourceIdentity": source_identity, "sourceLocation": f"{path}:{line}",
        "sourceSymbol": f"{path}#{symbol}", "inputs": [], "outputs": [],
        "proofOrigin": "MANUALLY_CONFIRMED_FROM_SOURCE",
    }


def make_edge(left: dict, right: dict, kind: str, condition_ref: str | None, line: int) -> dict:
    source_identity = identity(CONTROLLER_PATH, "opprettBehandling", str(line), f"edge:{kind}:{left['kind']}:{right['kind']}")
    return {
        "id": stable_id("edge", source_identity), "operationRef": "op.fixture",
        "from": left["id"], "to": right["id"], "kind": kind, "conditionRef": condition_ref,
        "sourceLocation": f"{CONTROLLER_PATH}:{line}", "sourceIdentity": source_identity,
    }


def valid_bundle() -> dict:
    entry = make_node("ENTRY", CONTROLLER_PATH, "opprettBehandling", 50, "entry")
    read = make_node("READ", SERVICE_PATH, "opprettBehandling", 72, "read-active")
    remote = make_node("INTERACTION", OPPGAVE_SERVICE_PATH, "opprettOppgave", 99, "remote-create")
    write = make_node("WRITE", OPPGAVE_SERVICE_PATH, "opprettOppgave", 102, "save-db-task")
    returned = make_node("RETURN", CONTROLLER_PATH, "opprettBehandling", 64, "return")
    condition_identity = identity(SERVICE_PATH, "opprettBehandling", "76", "condition:new")
    condition_id = stable_id("condition", condition_identity)
    edges = [
        make_edge(entry, read, "SEQUENTIAL", None, 60),
        make_edge(read, remote, "TRUE_BRANCH", condition_id, 60),
        make_edge(remote, write, "SEQUENTIAL", None, 64),
        make_edge(write, returned, "SEQUENTIAL", None, 64),
    ]
    write_identity = identity(OPPGAVE_SERVICE_PATH, "opprettOppgave", "101-102", "write:presence")
    write_id = stable_id("write", write_identity)
    proof_identity = identity(OPPGAVE_SERVICE_PATH, "opprettOppgave", "101", "prestate:constructor")
    proof_id = stable_id("prestate", proof_identity)
    interaction_identity = identity(OPPGAVE_SERVICE_PATH, "opprettOppgave", "99", "interaction:create")
    interaction_id = stable_id("interaction", interaction_identity)
    candidate_identity = identity(CONTROLLER_PATH, "opprettBehandling", "60", "call:StegService")
    candidate_id = stable_id("candidate", candidate_identity)
    graph = {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_SEMANTIC_GRAPH_V1_PILOT",
        "projectRef": "familie-ba-sak", "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW",
        "sourceScopeRef": "source-scope.yaml", "reviewQueueRef": "review-queue.yaml", "independentReview": None,
        "operationGraphs": [{
            "operationRef": "op.fixture", "kind": "HTTP", "sourceSymbol": CONTROLLER,
            "entryNodeRef": entry["id"], "nodeRefs": [n["id"] for n in [entry, read, remote, write, returned]],
            "edgeRefs": [item["id"] for item in edges],
        }],
        "nodes": [entry, read, remote, write, returned], "edges": edges,
        "conditions": [{
            "id": condition_id, "operationRef": "op.fixture",
            "expression": "aktivBehandling == null || aktivBehandling.status == AVSLUTTET",
            "sourceLocation": f"{SERVICE_PATH}:76", "sourceIdentity": condition_identity,
            "valueDependencies": ["aktivBehandling", "aktivBehandling.status"],
            "outgoingEdgeRefs": [edges[1]["id"]], "proofStatus": "SOURCE_PROVEN",
        }],
        "aggregates": [{
            "aggregateRef": "aggregate.db-oppgave", "type": "DbOppgave",
            "identityExpression": "DbOppgave.id",
            "identityEvidence": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/domene/DbOppgave.kt:23-34",
            "instanceRoles": ["createdDbTask"],
            "stateDimensions": {"presence": ["NON_EXISTENT", "CREATED", "PERSISTED"], "gsakId": "DYNAMIC"},
        }],
        "preStateProofs": [{
            "id": proof_id, "kind": "CONSTRUCTOR_DEFAULT",
            "sourceLocation": f"{OPPGAVE_SERVICE_PATH}:101", "expression": "DbOppgave(...)",
            "provesWriteRefs": [write_id], "sourceIdentity": proof_identity,
        }],
        "reads": [{
            "id": "read.fixture", "operationRef": "op.fixture", "aggregateRef": "aggregate.db-oppgave",
            "instanceRole": "existingOpenDbTask", "stateDimension": "presence",
            "queryOrExpression": "findByOppgavetypeAndBehandlingAndIkkeFerdigstilt",
            "sourceLocation": f"{OPPGAVE_SERVICE_PATH}:60-63", "producesPreStateFor": [],
            "proofOrigin": "MANUALLY_CONFIRMED_FROM_SOURCE",
            "sourceIdentity": identity(OPPGAVE_SERVICE_PATH, "opprettOppgave", "60-63", "read:existing"),
        }],
        "writes": [{
            "id": write_id, "operationRef": "op.fixture", "aggregateRef": "aggregate.db-oppgave",
            "instanceRole": "createdDbTask", "stateDimension": "presence", "mechanism": "REPOSITORY_SAVE",
            "from": "NON_EXISTENT", "to": "PERSISTED", "sourceLocation": f"{OPPGAVE_SERVICE_PATH}:101-102",
            "nodeRef": write["id"], "preStateProofRefs": [proof_id],
            "proofOrigin": "MANUALLY_CONFIRMED_FROM_SOURCE", "sourceIdentity": write_identity,
        }],
        "interactions": [{
            "id": interaction_id, "operationRef": "op.fixture", "callerNodeRef": remote["id"],
            "callerSourceLocation": f"{OPPGAVE_SERVICE_PATH}:99", "localClientComponent": "IntegrasjonClient",
            "transport": "HTTP", "targetService": "oppgave",
            "operation": {"kind": "HTTP_ENDPOINT", "method": "POST", "endpoint": "/oppgave/opprett"},
            "purpose": "CREATE_OPPGAVE", "requestValueFlow": ["OpprettOppgaveRequest -> HTTP body"],
            "responseValueFlow": ["OppgaveResponse.oppgaveId -> opprettetOppgaveId"],
            "correlationBindings": ["OppgaveResponse.oppgaveId -> DbOppgave.gsakId"],
            "retryProofStatus": "SOURCE_PROVEN", "idempotencyProofStatus": "SOURCE_PROVEN",
            "compensationProofStatus": "NOT_APPLICABLE", "pathRefs": ["path.fixture"],
            "sourceEvidence": [f"{OPPGAVE_SERVICE_PATH}:99-102", f"{CLIENT_PATH}:218-230"],
            "sourceIdentity": interaction_identity,
        }],
        "transactionRegions": [{
            "id": "tx.fixture", "operationRef": "op.fixture", "kind": "REQUIRED",
            "entryNodeRef": read["id"], "exitNodeRefs": [returned["id"]],
            "nodeRefs": [read["id"], remote["id"], write["id"], returned["id"]],
            "propagation": "REQUIRED", "rollbackOn": ["RuntimeException"], "noRollbackOn": [],
            "commitEvidence": [f"{SERVICE_PATH}:65-66"], "rollbackEvidence": [f"{SERVICE_PATH}:65-66"],
            "sourceEvidence": [f"{SERVICE_PATH}:65-66"], "proofStatus": "SOURCE_PROVEN",
            "singletonReason": None, "externalEffectRefs": [interaction_id],
        }],
        "loops": [], "frameworkFacts": [],
        "sourceCensus": {"candidateRefs": [candidate_id], "adjudicationRefs": [candidate_id]},
    }
    path = {
        "id": "path.fixture", "operationRef": "op.fixture", "conditionRefs": [condition_id],
        "nodeRefs": [n["id"] for n in [entry, read, remote, write, returned]],
        "edgeRefs": [item["id"] for item in edges],
        "transitions": [{
            "aggregateRef": "aggregate.db-oppgave", "instanceRole": "createdDbTask",
            "stateDimension": "presence", "from": "NON_EXISTENT", "to": "PERSISTED", "writeRef": write_id,
        }],
        "outcome": "SUCCESS", "commitDisposition": "PARTIAL_COMMIT",
        "partialEffects": [{"kind": "REMOTE_DURABLE", "semantic": "POST /oppgave/opprett succeeded"}],
        "loopBindings": [], "effectSignature": {},
    }
    paths = {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_SEMANTIC_PATHS_V1_PILOT",
        "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW", "paths": [path],
    }
    path["effectSignature"] = compute_effect_signature(path, graph)
    extracted = {
        "schemaVersion": "1.0", "artifactKind": "EXTRACTED_SOURCE_CANDIDATES_V1",
        "candidates": [{
            "id": candidate_id, "operationRef": "op.fixture", "kind": "METHOD_CALL",
            "sourceIdentity": candidate_identity,
            "sourceLocation": f"{CONTROLLER_PATH}:60", "symbol": CONTROLLER,
            "snippet": "stegService.håndterNyBehandlingOgSendInfotrygdFeed(nyBehandling)",
        }],
        "statistics": {"total": 1},
    }
    adjudications = {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_CANDIDATE_ADJUDICATIONS_V1",
        "adjudications": [{
            "candidateRef": candidate_id, "disposition": "INCLUDED",
            "graphRefs": [entry["id"]], "sourceReason": "Required synchronous call.", "reviewQueueRef": None,
        }],
    }
    review_queue = {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_SEMANTIC_REVIEW_QUEUE_V1",
        "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW", "declaredCount": 0, "items": [],
    }
    return {"graph": graph, "paths": paths, "extracted": extracted, "adjudications": adjudications, "reviewQueue": review_queue}


class SourceSemanticGraphNegativeTest(unittest.TestCase):
    maxDiff = None

    def assert_valid(self) -> None:
        result = validate_bundle(valid_bundle(), ROOT, mode="author")
        self.assertEqual([], result.errors, result.errors)

    def assert_rejected(self, mutate, message: str, mode: str = "author") -> None:
        bundle = valid_bundle()
        mutate(bundle)
        result = validate_bundle(bundle, ROOT, mode=mode)
        self.assertTrue(any(message in error for error in result.errors), result.errors)

    def test_00_valid_fixture(self): self.assert_valid()
    def test_01_scenario_copies_nodes(self): self.assert_rejected(lambda b: b["paths"]["paths"][0].update(nodes=[{}]), "Scenario path cannot own")
    def test_02_branch_edge_missing_condition(self): self.assert_rejected(lambda b: b["graph"]["edges"][1].update(conditionRef=None), "conditional edge requires conditionRef")

    def test_03_all_transactions_are_singletons(self):
        def mutate(bundle):
            graph = bundle["graph"]
            graph["transactionRegions"] = [{
                "id": f"tx.{index}", "operationRef": "op.fixture", "kind": "NON_TRANSACTIONAL",
                "entryNodeRef": item["id"], "exitNodeRefs": [item["id"]], "nodeRefs": [item["id"]],
                "propagation": "NONE", "rollbackOn": [], "noRollbackOn": [], "commitEvidence": [],
                "rollbackEvidence": [], "sourceEvidence": [item["sourceLocation"]],
                "proofStatus": "SOURCE_PROVEN", "singletonReason": None, "externalEffectRefs": [],
            } for index, item in enumerate(graph["nodes"])]
        self.assert_rejected(mutate, "all transaction regions are singleton")

    def test_04_return_is_transaction_kind(self): self.assert_rejected(lambda b: b["graph"]["transactionRegions"][0].update(kind="RETURN"), "invalid transaction kind")
    def test_05_write_missing_prestate(self): self.assert_rejected(lambda b: b["graph"]["writes"][0].update(preStateProofRefs=[]), "write lacks pre-state proof")
    def test_06_read_fake_prestate_consumer(self): self.assert_rejected(lambda b: b["graph"]["reads"][0].update(producesPreStateFor=["missing"]), "unknown pre-state consumer")

    def test_07_duplicate_interaction_callsite(self):
        def mutate(bundle):
            duplicate = copy.deepcopy(bundle["graph"]["interactions"][0]); duplicate["id"] = "duplicate"
            bundle["graph"]["interactions"].append(duplicate)
        self.assert_rejected(mutate, "duplicate semantic interaction")

    def test_08_wrapper_and_transport_split(self):
        def mutate(bundle):
            original = bundle["graph"]["interactions"][0]; original["semanticLayer"] = "WRAPPER"
            duplicate = copy.deepcopy(original); duplicate.update(id="transport", semanticLayer="TRANSPORT", sameBoundaryRef=original["id"])
            bundle["graph"]["interactions"].append(duplicate)
        self.assert_rejected(mutate, "wrapper and transport split")

    def test_09_signature_contains_record_id(self):
        self.assert_rejected(lambda b: b["paths"]["paths"][0]["effectSignature"].update(recordId="write.1"), "effect signature is not normalized")

    def test_10_local_event_marked_remote(self):
        def mutate(bundle):
            bundle["graph"]["interactions"][0].update(localClientComponent="ApplicationEventPublisher", targetService="SpringApplicationEvent")
        self.assert_rejected(mutate, "local Spring event cannot be remote")

    def test_11_incomplete_loop(self):
        self.assert_rejected(lambda b: b["graph"].update(loops=[{"id": "loop.bad", "operationRef": "op.fixture", "itemIdentityRef": None, "itemBranchRefs": [], "zeroItemPathRef": None}]), "loop missing required semantic field")

    def test_12_path_has_no_shared_edge(self):
        self.assert_rejected(lambda b: b["paths"]["paths"][0]["edgeRefs"].pop(1), "path adjacency is not backed by shared edge")

    def test_13_candidate_without_disposition(self):
        self.assert_rejected(lambda b: b["adjudications"].update(adjudications=[]), "candidate lacks adjudication")

    def test_14_unreviewed_release(self):
        self.assert_rejected(lambda _b: None, "release requires INDEPENDENTLY_VERIFIED", mode="release")

    def test_15_hidden_review_queue(self):
        self.assert_rejected(lambda b: b["reviewQueue"].update(items=[{"id": "rq.1", "question": "unknown", "status": "OPEN"}]), "declaredCount does not expose")

    def test_16_dynamic_fixed_placeholders(self):
        def mutate(bundle):
            bundle["graph"]["writes"][0].update(stateDimension="gsakId", **{"from": "CURRENT_GSAK_ID", "to": "REQUESTED_GSAK_ID"})
        self.assert_rejected(mutate, "dynamic write requires value-flow")

    def test_17_mutable_aggregate_identity(self):
        self.assert_rejected(lambda b: b["graph"]["aggregates"][0].update(identityExpression="DbOppgave.erFerdigstilt"), "mutable state in aggregate identity")

    def test_18_fabricated_recovery_endpoint(self):
        def mutate(bundle):
            interaction = bundle["graph"]["interactions"][0]
            interaction.update(purpose="RECOVERY_QUERY", operation={"kind": "HTTP_ENDPOINT", "method": "POST", "endpoint": "/journalpost-query"}, sourceEvidence=[f"{CLIENT_PATH}:349-361"])
        self.assert_rejected(mutate, "interaction endpoint absent from source evidence")


class PilotSourceRegressionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = source_model(str(ROOT))

    def test_http_symbol_condition_and_write_order(self):
        self.assertIsNotNone(self.model.path([CONTROLLER], SERVICE))
        source = (ROOT / SERVICE_PATH).read_text(encoding="utf-8")
        self.assertIn("aktivBehandling == null || aktivBehandling.status == AVSLUTTET", source)
        self.assertLess(source.index("lagreNyOgDeaktiverGammelBehandling"), source.index("opprettOgInitierNyttVedtakForBehandling"))
        self.assertIn("OpprettOppgaveTask.opprettTask", source)

    def test_journal_loop_recovery_and_real_endpoints(self):
        self.assertIsNotNone(self.model.path([JOURNAL_TASK], JOURNAL_STEP))
        step = (ROOT / JOURNAL_STEP_PATH).read_text(encoding="utf-8")
        self.assertLess(step.index("mottakere.forEach"), step.index("lagTaskForÅDistribuereVedtaksbrev"))
        service = (ROOT / "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/UtgåendeJournalføringService.kt").read_text(encoding="utf-8")
        self.assertIn("HttpStatus.CONFLICT", service)
        client = (ROOT / CLIENT_PATH).read_text(encoding="utf-8")
        self.assertIn("$integrasjonUri/arkiv/v4", client)
        self.assertIn("$integrasjonUri/journalpost", client)
        self.assertNotIn("/journalpost-query", client)

    def test_oppgave_remote_precedes_local_save_and_is_correlated(self):
        self.assertIsNotNone(self.model.path([OPPGAVE_TASK], OPPGAVE_SERVICE))
        source = (ROOT / OPPGAVE_SERVICE_PATH).read_text(encoding="utf-8")
        self.assertLess(source.index("integrasjonClient.opprettOppgave(opprettOppgave).oppgaveId.toString()"), source.index("oppgaveRepository.save(oppgave)"))
        self.assertIn("DbOppgave(gsakId = opprettetOppgaveId", source)
        self.assertIn("$integrasjonUri/oppgave/opprett", (ROOT / CLIENT_PATH).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
