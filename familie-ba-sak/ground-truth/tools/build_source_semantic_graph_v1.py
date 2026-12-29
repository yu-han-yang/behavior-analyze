#!/usr/bin/env python3
"""Build the bounded three-operation Source Semantic Graph V1 pilot."""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path
from typing import Any

import yaml


PROJECT = "familie-ba-sak"
A = "op.behandling-controller.opprett-behandling"
B = "op.journalfor-vedtaksbrev-task.do-task"
C = "op.opprett-oppgave-task.do-task"
PATHS = {
    "controller": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt",
    "steg": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt",
    "behandling": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt",
    "behandling_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/Behandling.kt",
    "behandling_io": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingHentOgPersisterService.kt",
    "vedtak": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/Vedtak.kt",
    "journal_task": "src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt",
    "journal_step": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/JournalførVedtaksbrev.kt",
    "journal_service": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/UtgåendeJournalføringService.kt",
    "client": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt",
    "oppgave_task": "src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt",
    "oppgave_service": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt",
    "db_oppgave": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/domene/DbOppgave.kt",
    "task_repo": "src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt",
}


def source_identity(path: str, symbol: str, source_range: str, role: str) -> dict[str, str]:
    return {
        "sourcePath": path,
        "enclosingSymbol": symbol,
        "sourceRange": source_range,
        "semanticRole": role,
    }


def stable_id(prefix: str, identity: dict[str, str]) -> str:
    raw = f"{identity['sourcePath']}#{identity['enclosingSymbol']}:{identity['sourceRange']}:{identity['semanticRole']}"
    return f"{prefix}.{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]}"


def location(path: str, source_range: str) -> str:
    return f"{path}:{source_range}"


class GraphBuilder:
    def __init__(self) -> None:
        self.nodes: list[dict] = []
        self.edges: list[dict] = []
        self.conditions: list[dict] = []
        self.aggregates: list[dict] = []
        self.proofs: list[dict] = []
        self.reads: list[dict] = []
        self.writes: list[dict] = []
        self.interactions: list[dict] = []
        self.transactions: list[dict] = []
        self.loops: list[dict] = []
        self.framework: list[dict] = []
        self.operations: list[dict] = []
        self.paths: list[dict] = []
        self.node_names: dict[str, str] = {}
        self.edge_pairs: dict[tuple[str, str], str] = {}

    def node(self, name: str, operation: str, kind: str, path: str, symbol: str, lines: str, role: str, **extra: Any) -> str:
        identity = source_identity(path, symbol, lines, role)
        item = {
            "id": stable_id("node", identity), "operationRef": operation, "kind": kind,
            "sourceIdentity": identity, "sourceLocation": location(path, lines),
            "sourceSymbol": f"{path}#{symbol}", "inputs": extra.pop("inputs", []),
            "outputs": extra.pop("outputs", []), "proofOrigin": extra.pop("proofOrigin", "MANUALLY_CONFIRMED_FROM_SOURCE"),
            **extra,
        }
        self.nodes.append(item)
        self.node_names[name] = item["id"]
        return item["id"]

    def condition(self, operation: str, path: str, symbol: str, lines: str, role: str, expression: str, dependencies: list[str], proof: str = "SOURCE_PROVEN", review_refs: list[str] | None = None) -> str:
        identity = source_identity(path, symbol, lines, role)
        item = {
            "id": stable_id("condition", identity), "operationRef": operation, "expression": expression,
            "sourceLocation": location(path, lines), "sourceIdentity": identity,
            "valueDependencies": dependencies, "outgoingEdgeRefs": [], "proofStatus": proof,
        }
        if review_refs:
            item["reviewQueueRefs"] = review_refs
        self.conditions.append(item)
        return item["id"]

    def edge(self, operation: str, left: str, right: str, kind: str, path: str, symbol: str, lines: str, condition_ref: str | None = None) -> str:
        left_id, right_id = self.node_names[left], self.node_names[right]
        identity = source_identity(path, symbol, lines, f"edge:{left}:{right}:{kind}")
        item = {
            "id": stable_id("edge", identity), "operationRef": operation, "from": left_id, "to": right_id,
            "kind": kind, "conditionRef": condition_ref, "sourceLocation": location(path, lines),
            "sourceIdentity": identity,
        }
        self.edges.append(item)
        self.edge_pairs[(left, right)] = item["id"]
        if condition_ref:
            next(condition for condition in self.conditions if condition["id"] == condition_ref)["outgoingEdgeRefs"].append(item["id"])
        return item["id"]

    def proof(self, path: str, symbol: str, lines: str, role: str, kind: str, expression: str) -> str:
        identity = source_identity(path, symbol, lines, role)
        item = {
            "id": stable_id("prestate", identity), "kind": kind, "sourceLocation": location(path, lines),
            "expression": expression, "provesWriteRefs": [], "sourceIdentity": identity,
        }
        self.proofs.append(item)
        return item["id"]

    def write(self, operation: str, aggregate: str, instance: str, dimension: str, mechanism: str, path: str, symbol: str, lines: str, role: str, node_name: str, proofs: list[str], **transition: Any) -> str:
        identity = source_identity(path, symbol, lines, role)
        item = {
            "id": stable_id("write", identity), "operationRef": operation, "aggregateRef": aggregate,
            "instanceRole": instance, "stateDimension": dimension, "mechanism": mechanism,
            "sourceLocation": location(path, lines), "sourceIdentity": identity,
            "nodeRef": self.node_names[node_name], "preStateProofRefs": proofs,
            "proofOrigin": "MANUALLY_CONFIRMED_FROM_SOURCE", **transition,
        }
        self.writes.append(item)
        for proof_ref in proofs:
            next(proof for proof in self.proofs if proof["id"] == proof_ref)["provesWriteRefs"].append(item["id"])
        return item["id"]

    def interaction(self, operation: str, node_name: str, path: str, symbol: str, lines: str, role: str, client: str, target: str, method: str, endpoint: str, purpose: str, request: list[str], response: list[str], correlation: list[str], path_refs: list[str], evidence: list[str], review_refs: list[str]) -> str:
        identity = source_identity(path, symbol, lines, role)
        item = {
            "id": stable_id("interaction", identity), "operationRef": operation,
            "callerNodeRef": self.node_names[node_name], "callerSourceLocation": location(path, lines),
            "localClientComponent": client, "transport": "HTTP", "targetService": target,
            "operation": {"kind": "HTTP_ENDPOINT", "method": method, "endpoint": endpoint},
            "purpose": purpose, "requestValueFlow": request, "responseValueFlow": response,
            "correlationBindings": correlation, "retryProofStatus": "UNRESOLVED",
            "idempotencyProofStatus": "UNRESOLVED", "compensationProofStatus": "UNRESOLVED",
            "pathRefs": path_refs, "sourceEvidence": evidence, "sourceIdentity": identity,
            "reviewQueueRefs": review_refs,
        }
        self.interactions.append(item)
        return item["id"]

    def path(self, path_id: str, operation: str, names: list[str], conditions: list[str], transitions: list[dict], outcome: str, commit: str, partial: list[dict], loops: list[dict] | None = None, disposition: str = "INCLUDED") -> None:
        edge_refs = [self.edge_pairs[(left, right)] for left, right in zip(names, names[1:])]
        self.paths.append({
            "id": path_id, "operationRef": operation, "conditionRefs": conditions,
            "nodeRefs": [self.node_names[name] for name in names], "edgeRefs": edge_refs,
            "transitions": transitions, "outcome": outcome, "commitDisposition": commit,
            "partialEffects": partial, "loopBindings": loops or [], "effectSignature": {},
            "disposition": disposition,
        })


def _signature(path: dict, graph: dict) -> dict:
    conditions = {item["id"]: item for item in graph["conditions"]}
    nodes = {item["id"]: item for item in graph["nodes"]}
    node_refs = set(path["nodeRefs"])
    interactions = []
    for item in graph["interactions"]:
        if item["callerNodeRef"] in node_refs:
            interactions.append({
                "callerSourceLocation": item["callerSourceLocation"], "localClientComponent": item["localClientComponent"],
                "transport": item["transport"], "targetService": item["targetService"], "operation": item["operation"],
                "purpose": item["purpose"], "requestValueFlow": item["requestValueFlow"],
                "responseValueFlow": item["responseValueFlow"], "correlationBindings": item["correlationBindings"],
            })
    return {
        "operationRef": path["operationRef"],
        "conditions": [{"expression": conditions[ref]["expression"], "sourceLocation": conditions[ref]["sourceLocation"]} for ref in path["conditionRefs"]],
        "transitions": [{key: value for key, value in transition.items() if key in {"aggregateRef", "instanceRole", "stateDimension", "from", "to", "fromExpression", "toExpression"} and value is not None} for transition in path["transitions"]],
        "interactions": interactions,
        "taskAndEventEffects": [{
            "kind": nodes[ref]["kind"], "sourceLocation": nodes[ref]["sourceLocation"], "outputs": nodes[ref]["outputs"],
        } for ref in path["nodeRefs"] if nodes[ref]["kind"] in {"TASK_CREATE", "EVENT_PUBLISH", "EVENT_LISTENER", "TASK_COMPLETION"}],
        "outcome": path["outcome"], "commitDisposition": path["commitDisposition"],
        "partialEffects": path["partialEffects"],
        "loopBindings": [{key: value for key, value in binding.items() if key in {"loopSemantic", "failurePosition", "completedItemCount", "completedEffectSemantics"} and value is not None} for binding in path["loopBindings"]],
    }


def build_graph() -> tuple[dict, dict, dict]:
    g = GraphBuilder()
    p = PATHS
    # Pilot A nodes
    g.node("a.entry", A, "ENTRY", p["controller"], "opprettBehandling", "50", "entry", inputs=["nyBehandling"])
    g.node("a.access", A, "VALIDATE", p["controller"], "opprettBehandling", "51-58", "access-validation")
    g.node("a.service", A, "SERVICE_CALL", p["controller"], "opprettBehandling", "60", "call-steg-service", resolutionStatus="RESOLVED")
    g.node("a.fagsak", A, "READ", p["behandling"], "opprettBehandling", "67-70", "read-fagsak", outputs=["fagsak"])
    g.node("a.fagsak_throw", A, "THROW", p["behandling"], "opprettBehandling", "67-70", "throw-missing-fagsak")
    g.node("a.active", A, "READ", p["behandling"], "opprettBehandling", "72-74", "read-active-and-last")
    g.node("a.route", A, "COMPUTE", p["behandling"], "opprettBehandling", "76", "route-new-or-existing")
    g.node("a.new", A, "COMPUTE", p["behandling"], "opprettBehandling", "92-104", "construct-new-treatment")
    g.node("a.save", A, "WRITE", p["behandling"], "lagreNyOgDeaktiverGammelBehandling", "193-206", "persist-treatment")
    g.node("a.vedtak", A, "WRITE", p["behandling"], "opprettOgInitierNyttVedtakForBehandling", "164-180", "persist-decision")
    g.node("a.task_route", A, "COMPUTE", p["behandling"], "opprettBehandling", "120", "optional-task-guard")
    g.node("a.task", A, "TASK_CREATE", p["behandling"], "opprettBehandling", "125-132", "create-oppgave-task", outputs=["OpprettOppgaveTask"])
    g.node("a.person", A, "SERVICE_CALL", p["steg"], "håndterNyBehandling", "116-123", "person-basis-continuation", resolutionStatus="UNRESOLVED", reviewQueueRefs=["rq.a.deep-person-basis"])
    g.node("a.step", A, "WRITE", p["behandling"], "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-257", "persist-step")
    g.node("a.feed_route", A, "COMPUTE", p["steg"], "håndterNyBehandlingOgSendInfotrygdFeed", "75", "first-treatment-feed-guard")
    g.node("a.feed", A, "TASK_CREATE", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdFeedService.kt", "sendStartBehandlingTilInfotrygdFeed", "19-20", "create-infotrygd-feed-task", outputs=["SendStartBehandlingTilInfotrygdTask"])
    g.node("a.post_access", A, "VALIDATE", p["controller"], "opprettBehandling", "63", "post-create-access-validation")
    g.node("a.return", A, "RETURN", p["controller"], "opprettBehandling", "64-69", "http-return")
    g.node("a.reuse", A, "WRITE", p["behandling"], "opprettBehandling", "136-140", "reuse-active-treatment")
    g.node("a.reject", A, "THROW", p["behandling"], "opprettBehandling", "142-145", "reject-active-late-treatment")
    g.node("a.persistence_throw", A, "THROW", p["behandling"], "lagreNyOgDeaktiverGammelBehandling", "206", "persistence-failure")

    c_fagsak = g.condition(A, p["behandling"], "opprettBehandling", "67-70", "condition:fagsak", "fagsakRepository.finnFagsak(nyBehandling.fagsakId) ?: throw FunksjonellFeil(", ["nyBehandling.fagsakId", "repositoryResult"])
    c_new = g.condition(A, p["behandling"], "opprettBehandling", "76", "condition:new", "aktivBehandling == null || aktivBehandling.status == AVSLUTTET", ["aktivBehandling", "aktivBehandling.status"])
    c_reuse = g.condition(A, p["behandling"], "opprettBehandling", "136", "condition:reuse", "aktivBehandling.steg < StegType.BESLUTTE_VEDTAK", ["aktivBehandling.steg"])
    c_task = g.condition(A, p["behandling"], "opprettBehandling", "120", "condition:task", "lagretBehandling.opprettBehandleSakOppgave()", ["lagretBehandling.type", "lagretBehandling.skalBehandlesAutomatisk"])
    c_feed = g.condition(A, p["steg"], "håndterNyBehandlingOgSendInfotrygdFeed", "75", "condition:feed", "behandling.type == BehandlingType.FØRSTEGANGSBEHANDLING", ["behandling.type"])
    c_persist = g.condition(A, p["behandling"], "lagreNyOgDeaktiverGammelBehandling", "206", "condition:persistence-exception", "behandlingHentOgPersisterService.lagreEllerOppdater(behandling, false)", ["repository outcome"], "UNRESOLVED", ["rq.a.transaction-runtime"])
    g.edge(A, "a.entry", "a.access", "SEQUENTIAL", p["controller"], "opprettBehandling", "50-58")
    g.edge(A, "a.access", "a.service", "SEQUENTIAL", p["controller"], "opprettBehandling", "55-60")
    g.edge(A, "a.service", "a.fagsak", "CALL", p["controller"], "opprettBehandling", "60")
    g.edge(A, "a.fagsak", "a.active", "TRUE_BRANCH", p["behandling"], "opprettBehandling", "67-72", c_fagsak)
    g.edge(A, "a.fagsak", "a.fagsak_throw", "FALSE_BRANCH", p["behandling"], "opprettBehandling", "67-70", c_fagsak)
    g.edge(A, "a.active", "a.route", "SEQUENTIAL", p["behandling"], "opprettBehandling", "72-76")
    g.edge(A, "a.route", "a.new", "TRUE_BRANCH", p["behandling"], "opprettBehandling", "76-92", c_new)
    g.edge(A, "a.route", "a.reuse", "FALSE_BRANCH", p["behandling"], "opprettBehandling", "76-140", c_new)
    g.edge(A, "a.reuse", "a.person", "TRUE_BRANCH", p["behandling"], "opprettBehandling", "136-140", c_reuse)
    g.edge(A, "a.reuse", "a.reject", "FALSE_BRANCH", p["behandling"], "opprettBehandling", "136-145", c_reuse)
    g.edge(A, "a.new", "a.save", "SEQUENTIAL", p["behandling"], "opprettBehandling", "92-105")
    g.edge(A, "a.save", "a.vedtak", "SEQUENTIAL", p["behandling"], "opprettBehandling", "105-115")
    g.edge(A, "a.save", "a.persistence_throw", "EXCEPTION", p["behandling"], "lagreNyOgDeaktiverGammelBehandling", "206", c_persist)
    g.edge(A, "a.vedtak", "a.task_route", "SEQUENTIAL", p["behandling"], "opprettBehandling", "115-120")
    g.edge(A, "a.task_route", "a.task", "TRUE_BRANCH", p["behandling"], "opprettBehandling", "120-132", c_task)
    g.edge(A, "a.task_route", "a.person", "FALSE_BRANCH", p["behandling"], "opprettBehandling", "120-135", c_task)
    g.edge(A, "a.task", "a.person", "ASYNC_CONTINUATION", p["behandling"], "opprettBehandling", "125-135")
    g.edge(A, "a.person", "a.step", "RETURN", p["steg"], "håndterPersongrunnlag", "238-240")
    g.edge(A, "a.step", "a.feed_route", "RETURN", p["steg"], "håndterNyBehandlingOgSendInfotrygdFeed", "74-75")
    g.edge(A, "a.feed_route", "a.feed", "TRUE_BRANCH", p["steg"], "håndterNyBehandlingOgSendInfotrygdFeed", "75-79", c_feed)
    g.edge(A, "a.feed_route", "a.post_access", "FALSE_BRANCH", p["steg"], "håndterNyBehandlingOgSendInfotrygdFeed", "75-80", c_feed)
    g.edge(A, "a.feed", "a.post_access", "ASYNC_CONTINUATION", p["controller"], "opprettBehandling", "60-63")
    g.edge(A, "a.post_access", "a.return", "SEQUENTIAL", p["controller"], "opprettBehandling", "63-69")

    # Pilot B nodes and edges
    g.node("b.entry", B, "ENTRY", p["journal_task"], "doTask", "20", "entry", inputs=["task"])
    g.node("b.payload", B, "COMPUTE", p["journal_task"], "doTask", "21", "parse-vedtak-id", outputs=["vedtakId"])
    g.node("b.vedtak", B, "READ", p["journal_task"], "doTask", "22", "read-vedtak-behandling")
    g.node("b.service", B, "SERVICE_CALL", p["journal_task"], "doTask", "24", "call-journal-step", resolutionStatus="RESOLVED")
    g.node("b.fagsak", B, "READ", p["journal_step"], "utførStegOgAngiNeste", "44-50", "read-context")
    g.node("b.invalid", B, "THROW", p["journal_step"], "utførStegOgAngiNeste", "50-52", "invalid-fagsak")
    g.node("b.recipients", B, "COMPUTE", p["journal_step"], "utførStegOgAngiNeste", "57-71", "build-recipients")
    g.node("b.journal_loop", B, "COMPUTE", p["journal_step"], "utførStegOgAngiNeste", "74", "journal-loop-header")
    g.node("b.post", B, "INTERACTION", p["journal_service"], "journalførDokument", "70-83", "journal-post")
    g.node("b.catch", B, "CATCH", p["journal_service"], "journalførDokument", "90-101", "journal-catch")
    g.node("b.recovery", B, "INTERACTION", p["journal_service"], "hentEksisterendeJournalpost", "110-115", "journal-recovery")
    g.node("b.throw", B, "THROW", p["journal_service"], "journalførDokument", "100", "journal-rethrow")
    g.node("b.task_loop", B, "COMPUTE", p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "99", "task-loop-header")
    g.node("b.task_route", B, "COMPUTE", p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "100-103", "task-type-branch")
    g.node("b.task_special", B, "TASK_CREATE", p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "104-114", "create-special-distribution-task", outputs=["specialDistributionTask"])
    g.node("b.task_normal", B, "TASK_CREATE", p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "116-124", "create-normal-distribution-task", outputs=["normalDistributionTask"])
    g.node("b.task_throw", B, "THROW", p["steg"], "håndterSteg", "510-532", "distribution-task-save-failure")
    g.node("b.step", B, "WRITE", p["behandling"], "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-257", "persist-next-step")
    g.node("b.return", B, "RETURN", p["journal_task"], "doTask", "24-25", "task-return")
    c_valid = g.condition(B, p["journal_step"], "utførStegOgAngiNeste", "50", "condition:valid-fagsak", "fagsak == null || fagsak.type == FagsakType.INSTITUSJON && fagsak.institusjon == null", ["fagsak", "fagsak.type", "fagsak.institusjon"])
    c_jloop = g.condition(B, p["journal_step"], "utførStegOgAngiNeste", "74", "condition:journal-loop", "mottakere.forEach { mottakerInfo ->", ["mottakere", "mottakerInfo"])
    c_conflict = g.condition(B, p["journal_service"], "journalførDokument", "91-100", "condition:409", "when (ressursException.httpStatus)", ["ressursException.httpStatus"])
    c_tloop = g.condition(B, p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "99", "condition:task-loop", "journalposterTilDistribusjon.forEach {", ["journalposterTilDistribusjon", "it.key", "it.value"])
    c_tasktype = g.condition(B, p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "103", "condition:task-type", "it.value.erInstitusjonVerge || finnesBrevMottaker", ["it.value.erInstitusjonVerge", "finnesBrevMottaker"])
    c_task_save = g.condition(B, p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "114-124", "condition:task-save-exception", "taskRepository.save", ["task repository outcome"], "UNRESOLVED", ["rq.b.task-framework"])
    for left, right, kind, lines, condition in [
        ("b.entry", "b.payload", "SEQUENTIAL", "20-21", None), ("b.payload", "b.vedtak", "SEQUENTIAL", "21-22", None),
        ("b.vedtak", "b.service", "SEQUENTIAL", "22-24", None), ("b.service", "b.fagsak", "CALL", "24", None),
        ("b.fagsak", "b.invalid", "TRUE_BRANCH", "50-52", c_valid), ("b.fagsak", "b.recipients", "FALSE_BRANCH", "50-57", c_valid),
        ("b.recipients", "b.journal_loop", "SEQUENTIAL", "57-74", None),
        ("b.journal_loop", "b.post", "LOOP_ENTER", "74-75", c_jloop), ("b.journal_loop", "b.task_loop", "LOOP_EXIT", "74-89", c_jloop),
        ("b.post", "b.journal_loop", "LOOP_NEXT", "75-87", c_jloop), ("b.post", "b.catch", "EXCEPTION", "90-100", c_conflict),
        ("b.catch", "b.recovery", "TRUE_BRANCH", "91-99", c_conflict), ("b.catch", "b.throw", "FALSE_BRANCH", "100", c_conflict),
        ("b.recovery", "b.journal_loop", "LOOP_NEXT", "98-104", c_jloop),
        ("b.task_loop", "b.task_route", "LOOP_ENTER", "99-103", c_tloop), ("b.task_loop", "b.step", "LOOP_EXIT", "99-127", c_tloop),
        ("b.task_route", "b.task_special", "TRUE_BRANCH", "103-114", c_tasktype), ("b.task_route", "b.task_normal", "FALSE_BRANCH", "103-124", c_tasktype),
        ("b.task_special", "b.task_loop", "LOOP_NEXT", "114-126", c_tloop), ("b.task_normal", "b.task_loop", "LOOP_NEXT", "124-126", c_tloop),
        ("b.task_special", "b.task_throw", "EXCEPTION", "114", c_task_save), ("b.task_normal", "b.task_throw", "EXCEPTION", "124", c_task_save),
        ("b.step", "b.return", "RETURN", "89-92", None),
    ]:
        source_path = p["journal_service"] if left in {"b.post", "b.catch", "b.recovery"} else p["journal_step"] if left not in {"b.entry", "b.payload", "b.vedtak"} else p["journal_task"]
        symbol = "journalførDokument" if source_path == p["journal_service"] else "doTask" if source_path == p["journal_task"] else "utførStegOgAngiNeste"
        g.edge(B, left, right, kind, source_path, symbol, lines, condition)

    # Pilot C nodes and edges
    g.node("c.entry", C, "ENTRY", p["oppgave_task"], "doTask", "23", "entry", inputs=["task"])
    g.node("c.payload", C, "COMPUTE", p["oppgave_task"], "doTask", "24", "parse-payload", outputs=["OpprettOppgaveTaskDTO"])
    g.node("c.service", C, "SERVICE_CALL", p["oppgave_task"], "doTask", "25-32", "call-oppgave-service", resolutionStatus="RESOLVED")
    g.node("c.behandling", C, "READ", p["oppgave_service"], "opprettOppgave", "57-58", "read-treatment")
    g.node("c.existing", C, "READ", p["oppgave_service"], "opprettOppgave", "60-63", "read-existing-task")
    g.node("c.reuse", C, "RETURN", p["oppgave_service"], "opprettOppgave", "63-70", "reuse-existing-task")
    g.node("c.allocation", C, "READ", p["oppgave_service"], "opprettOppgave", "72-80", "read-allocation")
    g.node("c.request", C, "COMPUTE", p["oppgave_service"], "opprettOppgave", "82-98", "construct-request")
    g.node("c.remote", C, "INTERACTION", p["oppgave_service"], "opprettOppgave", "99", "remote-create")
    g.node("c.remote_throw", C, "THROW", p["client"], "opprettOppgave", "221-230", "remote-failure")
    g.node("c.construct", C, "COMPUTE", p["oppgave_service"], "opprettOppgave", "101", "construct-db-task")
    g.node("c.save", C, "WRITE", p["oppgave_service"], "opprettOppgave", "102", "persist-db-task")
    g.node("c.save_throw", C, "THROW", p["oppgave_service"], "opprettOppgave", "102", "local-save-failure")
    g.node("c.metadata", C, "WRITE", p["oppgave_task"], "doTask", "25-32", "write-task-metadata")
    g.node("c.return", C, "RETURN", p["oppgave_task"], "doTask", "32-33", "task-return")
    c_existing = g.condition(C, p["oppgave_service"], "opprettOppgave", "63", "condition:reuse", "eksisterendeOppgave != null && oppgavetype != Oppgavetype.Journalføring", ["eksisterendeOppgave", "oppgavetype"])
    c_remote = g.condition(C, p["client"], "opprettOppgave", "221-230", "condition:remote-exception", "kallEksternTjenesteRessurs(", ["HTTP outcome"], "UNRESOLVED", ["rq.c.remote-retry-idempotency"])
    c_save = g.condition(C, p["oppgave_service"], "opprettOppgave", "102", "condition:local-save-exception", "oppgaveRepository.save(oppgave)", ["repository outcome"], "UNRESOLVED", ["rq.c.partial-success"])
    for left, right, kind, source_path, symbol, lines, condition in [
        ("c.entry", "c.payload", "SEQUENTIAL", p["oppgave_task"], "doTask", "23-24", None),
        ("c.payload", "c.service", "SEQUENTIAL", p["oppgave_task"], "doTask", "24-25", None),
        ("c.service", "c.behandling", "CALL", p["oppgave_task"], "doTask", "25-32", None),
        ("c.behandling", "c.existing", "SEQUENTIAL", p["oppgave_service"], "opprettOppgave", "57-63", None),
        ("c.existing", "c.reuse", "TRUE_BRANCH", p["oppgave_service"], "opprettOppgave", "63-70", c_existing),
        ("c.existing", "c.allocation", "FALSE_BRANCH", p["oppgave_service"], "opprettOppgave", "63-72", c_existing),
        ("c.allocation", "c.request", "SEQUENTIAL", p["oppgave_service"], "opprettOppgave", "72-98", None),
        ("c.request", "c.remote", "SEQUENTIAL", p["oppgave_service"], "opprettOppgave", "82-99", None),
        ("c.remote", "c.remote_throw", "EXCEPTION", p["client"], "opprettOppgave", "221-230", c_remote),
        ("c.remote", "c.construct", "SEQUENTIAL", p["oppgave_service"], "opprettOppgave", "99-101", None),
        ("c.construct", "c.save", "SEQUENTIAL", p["oppgave_service"], "opprettOppgave", "101-102", None),
        ("c.save", "c.save_throw", "EXCEPTION", p["oppgave_service"], "opprettOppgave", "102", c_save),
        ("c.save", "c.metadata", "RETURN", p["oppgave_task"], "doTask", "25-32", None),
        ("c.reuse", "c.metadata", "RETURN", p["oppgave_task"], "doTask", "25-32", None),
        ("c.metadata", "c.return", "SEQUENTIAL", p["oppgave_task"], "doTask", "32-33", None),
    ]:
        g.edge(C, left, right, kind, source_path, symbol, lines, condition)

    for call_name, callee_name, continuation_name in [
        ("a.service", "a.fagsak", "a.post_access"),
        ("b.service", "b.fagsak", "b.return"),
        ("c.service", "c.behandling", "c.metadata"),
    ]:
        call = next(item for item in g.nodes if item["id"] == g.node_names[call_name])
        call["calleeEntryRef"] = g.node_names[callee_name]
        call["returnContinuationRef"] = g.node_names[continuation_name]

    # Aggregates, reads, writes, proofs
    g.aggregates = [
        {"aggregateRef": "aggregate.behandling", "type": "Behandling", "identityExpression": "Behandling.id", "identityEvidence": location(p["behandling_entity"], "41-45"), "instanceRoles": ["newTreatment", "previousActiveTreatment", "reusedTreatment"], "stateDimensions": {"presence": ["NON_EXISTENT", "CREATED", "PERSISTED"], "aktiv": [True, False], "status": ["UTREDES", "AVSLUTTET"], "step": "DYNAMIC"}},
        {"aggregateRef": "aggregate.vedtak", "type": "Vedtak", "identityExpression": "Vedtak.id", "identityEvidence": location(p["vedtak"], "21-29"), "instanceRoles": ["newDecision", "previousActiveDecision"], "stateDimensions": {"presence": ["NON_EXISTENT", "CREATED", "PERSISTED"], "aktiv": [True, False]}},
        {"aggregateRef": "aggregate.task", "type": "Task", "identityExpression": "Task.id plus task.type", "identityEvidence": location(p["task_repo"], "15-18"), "instanceRoles": ["createdOppgaveTask", "createdDistributionTask", "createdInfotrygdFeedTask"], "stateDimensions": {"presence": ["NON_EXISTENT", "CREATED", "PERSISTED"], "metadataOppgaveId": "DYNAMIC"}},
        {"aggregateRef": "aggregate.db-oppgave", "type": "DbOppgave", "identityExpression": "DbOppgave.id", "identityEvidence": location(p["db_oppgave"], "23-34"), "instanceRoles": ["existingOpenDbTask", "createdDbTask"], "stateDimensions": {"presence": ["NON_EXISTENT", "CREATED", "PERSISTED"], "gsakId": "DYNAMIC", "erFerdigstilt": [False, True]}},
    ]
    pr_a_new = g.proof(p["behandling"], "opprettBehandling", "92-100", "prestate:new-treatment", "CONSTRUCTOR_DEFAULT", "Behandling(...) has not existed before construction")
    pr_a_old = g.proof(p["behandling"], "lagreNyOgDeaktiverGammelBehandling", "193-196", "prestate:old-active", "QUERY_RESULT", "finnAktivForFagsak returns previousActiveTreatment with aktiv=true")
    pr_a_vedtak = g.proof(p["behandling"], "opprettOgInitierNyttVedtakForBehandling", "168-180", "prestate:new-decision", "CONSTRUCTOR_DEFAULT", "Vedtak(...) before repository.save")
    pr_a_task = g.proof(p["behandling"], "opprettBehandling", "120-126", "prestate:new-task", "GUARD", "opprettBehandleSakOppgave() and Task constructor")
    pr_a_reuse = g.proof(p["behandling"], "opprettBehandling", "72-76", "prestate:reused-treatment", "QUERY_RESULT", "aktivBehandling repository result and status guard")
    pr_a_step = g.proof(p["behandling"], "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-255", "prestate:step", "QUERY_RESULT", "hent(behandlingId) supplies previous step")
    pr_b_task = g.proof(p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "99-124", "prestate:distribution-task", "CONSTRUCTOR_DEFAULT", "new Task is constructed before taskRepository.save")
    pr_b_step = g.proof(p["behandling"], "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-255", "prestate:journal-step", "QUERY_RESULT", "hent(behandlingId) supplies previous step")
    pr_c_db = g.proof(p["oppgave_service"], "opprettOppgave", "101", "prestate:new-db-task", "CONSTRUCTOR_DEFAULT", "DbOppgave(...) before repository.save")
    pr_c_meta = g.proof(p["oppgave_task"], "doTask", "25", "prestate:metadata", "QUERY_RESULT", "task.metadata existing map entry or absence")
    w_a_new = g.write(A, "aggregate.behandling", "newTreatment", "presence", "REPOSITORY_SAVE", p["behandling"], "lagreNyOgDeaktiverGammelBehandling", "206", "write:new-treatment", "a.save", [pr_a_new], **{"from": "NON_EXISTENT", "to": "PERSISTED"})
    w_a_old = g.write(A, "aggregate.behandling", "previousActiveTreatment", "aktiv", "REPOSITORY_SAVE_AND_FLUSH", p["behandling"], "lagreNyOgDeaktiverGammelBehandling", "195-197", "write:deactivate-old", "a.save", [pr_a_old], **{"from": True, "to": False})
    w_a_vedtak = g.write(A, "aggregate.vedtak", "newDecision", "presence", "REPOSITORY_SAVE", p["behandling"], "opprettOgInitierNyttVedtakForBehandling", "168-180", "write:new-decision", "a.vedtak", [pr_a_vedtak], **{"from": "NON_EXISTENT", "to": "PERSISTED"})
    w_a_task = g.write(A, "aggregate.task", "createdOppgaveTask", "presence", "TASK_PERSIST", p["behandling"], "opprettBehandling", "125-132", "write:oppgave-task", "a.task", [pr_a_task], **{"from": "NON_EXISTENT", "to": "PERSISTED"})
    w_a_reuse = g.write(A, "aggregate.behandling", "reusedTreatment", "status", "REPOSITORY_SAVE", p["behandling"], "opprettBehandling", "136-140", "write:reuse-status", "a.reuse", [pr_a_reuse], **{"from": "AVSLUTTET", "to": "UTREDES"})
    w_a_step = g.write(A, "aggregate.behandling", "newTreatment", "step", "REPOSITORY_SAVE", p["behandling"], "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-257", "write:step", "a.step", [pr_a_step], fromExpression="behandling.steg", toExpression="nesteSteg")
    w_b_special = g.write(B, "aggregate.task", "createdDistributionTask", "presence", "TASK_PERSIST", p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "104-114", "write:special-task", "b.task_special", [pr_b_task], **{"from": "NON_EXISTENT", "to": "PERSISTED"})
    w_b_normal = g.write(B, "aggregate.task", "createdDistributionTask", "presence", "TASK_PERSIST", p["journal_step"], "lagTaskForÅDistribuereVedtaksbrev", "116-124", "write:normal-task", "b.task_normal", [pr_b_task], **{"from": "NON_EXISTENT", "to": "PERSISTED"})
    w_b_step = g.write(B, "aggregate.behandling", "newTreatment", "step", "REPOSITORY_SAVE", p["behandling"], "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-257", "write:journal-step", "b.step", [pr_b_step], fromExpression="behandling.steg", toExpression="nesteSteg")
    w_c_db = g.write(C, "aggregate.db-oppgave", "createdDbTask", "presence", "REPOSITORY_SAVE", p["oppgave_service"], "opprettOppgave", "101-102", "write:db-task", "c.save", [pr_c_db], **{"from": "NON_EXISTENT", "to": "PERSISTED"})
    w_c_meta = g.write(C, "aggregate.task", "createdOppgaveTask", "metadataOppgaveId", "DIRTY_CHECKING", p["oppgave_task"], "doTask", "25-32", "write:metadata-oppgave-id", "c.metadata", [pr_c_meta], fromExpression='task.metadata["oppgaveId"]', toExpression="OppgaveService.opprettOppgave return value")
    g.reads = [
        {"id": stable_id("read", source_identity(p["behandling"], "opprettBehandling", "67-74", "read:create-context")), "operationRef": A, "aggregateRef": "aggregate.behandling", "instanceRole": "previousActiveTreatment", "stateDimension": "aktiv", "queryOrExpression": "finnAktivForFagsak", "sourceLocation": location(p["behandling"], "67-74"), "producesPreStateFor": [w_a_old], "proofOrigin": "MANUALLY_CONFIRMED_FROM_SOURCE", "sourceIdentity": source_identity(p["behandling"], "opprettBehandling", "67-74", "read:create-context")},
        {"id": stable_id("read", source_identity(p["journal_task"], "doTask", "21-22", "read:vedtak")), "operationRef": B, "aggregateRef": "aggregate.vedtak", "instanceRole": "newDecision", "stateDimension": "presence", "queryOrExpression": "vedtakService.hent(vedtakId)", "sourceLocation": location(p["journal_task"], "21-22"), "producesPreStateFor": [], "proofOrigin": "MANUALLY_CONFIRMED_FROM_SOURCE", "sourceIdentity": source_identity(p["journal_task"], "doTask", "21-22", "read:vedtak")},
        {"id": stable_id("read", source_identity(p["oppgave_service"], "opprettOppgave", "60-63", "read:existing-db-task")), "operationRef": C, "aggregateRef": "aggregate.db-oppgave", "instanceRole": "existingOpenDbTask", "stateDimension": "erFerdigstilt", "queryOrExpression": "findByOppgavetypeAndBehandlingAndIkkeFerdigstilt", "sourceLocation": location(p["oppgave_service"], "60-63"), "producesPreStateFor": [], "proofOrigin": "MANUALLY_CONFIRMED_FROM_SOURCE", "sourceIdentity": source_identity(p["oppgave_service"], "opprettOppgave", "60-63", "read:existing-db-task")},
    ]

    # Interactions
    i_post = g.interaction(B, "b.post", p["journal_service"], "journalførDokument", "71-83", "interaction:journal-post", "IntegrasjonClient", "dokarkiv", "POST", "/arkiv/v4", "CREATE_AND_FINALIZE_JOURNALPOST", ["ArkiverDokumentRequest -> HTTP body", "eksternReferanseId -> ArkiverDokumentRequest.eksternReferanseId"], ["ArkiverDokumentResponse.journalpostId -> journalpostId"], ["generated eksternReferanseId -> archive request"], ["path.b.success", "path.b.recovered", "path.b.journal-first-failure", "path.b.task-middle-failure"], [location(p["journal_service"], "70-83"), location(p["client"], "437-448")], ["rq.b.external-journal-durability", "rq.b.task-framework"])
    i_recovery = g.interaction(B, "b.recovery", p["journal_service"], "hentEksisterendeJournalpost", "110-115", "interaction:journal-recovery", "IntegrasjonClient", "dokarkiv", "POST", "/journalpost", "LOOKUP_EXISTING_JOURNALPOST_AFTER_409", ["fnr -> JournalposterForBrukerRequest.brukerId", "antall=50 -> request"], ["matching Journalpost.journalpostId -> recovered journalpostId"], ["eksternReferanseId -> selected Journalpost.eksternReferanseId"], ["path.b.recovered"], [location(p["journal_service"], "107-115"), location(p["client"], "349-358")], ["rq.b.external-journal-durability", "rq.b.task-framework"])
    i_oppgave = g.interaction(C, "c.remote", p["oppgave_service"], "opprettOppgave", "99", "interaction:oppgave-create", "IntegrasjonClient", "oppgave", "POST", "/oppgave/opprett", "CREATE_OPPGAVE", ["OpprettOppgaveRequest -> HTTP body"], ["OppgaveResponse.oppgaveId -> opprettetOppgaveId"], ["OppgaveResponse.oppgaveId -> DbOppgave.gsakId", "OppgaveService return -> task.metadata[oppgaveId]"], ["path.c.success", "path.c.remote-failure", "path.c.local-save-failure"], [location(p["oppgave_service"], "82-102"), location(p["client"], "218-230")], ["rq.c.remote-retry-idempotency", "rq.c.partial-success"])

    # Transactions, loops, and framework causality
    a_controller_nodes = [g.node_names[name] for name in ["a.entry", "a.access", "a.service", "a.post_access", "a.return"]]
    a_service_nodes = [item["id"] for item in g.nodes if item["operationRef"] == A and item["id"] not in a_controller_nodes]
    b_task_nodes = [g.node_names[name] for name in ["b.entry", "b.payload", "b.vedtak", "b.service", "b.return"]]
    b_service_nodes = [item["id"] for item in g.nodes if item["operationRef"] == B and item["id"] not in b_task_nodes]
    c_nodes = [item["id"] for item in g.nodes if item["operationRef"] == C]
    g.transactions = [
        {"id": "tx.a.controller", "operationRef": A, "kind": "NON_TRANSACTIONAL", "entryNodeRef": a_controller_nodes[0], "exitNodeRefs": [a_controller_nodes[-1]], "nodeRefs": a_controller_nodes, "propagation": "NONE", "rollbackOn": [], "noRollbackOn": [], "commitEvidence": [], "rollbackEvidence": [], "sourceEvidence": [location(p["controller"], "49-70")], "proofStatus": "SOURCE_PROVEN", "singletonReason": None, "externalEffectRefs": []},
        {"id": "tx.a.required", "operationRef": A, "kind": "REQUIRED", "entryNodeRef": g.node_names["a.fagsak"], "exitNodeRefs": [g.node_names["a.feed_route"], g.node_names["a.reject"], g.node_names["a.persistence_throw"]], "nodeRefs": a_service_nodes, "propagation": "REQUIRED", "rollbackOn": ["RuntimeException"], "noRollbackOn": [], "commitEvidence": [location(p["steg"], "72-80")], "rollbackEvidence": [location(p["steg"], "72-80")], "sourceEvidence": [location(p["steg"], "72-80"), location(p["behandling"], "65-66")], "proofStatus": "UNRESOLVED", "singletonReason": None, "externalEffectRefs": [], "reviewQueueRefs": ["rq.a.transaction-runtime"]},
        {"id": "tx.b.task-framework", "operationRef": B, "kind": "TASK_FRAMEWORK", "entryNodeRef": b_task_nodes[0], "exitNodeRefs": [b_task_nodes[-1]], "nodeRefs": b_task_nodes, "propagation": "UNKNOWN", "rollbackOn": [], "noRollbackOn": [], "commitEvidence": [], "rollbackEvidence": [], "sourceEvidence": [location(p["journal_task"], "14-25")], "proofStatus": "UNRESOLVED", "singletonReason": None, "externalEffectRefs": [i_post, i_recovery], "reviewQueueRefs": ["rq.b.task-framework"]},
        {"id": "tx.b.required", "operationRef": B, "kind": "REQUIRED", "entryNodeRef": g.node_names["b.fagsak"], "exitNodeRefs": [g.node_names["b.step"], g.node_names["b.invalid"], g.node_names["b.throw"]], "nodeRefs": b_service_nodes, "propagation": "REQUIRED", "rollbackOn": ["Exception"], "noRollbackOn": [], "commitEvidence": [location(p["steg"], "389-400")], "rollbackEvidence": [location(p["steg"], "510-532")], "sourceEvidence": [location(p["steg"], "389-400")], "proofStatus": "SOURCE_PROVEN", "singletonReason": None, "externalEffectRefs": [i_post, i_recovery]},
        {"id": "tx.c.task-framework", "operationRef": C, "kind": "TASK_FRAMEWORK", "entryNodeRef": c_nodes[0], "exitNodeRefs": [g.node_names["c.return"], g.node_names["c.remote_throw"], g.node_names["c.save_throw"]], "nodeRefs": c_nodes, "propagation": "UNKNOWN", "rollbackOn": [], "noRollbackOn": [], "commitEvidence": [], "rollbackEvidence": [], "sourceEvidence": [location(p["oppgave_task"], "14-33")], "proofStatus": "UNRESOLVED", "singletonReason": None, "externalEffectRefs": [i_oppgave], "reviewQueueRefs": ["rq.c.remote-retry-idempotency", "rq.c.partial-success"]},
    ]
    g.loops = [
        {"id": "loop.b.journal", "operationRef": B, "headerNodeRef": g.node_names["b.journal_loop"], "iterableValueRef": "mottakere", "itemIdentityRef": "mottakerInfo.brukerId + brukerIdType + erInstitusjonVerge", "enterEdgeRef": g.edge_pairs[("b.journal_loop", "b.post")], "nextEdgeRef": g.edge_pairs[("b.post", "b.journal_loop")], "exitEdgeRef": g.edge_pairs[("b.journal_loop", "b.task_loop")], "itemBranchRefs": [c_conflict], "zeroItemPathRef": "path.b.zero-recipient-source-infeasible", "completedItemEffectRefs": [i_post, i_recovery], "failurePositions": ["FIRST_ITEM", "MIDDLE_ITEM", "LAST_ITEM"], "sourceEvidence": [location(p["journal_step"], "57-87")]},
        {"id": "loop.b.tasks", "operationRef": B, "headerNodeRef": g.node_names["b.task_loop"], "iterableValueRef": "journalposterTilDistribusjon", "itemIdentityRef": "Map.Entry<journalpostId,MottakerInfo>.key", "enterEdgeRef": g.edge_pairs[("b.task_loop", "b.task_route")], "nextEdgeRef": g.edge_pairs[("b.task_normal", "b.task_loop")], "exitEdgeRef": g.edge_pairs[("b.task_loop", "b.step")], "itemBranchRefs": [c_tasktype, c_task_save], "zeroItemPathRef": "path.b.zero-recipient-source-infeasible", "completedItemEffectRefs": [w_b_special, w_b_normal], "failurePositions": ["FIRST_ITEM", "MIDDLE_ITEM", "LAST_ITEM"], "sourceEvidence": [location(p["journal_step"], "94-127")]},
    ]
    g.framework = [
        {"id": "framework.a.oppgave-task", "framework": "familie-prosessering", "producerNodeRef": g.node_names["a.task"], "consumerNodeRef": g.node_names["c.entry"], "causalityKind": "TASK_DISPATCH", "ordering": "AFTER_COMMIT", "retrySemantics": "maxAntallFeil=3 on consumer annotation; scheduling/commit details unresolved", "sourceEvidence": [location(p["behandling"], "120-132"), location(p["oppgave_task"], "14-23")], "proofStatus": "UNRESOLVED", "reviewQueueRefs": ["rq.c.remote-retry-idempotency"]},
        {"id": "framework.b.distribution-task", "framework": "familie-prosessering", "producerNodeRef": g.node_names["b.task_normal"], "consumerNodeRef": g.node_names["b.return"], "causalityKind": "TASK_DISPATCH", "ordering": "UNKNOWN", "retrySemantics": "External framework contract not present in allowed source", "sourceEvidence": [location(p["journal_step"], "99-125")], "proofStatus": "UNRESOLVED", "reviewQueueRefs": ["rq.b.task-framework"]},
    ]

    # Operation graph declarations
    for operation, kind, symbol, entry in [
        (A, "HTTP", f"{p['controller']}#opprettBehandling", "a.entry"),
        (B, "TASK_DO", f"{p['journal_task']}#doTask", "b.entry"),
        (C, "TASK_DO", f"{p['oppgave_task']}#doTask", "c.entry"),
    ]:
        g.operations.append({
            "operationRef": operation, "kind": kind, "sourceSymbol": symbol,
            "entryNodeRef": g.node_names[entry],
            "nodeRefs": [item["id"] for item in g.nodes if item["operationRef"] == operation],
            "edgeRefs": [item["id"] for item in g.edges if item["operationRef"] == operation],
        })

    def transition(write_ref: str) -> dict:
        item = next(write for write in g.writes if write["id"] == write_ref)
        return {key: item[key] for key in ("aggregateRef", "instanceRole", "stateDimension", "from", "to", "fromExpression", "toExpression") if key in item} | {"writeRef": write_ref}

    g.path("path.a.new-task-feed", A, ["a.entry", "a.access", "a.service", "a.fagsak", "a.active", "a.route", "a.new", "a.save", "a.vedtak", "a.task_route", "a.task", "a.person", "a.step", "a.feed_route", "a.feed", "a.post_access", "a.return"], [c_fagsak, c_new, c_task, c_feed], [transition(w_a_new), transition(w_a_old), transition(w_a_vedtak), transition(w_a_task), transition(w_a_step)], "SUCCESS", "COMMITTED", [])
    g.path("path.a.new-no-task", A, ["a.entry", "a.access", "a.service", "a.fagsak", "a.active", "a.route", "a.new", "a.save", "a.vedtak", "a.task_route", "a.person", "a.step", "a.feed_route", "a.post_access", "a.return"], [c_fagsak, c_new, c_task, c_feed], [transition(w_a_new), transition(w_a_vedtak), transition(w_a_step)], "SUCCESS", "COMMITTED", [])
    g.path("path.a.reuse", A, ["a.entry", "a.access", "a.service", "a.fagsak", "a.active", "a.route", "a.reuse", "a.person", "a.step", "a.feed_route", "a.post_access", "a.return"], [c_fagsak, c_new, c_reuse, c_feed], [transition(w_a_reuse), transition(w_a_step)], "SUCCESS", "COMMITTED", [])
    g.path("path.a.business-reject", A, ["a.entry", "a.access", "a.service", "a.fagsak", "a.active", "a.route", "a.reuse", "a.reject"], [c_fagsak, c_new, c_reuse], [], "BUSINESS_FAILURE", "FULL_ROLLBACK", [])
    g.path("path.a.missing-fagsak", A, ["a.entry", "a.access", "a.service", "a.fagsak", "a.fagsak_throw"], [c_fagsak], [], "BUSINESS_FAILURE", "FULL_ROLLBACK", [])
    g.path("path.a.persistence-failure", A, ["a.entry", "a.access", "a.service", "a.fagsak", "a.active", "a.route", "a.new", "a.save", "a.persistence_throw"], [c_fagsak, c_new, c_persist], [], "TECHNICAL_FAILURE", "FULL_ROLLBACK", [])
    g.path("path.b.invalid-fagsak", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.invalid"], [c_valid], [], "TECHNICAL_FAILURE", "FULL_ROLLBACK", [])
    g.path("path.b.zero-recipient-source-infeasible", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.task_loop", "b.step", "b.return"], [c_valid, c_jloop, c_tloop], [transition(w_b_step)], "SOURCE_INFEASIBLE", "NO_LOCAL_CHANGE", [], disposition="EXCLUDED_WITH_SOURCE_REASON")
    g.path("path.b.success", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.journal_loop", "b.task_loop", "b.task_route", "b.task_normal", "b.task_loop", "b.step", "b.return"], [c_valid, c_jloop, c_tloop, c_tasktype], [transition(w_b_normal), transition(w_b_step)], "SUCCESS", "PARTIAL_COMMIT", [{"kind": "REMOTE_DURABLE", "semantic": "all journal POST effects remain external"}], [{"loopSemantic": "journal recipients", "failurePosition": None, "completedItemCount": "ALL", "completedEffectSemantics": ["journalposts"]}, {"loopSemantic": "distribution tasks", "failurePosition": None, "completedItemCount": "ALL", "completedEffectSemantics": ["persisted tasks"]}])
    g.path("path.b.recovered", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.catch", "b.recovery", "b.journal_loop", "b.task_loop", "b.task_route", "b.task_normal", "b.task_loop", "b.step", "b.return"], [c_valid, c_jloop, c_conflict, c_tloop, c_tasktype], [transition(w_b_normal), transition(w_b_step)], "RECOVERED", "PARTIAL_COMMIT", [{"kind": "REMOTE_DURABLE", "semantic": "existing journalpost selected by eksternReferanseId"}], [{"loopSemantic": "journal recipients", "failurePosition": None, "completedItemCount": "ALL", "completedEffectSemantics": ["existing or created journalposts"]}])
    g.path("path.b.journal-first-failure", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.catch", "b.throw"], [c_valid, c_jloop, c_conflict], [], "TECHNICAL_FAILURE", "FULL_ROLLBACK", [], [{"loopSemantic": "journal recipients", "failurePosition": "FIRST_ITEM", "completedItemCount": 0, "completedEffectSemantics": []}])
    g.path("path.b.journal-middle-failure", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.journal_loop", "b.post", "b.catch", "b.throw"], [c_valid, c_jloop, c_conflict], [], "PARTIAL_FAILURE", "NO_LOCAL_CHANGE", [{"kind": "REMOTE_PREFIX", "semantic": "one or more earlier journalposts remain durable"}], [{"loopSemantic": "journal recipients", "failurePosition": "MIDDLE_ITEM", "completedItemCount": 1, "completedEffectSemantics": ["journalpost prefix"]}])
    g.path("path.b.journal-last-failure", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.journal_loop", "b.post", "b.catch", "b.throw"], [c_valid, c_jloop, c_conflict], [], "PARTIAL_FAILURE", "NO_LOCAL_CHANGE", [{"kind": "REMOTE_PREFIX", "semantic": "all but last journalpost remain durable"}], [{"loopSemantic": "journal recipients", "failurePosition": "LAST_ITEM", "completedItemCount": "N-1", "completedEffectSemantics": ["all earlier journalposts"]}])
    g.path("path.b.task-first-failure", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.journal_loop", "b.task_loop", "b.task_route", "b.task_normal", "b.task_throw"], [c_valid, c_jloop, c_tloop, c_tasktype, c_task_save], [], "PARTIAL_FAILURE", "NO_LOCAL_CHANGE", [{"kind": "REMOTE_DURABLE", "semantic": "all journalposts created before task phase"}], [{"loopSemantic": "distribution tasks", "failurePosition": "FIRST_ITEM", "completedItemCount": 0, "completedEffectSemantics": []}])
    g.path("path.b.task-middle-failure", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.journal_loop", "b.task_loop", "b.task_route", "b.task_special", "b.task_loop", "b.task_route", "b.task_normal", "b.task_throw"], [c_valid, c_jloop, c_tloop, c_tasktype, c_task_save], [transition(w_b_special)], "PARTIAL_FAILURE", "PARTIAL_COMMIT", [{"kind": "REMOTE_DURABLE", "semantic": "all journalposts created before task phase"}, {"kind": "LOCAL_PREFIX", "semantic": "one or more distribution tasks persisted"}], [{"loopSemantic": "distribution tasks", "failurePosition": "MIDDLE_ITEM", "completedItemCount": 1, "completedEffectSemantics": ["persisted distribution task prefix"]}])
    g.path("path.b.task-last-failure", B, ["b.entry", "b.payload", "b.vedtak", "b.service", "b.fagsak", "b.recipients", "b.journal_loop", "b.post", "b.journal_loop", "b.task_loop", "b.task_route", "b.task_special", "b.task_loop", "b.task_route", "b.task_normal", "b.task_throw"], [c_valid, c_jloop, c_tloop, c_tasktype, c_task_save], [transition(w_b_special)], "PARTIAL_FAILURE", "PARTIAL_COMMIT", [{"kind": "REMOTE_DURABLE", "semantic": "all journalposts created before task phase"}, {"kind": "LOCAL_PREFIX", "semantic": "all but last distribution task persisted"}], [{"loopSemantic": "distribution tasks", "failurePosition": "LAST_ITEM", "completedItemCount": "N-1", "completedEffectSemantics": ["all earlier distribution tasks"]}])
    g.path("path.c.reuse", C, ["c.entry", "c.payload", "c.service", "c.behandling", "c.existing", "c.reuse", "c.metadata", "c.return"], [c_existing], [transition(w_c_meta)], "SUCCESS", "UNKNOWN", [])
    g.path("path.c.success", C, ["c.entry", "c.payload", "c.service", "c.behandling", "c.existing", "c.allocation", "c.request", "c.remote", "c.construct", "c.save", "c.metadata", "c.return"], [c_existing], [transition(w_c_db), transition(w_c_meta)], "SUCCESS", "PARTIAL_COMMIT", [{"kind": "REMOTE_DURABLE", "semantic": "Oppgave created remotely"}])
    g.path("path.c.remote-failure", C, ["c.entry", "c.payload", "c.service", "c.behandling", "c.existing", "c.allocation", "c.request", "c.remote", "c.remote_throw"], [c_existing, c_remote], [], "TECHNICAL_FAILURE", "NO_LOCAL_CHANGE", [])
    g.path("path.c.local-save-failure", C, ["c.entry", "c.payload", "c.service", "c.behandling", "c.existing", "c.allocation", "c.request", "c.remote", "c.construct", "c.save", "c.save_throw"], [c_existing, c_save], [], "PARTIAL_FAILURE", "NO_LOCAL_CHANGE", [{"kind": "REMOTE_DURABLE", "semantic": "OppgaveResponse.oppgaveId exists but DbOppgave save failed"}])

    graph = {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_SEMANTIC_GRAPH_V1_PILOT",
        "projectRef": PROJECT, "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW",
        "sourceScopeRef": "source-scope.yaml", "reviewQueueRef": "review-queue.yaml",
        "independentReview": None, "operationGraphs": g.operations, "nodes": g.nodes, "edges": g.edges,
        "conditions": g.conditions, "aggregates": g.aggregates, "preStateProofs": g.proofs,
        "reads": g.reads, "writes": g.writes, "interactions": g.interactions,
        "transactionRegions": g.transactions, "loops": g.loops, "frameworkFacts": g.framework,
        "sourceCensus": {},
    }
    for path_item in g.paths:
        path_item["effectSignature"] = _signature(path_item, graph)
    paths_document = {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_SEMANTIC_PATHS_V1_PILOT",
        "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW", "paths": g.paths,
    }
    names = {name: ref for name, ref in g.node_names.items()}
    return graph, paths_document, names


CANDIDATE_SPECS = [
    # operation, kind, path key, symbol, range, role
    (A, "METHOD_CALL", "controller", "opprettBehandling", "51-58", "access-validation"),
    (A, "METHOD_CALL", "controller", "opprettBehandling", "60", "call-steg-service"),
    (A, "METHOD_CALL", "controller", "opprettBehandling", "63", "post-access"),
    (A, "RETURN", "controller", "opprettBehandling", "64-69", "http-return"),
    (A, "TRANSACTION_ANNOTATION", "steg", "håndterNyBehandlingOgSendInfotrygdFeed", "72-80", "required-transaction"),
    (A, "BRANCH", "steg", "håndterNyBehandlingOgSendInfotrygdFeed", "75-79", "first-treatment-feed"),
    (A, "METHOD_CALL", "steg", "håndterNyBehandling", "91", "create-treatment"),
    (A, "BRANCH", "steg", "håndterNyBehandling", "93-113", "derive-children"),
    (A, "METHOD_CALL", "steg", "håndterNyBehandling", "116-123", "person-basis"),
    (A, "READ", "behandling", "opprettBehandling", "67-74", "read-fagsak-active-last"),
    (A, "BRANCH", "behandling", "opprettBehandling", "76", "new-reuse-route"),
    (A, "CONSTRUCTOR", "behandling", "opprettBehandling", "92-100", "new-treatment"),
    (A, "WRITE", "behandling", "opprettBehandling", "105", "persist-treatment"),
    (A, "BRANCH", "behandling", "opprettBehandling", "106-112", "optional-application-info"),
    (A, "EVENT", "behandling", "opprettBehandling", "113", "statistics-event"),
    (A, "WRITE", "behandling", "opprettBehandling", "115", "new-decision"),
    (A, "BRANCH", "behandling", "opprettBehandling", "120-133", "optional-oppgave-task"),
    (A, "WRITE", "behandling", "opprettBehandling", "136-140", "reuse-treatment"),
    (A, "THROW", "behandling", "opprettBehandling", "142-145", "reject-active-late"),
    (A, "READ", "behandling", "lagreNyOgDeaktiverGammelBehandling", "193", "read-active-treatment"),
    (A, "WRITE", "behandling", "lagreNyOgDeaktiverGammelBehandling", "195-197", "deactivate-old"),
    (A, "WRITE", "behandling", "lagreNyOgDeaktiverGammelBehandling", "206", "save-new-treatment"),
    (A, "CONSTRUCTOR", "behandling", "opprettOgInitierNyttVedtakForBehandling", "168-180", "new-decision"),
    (A, "WRITE", "behandling", "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-257", "next-step"),
    (A, "TECHNICAL", "behandling", "lagreNyOgDeaktiverGammelBehandling", "205", "logging-only"),
    (B, "ENTRY", "journal_task", "doTask", "20-24", "task-entry-payload-service"),
    (B, "READ", "journal_task", "doTask", "21-22", "read-vedtak"),
    (B, "TRANSACTION_ANNOTATION", "steg", "håndterJournalførVedtaksbrev", "389-400", "required-transaction"),
    (B, "READ", "journal_step", "utførStegOgAngiNeste", "44-55", "read-context"),
    (B, "BRANCH", "journal_step", "utførStegOgAngiNeste", "50-52", "invalid-fagsak"),
    (B, "BRANCH", "journal_step", "utførStegOgAngiNeste", "59-71", "recipient-construction"),
    (B, "LOOP", "journal_step", "utførStegOgAngiNeste", "74-87", "journal-recipient-loop"),
    (B, "INTERACTION", "journal_service", "journalførDokument", "70-83", "journal-post"),
    (B, "BRANCH", "journal_service", "journalførDokument", "85-87", "journal-finished"),
    (B, "CATCH", "journal_service", "journalførDokument", "90-101", "409-recovery"),
    (B, "INTERACTION", "journal_service", "hentEksisterendeJournalpost", "107-115", "journal-recovery"),
    (B, "LOOP", "journal_step", "lagTaskForÅDistribuereVedtaksbrev", "99-126", "distribution-task-loop"),
    (B, "BRANCH", "journal_step", "lagTaskForÅDistribuereVedtaksbrev", "100-124", "distribution-task-type"),
    (B, "WRITE", "journal_step", "lagTaskForÅDistribuereVedtaksbrev", "104-114", "save-special-task"),
    (B, "WRITE", "journal_step", "lagTaskForÅDistribuereVedtaksbrev", "116-124", "save-normal-task"),
    (B, "WRITE", "behandling", "leggTilStegPåBehandlingOgSettTidligereStegSomUtført", "254-257", "next-step"),
    (C, "ENTRY", "oppgave_task", "doTask", "23-32", "task-entry-payload-service-metadata"),
    (C, "READ", "oppgave_service", "opprettOppgave", "57-63", "read-treatment-existing-task"),
    (C, "BRANCH", "oppgave_service", "opprettOppgave", "63-71", "reuse-existing"),
    (C, "READ", "oppgave_service", "opprettOppgave", "72-80", "read-allocation"),
    (C, "BRANCH", "oppgave_service", "opprettOppgave", "75-80", "missing-allocation-warning"),
    (C, "CONSTRUCTOR", "oppgave_service", "opprettOppgave", "82-98", "request"),
    (C, "BRANCH", "oppgave_service", "opprettOppgave", "93-97", "behandles-av-applikasjon"),
    (C, "INTERACTION", "oppgave_service", "opprettOppgave", "99", "remote-create"),
    (C, "CORRELATION", "oppgave_service", "opprettOppgave", "99-102", "remote-id-to-db"),
    (C, "WRITE", "oppgave_service", "opprettOppgave", "101-102", "save-db-task"),
    (C, "TECHNICAL", "oppgave_service", "økTellerForAntallOppgaveTyper", "157-163", "metrics-only"),
]


def extract_candidates_from_scope(project_root: Path) -> list[dict]:
    candidates_by_id: dict[str, dict] = {}
    for operation, kind, path_key, symbol, source_range, role in CANDIDATE_SPECS:
        path = PATHS[path_key]
        start_end = source_range.split("-", 1)
        start, end = int(start_end[0]), int(start_end[-1])
        lines = (project_root / path).read_text(encoding="utf-8").splitlines()
        if start < 1 or end > len(lines):
            raise ValueError(f"candidate source range no longer exists: {path}:{source_range}")
        snippet = "\n".join(lines[start - 1:end]).strip()
        identity = source_identity(path, symbol, source_range, f"candidate:{kind}:{role}")
        candidate = {
            "id": stable_id("candidate", identity), "operationRef": operation, "kind": kind,
            "operationRefs": [operation],
            "sourceIdentity": identity, "sourceLocation": location(path, source_range),
            "symbol": f"{path}#{symbol}", "snippet": snippet,
        }
        if candidate["id"] in candidates_by_id:
            existing = candidates_by_id[candidate["id"]]
            existing["operationRefs"] = sorted(set(existing["operationRefs"] + [operation]))
        else:
            candidates_by_id[candidate["id"]] = candidate
    return list(candidates_by_id.values())


def build_review_queue(graph: dict) -> dict:
    fact_refs = {
        queue_id: sorted(
            item["id"]
            for collection in ("nodes", "conditions", "interactions", "transactionRegions", "frameworkFacts")
            for item in graph[collection]
            if queue_id in item.get("reviewQueueRefs", [])
        )
        for queue_id in [
            "rq.a.deep-person-basis", "rq.a.transaction-runtime", "rq.b.external-journal-durability",
            "rq.b.task-framework", "rq.c.remote-retry-idempotency", "rq.c.partial-success",
        ]
    }
    questions = {
        "rq.a.deep-person-basis": "Confirm the complete dynamic BehandlingSteg dispatch and all downstream person-basis persistence beyond this bounded pilot graph.",
        "rq.a.transaction-runtime": "Confirm Spring proxy participation, checked-exception rollback policy, and exact commit point for nested REQUIRED calls.",
        "rq.b.external-journal-durability": "Confirm Joark durability and consistency guarantees for created or recovered journalposts after local rollback.",
        "rq.b.task-framework": "Confirm familie-prosessering doTask transaction ownership, retry timing, metadata persistence, and completion semantics.",
        "rq.c.remote-retry-idempotency": "Confirm whether retry after an ambiguous Oppgave response can duplicate remote Oppgaver and whether an idempotency key exists outside allowed source.",
        "rq.c.partial-success": "Confirm task-framework behavior when remote Oppgave succeeds but DbOppgave save fails, including compensation and retry correlation.",
    }
    items = [{
        "id": queue_id, "status": "OPEN", "question": questions[queue_id],
        "requiredEvidence": "Independent source review or official framework/service contract",
        "relatedFactRefs": refs, "proofStatus": "UNRESOLVED",
    } for queue_id, refs in fact_refs.items()]
    return {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_SEMANTIC_REVIEW_QUEUE_V1",
        "lifecycleStatus": "PENDING_INDEPENDENT_REVIEW", "declaredCount": len(items), "items": items,
    }


def build_adjudications(candidates: list[dict], graph: dict, review_queue: dict) -> dict:
    all_facts = [
        item
        for collection in ("operationGraphs", "nodes", "conditions", "reads", "writes", "interactions", "transactionRegions", "loops", "frameworkFacts")
        for item in graph[collection]
    ]
    queue_by_operation = {
        A: "rq.a.deep-person-basis", B: "rq.b.task-framework", C: "rq.c.remote-retry-idempotency",
    }
    adjudications = []
    for candidate in candidates:
        candidate_start = int(candidate["sourceIdentity"]["sourceRange"].split("-", 1)[0])
        same_operation = [item for item in all_facts if item.get("operationRef") == candidate["operationRef"]]
        matched = []
        for item in same_operation:
            loc = item.get("sourceLocation") or item.get("callerSourceLocation")
            if not isinstance(loc, str) or ":" not in loc:
                continue
            match = re.match(r"(.+):(\d+)(?:-(\d+))?$", loc)
            if match and match.group(1) == candidate["sourceIdentity"]["sourcePath"]:
                if int(match.group(2)) <= candidate_start <= int(match.group(3) or match.group(2)):
                    matched.append(item.get("id") or item.get("operationRef"))
        role = candidate["sourceIdentity"]["semanticRole"]
        if "TECHNICAL" in candidate["kind"] or any(token in role for token in ("logging-only", "metrics-only", "missing-allocation-warning")):
            adjudications.append({
                "candidateRef": candidate["id"], "disposition": "EXCLUDED_WITH_SOURCE_REASON",
                "graphRefs": [], "sourceReason": "Logging, metrics, or warning-only source has no modeled business state or boundary effect.",
                "reviewQueueRef": None,
            })
        elif matched:
            adjudications.append({
                "candidateRef": candidate["id"], "disposition": "INCLUDED",
                "graphRefs": sorted(set(matched)), "sourceReason": "Manually traced to the referenced shared source fact.",
                "reviewQueueRef": None,
            })
        else:
            queue_ref = queue_by_operation[candidate["operationRef"]]
            adjudications.append({
                "candidateRef": candidate["id"], "disposition": "UNRESOLVED_IN_REVIEW_QUEUE",
                "graphRefs": [], "sourceReason": "Candidate is source-visible but its complete semantic expansion is outside the proved pilot graph.",
                "reviewQueueRef": queue_ref,
            })
            next(item for item in review_queue["items"] if item["id"] == queue_ref)["relatedFactRefs"].append(candidate["id"])
    return {
        "schemaVersion": "1.0", "artifactKind": "SOURCE_CANDIDATE_ADJUDICATIONS_V1",
        "adjudications": adjudications,
    }


def dump(path: Path, value: dict) -> None:
    path.write_text(yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root, output = args.project_root.resolve(), args.output.resolve()
    graph, paths_document, _names = build_graph()
    candidates = extract_candidates_from_scope(root)
    extracted = {
        "schemaVersion": "1.0", "artifactKind": "EXTRACTED_SOURCE_CANDIDATES_V1",
        "scope": "three declared pilot roots and explicitly enumerated effect-relevant source regions",
        "extractorPolicy": "bounded source ranges; source snippets are re-read and IDs are source-derived",
        "candidates": candidates,
        "statistics": {
            "total": len(candidates),
            "byOperation": {operation: sum(1 for item in candidates if item["operationRef"] == operation) for operation in (A, B, C)},
            "byKind": {kind: sum(1 for item in candidates if item["kind"] == kind) for kind in sorted({item["kind"] for item in candidates})},
        },
    }
    review_queue = build_review_queue(graph)
    adjudications = build_adjudications(candidates, graph, review_queue)
    graph["sourceCensus"] = {
        "candidateRefs": [item["id"] for item in candidates],
        "adjudicationRefs": [item["candidateRef"] for item in adjudications["adjudications"]],
    }
    output.mkdir(parents=True, exist_ok=True)
    dump(output / "extracted-source-facts.yaml", extracted)
    dump(output / "manual-adjudications.yaml", adjudications)
    dump(output / "source-semantic-graph.yaml", graph)
    dump(output / "scenario-paths.yaml", paths_document)
    dump(output / "review-queue.yaml", review_queue)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
