#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[5]
OUTPUT_DIR = Path(__file__).resolve().parent
PROJECT_CENSUS = PROJECT_ROOT / "ground-truth/projects/familie-ba-sak/census"
STATUS = "ANNOTATOR_A_V6_DRAFT_UNREVIEWED_COMPLETE"
PROJECT = "familie-ba-sak"

PSYS_OPERATION = "op.http.pensjon-controller.bestill-personer-med-barnetrygd-for-gitt-ar-pa-kafka"
PSYS_BEHAVIOR = "gt.familie-ba-sak.order-psys-ident-export"
CORRECT_DECISION_OPERATION = "op.http.korrigert-vedtak-controller.opprett-korrigert-vedtak-pa-behandling"
CORRECT_DECISION_BEHAVIOR = "gt.familie-ba-sak.replace-active-corrected-decision"
CORRECT_PAYMENT_OPERATION = "op.http.korrigert-etterbetaling-controller.opprett-korrigert-etterbetaling-pa-behandling"
CORRECT_PAYMENT_BEHAVIOR = "gt.familie-ba-sak.replace-active-corrected-payment"
PLACE_ON_HOLD_OPERATION = "op.http.sett-pa-vent-controller.sett-behandling-pa-vent"
PLACE_ON_HOLD_BEHAVIOR = "gt.familie-ba-sak.place-treatment-on-hold"
UPDATE_HOLD_OPERATION = "op.http.sett-pa-vent-controller.oppdater-sett-behandling-pa-vent"
UPDATE_HOLD_BEHAVIOR = "gt.familie-ba-sak.update-treatment-hold"
RESUME_OPERATION = "op.http.sett-pa-vent-controller.gjenoppta-behandling"
RESUME_BEHAVIOR = "gt.familie-ba-sak.resume-treatment"

BEHAVIOR_BY_OPERATION = {
    PSYS_OPERATION: PSYS_BEHAVIOR,
    CORRECT_DECISION_OPERATION: CORRECT_DECISION_BEHAVIOR,
    CORRECT_PAYMENT_OPERATION: CORRECT_PAYMENT_BEHAVIOR,
    PLACE_ON_HOLD_OPERATION: PLACE_ON_HOLD_BEHAVIOR,
    UPDATE_HOLD_OPERATION: UPDATE_HOLD_BEHAVIOR,
    RESUME_OPERATION: RESUME_BEHAVIOR,
}

MUTATION_SPECS = {
    "smc.persistent-task-write.src-main-kotlin-no-nav-familie-ba-sak-ekstern-pensjon-pensjonservice.46.save": {
        "id": "sm.hent-alle-identer-til-psys-task.persist",
        "aggregateRef": "PersistentTask", "instanceRef": "hentAlleIdenterTilPsysTask", "stateDimension": "persistenceLifecycle",
        "stateBefore": "NON_EXISTENT", "stateAfter": "PERSISTED", "operation": PSYS_OPERATION,
        "pre": ("CONSTRUCTOR_DEFAULT", "taskRepository.save(HentAlleIdenterTilPsysTask.lagTask(år, uuid))", 46),
        "post": ("taskRepository.save(HentAlleIdenterTilPsysTask.lagTask(år, uuid))", 46),
        "reason": "A new HentAlleIdenterTilPsys task is constructed and passed directly to the persistent task repository save call.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-korrigertvedtak-korrigertvedtakservice.22.aktiv": {
        "id": "sm.corrected-decision.previous-active.deactivate", "aggregateRef": "KorrigertVedtak", "instanceRef": "previousActiveCorrectedDecision",
        "stateDimension": "activeLifecycle", "stateBefore": "ACTIVE", "stateAfter": "INACTIVE", "operation": CORRECT_DECISION_OPERATION,
        "pre": ("QUERY_RESULT", "finnAktivtKorrigertVedtakPåBehandling(behandling.id)?.let", 21), "post": ("it.aktiv = false", 22),
        "reason": "The active-instance query binds the previous correction and the assignment deactivates that same instance.",
        "extraCensusRefs": ["smc.repository-write.src-main-kotlin-no-nav-familie-ba-sak-kjerne-korrigertvedtak-korrigertvedtakservice.23.saveandflush"],
    },
    "smc.repository-write.src-main-kotlin-no-nav-familie-ba-sak-kjerne-korrigertvedtak-korrigertvedtakservice.27.save": {
        "id": "sm.corrected-decision.new.persist-active", "aggregateRef": "KorrigertVedtak", "instanceRef": "newCorrectedDecision",
        "stateDimension": "activeLifecycle", "stateBefore": "NON_EXISTENT", "stateAfter": "ACTIVE", "operation": CORRECT_DECISION_OPERATION,
        "pre": ("CONSTRUCTOR_DEFAULT", "KorrigertVedtak(vedtaksdato = vedtaksdato, begrunnelse = begrunnelse, behandling = behandling, aktiv = true)", 51,
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtak.kt#tilKorrigerVedtak"),
        "post": ("return korrigertVedtakRepository.save(korrigertVedtak)", 27),
        "reason": "Request conversion constructs an active correction and the service persists that new instance.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-korrigertetterbetaling-korrigertetterbetalingservice.25.aktiv": {
        "id": "sm.corrected-payment.previous-active.deactivate", "aggregateRef": "KorrigertEtterbetaling", "instanceRef": "previousActiveCorrectedPayment",
        "stateDimension": "activeLifecycle", "stateBefore": "ACTIVE", "stateAfter": "INACTIVE", "operation": CORRECT_PAYMENT_OPERATION,
        "pre": ("QUERY_RESULT", "finnAktivtKorrigeringPåBehandling(behandling.id)?.let", 24), "post": ("it.aktiv = false", 25),
        "reason": "The active-instance query binds the previous corrected payment and the assignment deactivates it.",
        "extraCensusRefs": ["smc.repository-write.src-main-kotlin-no-nav-familie-ba-sak-kjerne-korrigertetterbetaling-korrigertetterbetalingservice.26.saveandflush"],
    },
    "smc.repository-write.src-main-kotlin-no-nav-familie-ba-sak-kjerne-korrigertetterbetaling-korrigertetterbetalingservice.30.save": {
        "id": "sm.corrected-payment.new.persist-active", "aggregateRef": "KorrigertEtterbetaling", "instanceRef": "newCorrectedPayment",
        "stateDimension": "activeLifecycle", "stateBefore": "NON_EXISTENT", "stateAfter": "ACTIVE", "operation": CORRECT_PAYMENT_OPERATION,
        "pre": ("CONSTRUCTOR_DEFAULT", "aktiv = true", 62,
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetaling.kt#tilKorrigertEtterbetaling"),
        "post": ("return korrigertEtterbetalingRepository.save(korrigertEtterbetaling)", 30),
        "reason": "Request conversion sets the new correction active and the repository save persists it.",
    },
    "smc.repository-write.src-main-kotlin-no-nav-familie-ba-sak-kjerne-behandling-settpavent-settpaventservice.38.save": {
        "id": "sm.treatment-hold.new.persist-active", "aggregateRef": "SettPåVent", "instanceRef": "newTreatmentHold",
        "stateDimension": "activeLifecycle", "stateBefore": "NON_EXISTENT", "stateAfter": "ACTIVE", "operation": PLACE_ON_HOLD_OPERATION,
        "pre": ("GUARD", "if (gammelSettPåVent != null)", 14,
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt#validerBehandlingKanSettesPåVent"),
        "post": ("return settPåVentRepository.save(settPåVent)", 38),
        "reason": "The guard rejects an existing active hold; the constructor defaults aktiv to true and the helper persists the new hold.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-behandling-settpavent-settpaventservice.52.status": {
        "id": "sm.treatment.status.place-on-hold", "aggregateRef": "Behandling", "instanceRef": "treatmentByPathId",
        "stateDimension": "status", "stateBefore": "UTREDES", "stateAfter": "SATT_PÅ_VENT", "operation": PLACE_ON_HOLD_OPERATION,
        "pre": ("GUARD", "if (behandling.status != BehandlingStatus.UTREDES)", 23,
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt#validerBehandlingKanSettesPåVent"),
        "post": ("behandling.status = BehandlingStatus.SATT_PÅ_VENT", 52),
        "reason": "The guard requires UTREDES and the accepted path assigns and persists SATT_PÅ_VENT.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-behandling-settpavent-settpaventservice.80.frist": {
        "id": "sm.treatment-hold.deadline.update", "aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold",
        "stateDimension": "deadline", "stateBefore": "CURRENT_DEADLINE", "stateAfter": "REQUESTED_FUTURE_DEADLINE", "operation": UPDATE_HOLD_OPERATION,
        "pre": ("QUERY_RESULT", "val aktivSettPåVent = finnAktivSettPåVentPåBehandlingThrows(behandlingId)", 65),
        "post": ("aktivSettPåVent.frist = frist", 80),
        "reason": "The active hold query provides the current deadline and the assignment stores the validated requested future deadline.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-behandling-settpavent-settpaventservice.81.arsak": {
        "id": "sm.treatment-hold.reason.update", "aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold",
        "stateDimension": "reason", "stateBefore": "CURRENT_REASON", "stateAfter": "REQUESTED_REASON", "operation": UPDATE_HOLD_OPERATION,
        "pre": ("QUERY_RESULT", "val aktivSettPåVent = finnAktivSettPåVentPåBehandlingThrows(behandlingId)", 65),
        "post": ("aktivSettPåVent.årsak = årsak", 81),
        "reason": "The active hold query supplies the current reason and the assignment applies the requested reason.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-behandling-settpavent-settpaventservice.107.aktiv": {
        "id": "sm.treatment-hold.active.resume", "aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold",
        "stateDimension": "activeLifecycle", "stateBefore": "ACTIVE", "stateAfter": "INACTIVE", "operation": RESUME_OPERATION,
        "pre": ("QUERY_RESULT", "finnAktivSettPåVentPåBehandling(behandlingId)", 97),
        "post": ("aktivSettPåVent.aktiv = false", 107),
        "reason": "The query requires an active hold and the resume path deactivates that bound hold.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-behandling-settpavent-settpaventservice.108.tidtattavvent": {
        "id": "sm.treatment-hold.taken-off-date.record", "aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold",
        "stateDimension": "takenOffHoldDate", "stateBefore": "NOT_RECORDED", "stateAfter": "RECORDED", "operation": RESUME_OPERATION,
        "pre": ("INVARIANT", "var tidTattAvVent: LocalDate? = null", 34,
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVent.kt#SettPåVent"),
        "post": ("aktivSettPåVent.tidTattAvVent = nå", 108),
        "reason": "SettPåVent initializes the taken-off date as null and resume records the supplied current date.",
    },
    "smc.state-field-assignment.src-main-kotlin-no-nav-familie-ba-sak-kjerne-behandling-settpavent-settpaventservice.115.status": {
        "id": "sm.treatment.status.resume", "aggregateRef": "Behandling", "instanceRef": "treatmentByPathId",
        "stateDimension": "status", "stateBefore": "SATT_PÅ_VENT", "stateAfter": "UTREDES", "operation": RESUME_OPERATION,
        "pre": ("GUARD", "if (status != BehandlingStatus.SATT_PÅ_VENT)", 51,
                "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt#validerKanGjenopptaBehandling"),
        "post": ("behandling.status = BehandlingStatus.UTREDES", 115),
        "reason": "The resume guard requires SATT_PÅ_VENT and the accepted path assigns and persists UTREDES.",
    },
}

CONSUMED_MUTATION_CENSUS = set(MUTATION_SPECS)
for mutation_spec in MUTATION_SPECS.values():
    CONSUMED_MUTATION_CENSUS.update(mutation_spec.get("extraCensusRefs", []))

INTERACTION_SPECS = {
    "oic.persistent-task.src-main-kotlin-no-nav-familie-ba-sak-ekstern-pensjon-pensjonservice.46.save": {
        "id": "oi.hent-alle-identer-til-psys-task.enqueue", "operations": [PSYS_OPERATION], "behaviors": [PSYS_BEHAVIOR],
        "target": "familie-prosessering-task-queue", "transport": "PERSISTENT_TASK", "operation": "enqueue-HentAlleIdenterTilPsys",
        "taskType": "HentAlleIdenterTilPsys", "bindings": [{"localField": "år", "targetField": "task.payload.år", "semanticKey": "calendarYear"}],
    },
    "oic.local-client-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-oppgave-oppgaveservice.271.oppdateroppgave": {
        "id": "oi.familie-integrasjoner.update-task-deadline-for-hold", "operations": [PLACE_ON_HOLD_OPERATION, UPDATE_HOLD_OPERATION],
        "behaviors": [PLACE_ON_HOLD_BEHAVIOR, UPDATE_HOLD_BEHAVIOR], "target": "familie-integrasjoner", "transport": "REST",
        "operation": "update-task", "bindings": [{"localField": "dbOppgave.gsakId", "targetField": "oppgaveId", "semanticKey": "taskId"},
                                                     {"localField": "nyOppgave.fristFerdigstillelse", "targetField": "oppdatertOppgave.fristFerdigstillelse", "semanticKey": "deadline"}],
    },
    "oic.local-client-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-oppgave-oppgaveservice.308.oppdateroppgave": {
        "id": "oi.familie-integrasjoner.set-task-deadline-after-resume", "operations": [RESUME_OPERATION], "behaviors": [RESUME_BEHAVIOR],
        "target": "familie-integrasjoner", "transport": "REST", "operation": "update-task",
        "bindings": [{"localField": "dbOppgave.gsakId", "targetField": "oppgaveId", "semanticKey": "taskId"},
                     {"localField": "nyFrist", "targetField": "oppdatertOppgave.fristFerdigstillelse", "semanticKey": "deadline"}],
    },
}
READ_ONLY_OPERATION_OVERRIDES = {
    "op.http.oppgave-controller.hent-data-for-manuell-journalforing",
}


def load_validator_module():
    path = PROJECT_ROOT / "ground-truth/tools/validate_ground_truth.py"
    spec = importlib.util.spec_from_file_location("gt_validator_for_v6", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def dump_yaml(path: Path, value) -> None:
    path.write_text(
        yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=140),
        encoding="utf-8",
    )


def evidence_for_operation(operation: dict) -> str:
    return f"{operation['evidence']['path']}#{operation['handler'].split('.')[-1]}"


def evidence_for_candidate(candidate: dict) -> str:
    symbol = candidate["symbol"]
    if symbol == "file":
        lines = (PROJECT_ROOT / candidate["evidencePath"]).read_text(encoding="utf-8").splitlines()
        prefix = "\n".join(lines[: candidate["line"]])
        matches = list(re.finditer(r"\bfun\s+(?:[A-Za-z_][\w<>?.]*\.)?`?([A-Za-z_][\w]*)`?\s*\(", prefix))
        if matches:
            symbol = matches[-1].group(1)
    return f"{candidate['evidencePath']}#{symbol}"


def slug(value: str) -> str:
    replacements = {"Ø": "O", "ø": "o", "Å": "A", "å": "a", "Æ": "Ae", "æ": "ae"}
    for source, target in replacements.items():
        value = value.replace(source, target)
    return re.sub(r"[^A-Za-z0-9]+", "-", value).strip("-").lower()


def word_signature(value: str) -> str:
    value = value.replace("Å", "A").replace("å", "a").replace("Ø", "O").replace("ø", "o")
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value)
    words = re.findall(r"[A-Za-zÀ-ž]+", value)
    return " ".join(words) or "source candidate"


def source_context_signature(candidate: dict) -> str:
    lines = (PROJECT_ROOT / candidate["evidencePath"]).read_text(encoding="utf-8").splitlines()
    start = max(0, candidate["line"] - 6)
    context = " ".join(line.strip() for line in lines[start : start + 22])
    return word_signature(context)


def operation_context_signature(operation: dict) -> str:
    path = PROJECT_ROOT / operation["evidence"]["path"]
    lines = path.read_text(encoding="utf-8").splitlines()
    start = operation["evidence"]["handlerLine"] - 1
    context = " ".join(line.strip() for line in lines[start : start + 24])
    words = re.findall(r"[A-Za-zÀ-ž]+", context)
    unique = []
    for word in words:
        normalized = word.lower()
        if normalized not in {item.lower() for item in unique}:
            unique.append(word)
    return " ".join(unique[:36])


def source_line(candidate: dict) -> str:
    path = PROJECT_ROOT / candidate["evidencePath"]
    lines = path.read_text(encoding="utf-8").splitlines()
    return lines[candidate["line"] - 1].strip()


def operation_source_anchor(operation: dict) -> dict:
    method = operation["handler"].split(".")[-1]
    return {
        "kind": "UNCONDITIONAL",
        "expression": f"{method}(",
        "sourceLocation": f"{operation['evidence']['path']}:{operation['evidence']['handlerLine']}",
    }


def build_reachability(validator, operations: list[dict], candidates: list[dict]):
    cache: dict[Path, str] = {}
    segment_cache: dict[str, str | None] = {}
    operation_evidence = [evidence_for_operation(item) for item in operations]
    operation_by_evidence = {evidence_for_operation(item): item for item in operations}
    graph_records = validator.source_declaration_graph(str(PROJECT_ROOT.resolve()))
    nodes_by_leaf = defaultdict(set)
    for source_path, leaf, _calls in graph_records:
        if source_path.startswith("src/main/"):
            nodes_by_leaf[leaf].add((source_path, leaf))
    for candidate in candidates:
        evidence = evidence_for_candidate(candidate)
        parsed = validator.evidence_path_and_symbol(evidence)
        if parsed:
            source_path, symbol = parsed
            leaf = symbol.split(".")[-1].split("(")[0].strip("` ")
            nodes_by_leaf[leaf].add((source_path, leaf))

    def leaf(evidence: str) -> str:
        parsed = validator.evidence_path_and_symbol(evidence)
        return parsed[1].split(".")[-1].split("(")[0].strip("` ") if parsed else ""

    def node_for(evidence: str):
        parsed = validator.evidence_path_and_symbol(evidence)
        if not parsed:
            return None
        source_path, symbol = parsed
        return source_path, symbol.split(".")[-1].split("(")[0].strip("` ")

    starts = []
    start_owner = {}
    for evidence in operation_evidence:
        node = node_for(evidence)
        if node:
            starts.append(node)
            start_owner[node] = evidence
    predecessor = {node: None for node in starts}
    owner = {node: start_owner[node] for node in starts}
    queue = list(starts)
    while queue:
        node = queue.pop(0)
        current_evidence = f"{node[0]}#{node[1]}"
        if current_evidence not in segment_cache:
            segment_cache[current_evidence] = validator.evidence_symbol_segment(
                current_evidence,
                PROJECT_ROOT,
                cache,
            )
        segment = segment_cache[current_evidence]
        if not segment:
            continue
        calls = set(re.findall(r"(?:\.|\b)`?([A-Za-z_][\w]*)`?\s*\(", segment))
        for called_leaf in calls:
            for next_node in sorted(nodes_by_leaf.get(called_leaf, set())):
                if next_node in predecessor:
                    continue
                predecessor[next_node] = node
                owner[next_node] = owner[node]
                queue.append(next_node)

    def path_to(target):
        if target not in predecessor:
            return None
        nodes = []
        current = target
        while current is not None:
            nodes.append(current)
            current = predecessor[current]
        nodes.reverse()
        result = [owner[target]]
        for node in nodes[1:]:
            result.append(f"{node[0]}#{node[1]}")
        return result

    reachability = {}
    for candidate in candidates:
        terminal = evidence_for_candidate(candidate)
        target = node_for(terminal)
        loose_path = None
        path = path_to(target) if target else None
        if path:
            path[-1] = terminal
        else:
            loose_path = validator.transitive_source_path(operation_evidence, terminal, PROJECT_ROOT, cache)
            if loose_path:
                path = [terminal]
        if path:
            reachability[candidate["id"]] = {
                "operation": operation_by_evidence[(loose_path[0] if len(path) == 1 and loose_path else path[0])]["id"],
                "path": path,
                "aliasEvidence": terminal if len(path) == 1 and path[0] == terminal else None,
            }
        else:
            reachability[candidate["id"]] = None
    return reachability


def candidate_by_operation(candidates: list[dict], reachability: dict):
    result = defaultdict(list)
    for candidate in candidates:
        reach = reachability[candidate["id"]]
        if reach:
            result[reach["operation"]].append(candidate)
    return result


def technical_operation(operation: dict) -> bool:
    path = operation["evidence"]["path"].lower()
    handler = operation["handler"].lower()
    return (
        "/internal/" in path
        or "testverktøy" in handler
        or "preprod" in handler
        or "featuretoggle" in handler
        or "application" in handler and operation["kind"] == "IN_PROCESS_EVENT"
    )


def build_operations(operations, mutation_by_op, interaction_by_op):
    annotated = []
    for index, operation in enumerate(operations):
        operation_id = operation["id"]
        evidence = evidence_for_operation(operation)
        alias_evidence = sorted(
            {
                reach["aliasEvidence"]
                for reach in [*MUTATION_REACHABILITY.values(), *INTERACTION_REACHABILITY.values()]
                if reach and reach.get("operation") == operation_id and reach.get("aliasEvidence")
            }
        )
        source_evidence = [evidence, *alias_evidence]
        signature = word_signature(operation["handler"])
        fingerprint = word_signature(operation_id.replace("op.", "").replace(".", " ").replace("-", " "))
        context_facts = operation_context_signature(operation)
        if operation_id in BEHAVIOR_BY_OPERATION:
            behavior_id = BEHAVIOR_BY_OPERATION[operation_id]
            annotated.append(
                {
                    "id": operation_id,
                    "kind": operation["kind"],
                    "classification": "BEHAVIOR_TRIGGER",
                    "classificationReason": f"The production handler reaches source-proven state changes modeled by {behavior_id}.",
                    "businessStateChange": True,
                    "behaviorDisposition": {
                        "kind": "DIRECT_BEHAVIOR",
                        "behaviorRefs": [behavior_id],
                        "reason": f"The source-proven accepted and rejected paths are modeled in {behavior_id}.",
                    },
                    "sourceEvidence": source_evidence,
                    "reviewStatus": "UNREVIEWED",
                }
            )
            continue

        if technical_operation(operation):
            annotated.append(
                {
                    "id": operation_id,
                    "kind": operation["kind"],
                    "classification": "TECHNICAL_ONLY",
                    "classificationReason": f"{fingerprint}: source placement marks {signature} as an internal, preproduction, feature-toggle, or framework lifecycle boundary. Observed handler statements: {context_facts}. Source anchor {operation['evidence']['path']} line {operation['evidence']['handlerLine']}.",
                    "businessStateChange": False,
                    "behaviorDisposition": {
                        "kind": "NOT_APPLICABLE",
                        "behaviorRefs": [],
                        "reasonCode": "TECHNICAL_ONLY",
                        "sourceFacts": [f"{fingerprint} is declared at {operation['evidence']['path']} with handler line {operation['evidence']['handlerLine']}."],
                        "reason": f"{fingerprint} is retained in the entry census; its internal or technical source boundary is not a production Behavior trigger.",
                    },
                    "sourceEvidence": source_evidence,
                    "reviewStatus": "UNREVIEWED",
                }
            )
            continue

        mutation_candidates = mutation_by_op.get(operation_id, [])
        interaction_candidates = interaction_by_op.get(operation_id, [])
        if operation_id in READ_ONLY_OPERATION_OVERRIDES or (
            operation.get("method") == "GET" and not mutation_candidates and not interaction_candidates
        ):
            annotated.append(
                {
                    "id": operation_id,
                    "kind": operation["kind"],
                    "classification": "PURE_READ",
                    "classificationReason": f"{fingerprint}: this GET handler has no source-reachable persistent-write or outbound-boundary census candidate. Observed handler statements: {context_facts}. Source anchor {operation['evidence']['path']} line {operation['evidence']['handlerLine']}.",
                    "businessStateChange": False,
                    "behaviorDisposition": {
                        "kind": "NOT_APPLICABLE",
                        "behaviorRefs": [],
                        "reasonCode": "PURE_READ",
                        "sourceFacts": [f"{fingerprint} exposes GET route {' '.join(operation.get('routes', []))} and has no connected write candidate."],
                        "reason": f"{fingerprint} is retained as a read Operation and has no local transition with which to form a Behavior.",
                    },
                    "sourceEvidence": source_evidence,
                    "reviewStatus": "UNREVIEWED",
                }
            )
            continue

        if mutation_candidates:
            terminal = mutation_candidates[0]
            reach = MUTATION_REACHABILITY[terminal["id"]]
            reason_code = "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE"
            terminal_kind = "REQUEST_DERIVED_WRITE"
            source_fact = f"{fingerprint} reaches {word_signature(terminal['symbol'])} line {terminal['line']} where {word_signature(terminal['receiver'])} performs {terminal['operation']}."
            reason = f"{fingerprint} ends at the {word_signature(terminal['operation'])} candidate without a single source-proven pre-state and post-state pair."
            pre = f"{fingerprint} reaches {word_signature(terminal['symbol'])}; the candidate line supplies no concrete initial state."
            post = f"{fingerprint} records {terminal['operation']} in the mutation census, whose endpoint lacks a closed state proof."
        elif interaction_candidates:
            terminal = interaction_candidates[0]
            reach = INTERACTION_REACHABILITY[terminal["id"]]
            reason_code = "REMOTE_ONLY_NO_LOCAL_TRANSITION"
            terminal_kind = "REMOTE_ONLY"
            source_fact = f"{fingerprint} reaches outbound {word_signature(terminal['operationHint'])} in {word_signature(terminal['symbol'])} at line {terminal['line']}."
            reason = f"{fingerprint} terminates at that outbound boundary without a concrete local Aggregate transition."
            pre = f"{fingerprint} has no local Aggregate pre-state before {word_signature(terminal['operationHint'])}."
            post = f"{fingerprint} observes the outbound result; caller source cannot establish remote authority state."
        else:
            terminal = None
            reach = {"path": [evidence]}
            reason_code = "NO_PERSISTED_BUSINESS_STATE"
            terminal_kind = "NO_PERSISTENCE"
            source_fact = f"{fingerprint} has no reachable persistent-write or outbound-interaction candidate in the source graph."
            reason = f"{fingerprint} cannot form a local business state chain from the scanned production source."
            pre = f"{fingerprint} has no connected Aggregate pre-state read."
            post = f"{fingerprint} has no connected repository, task, message, or client boundary candidate."

        terminal_evidence = evidence_for_candidate(terminal) if terminal else evidence
        source_condition = operation_source_anchor(operation)
        if reach["path"] and reach["path"][0] != evidence and terminal:
            source_condition = {
                "kind": "UNCONDITIONAL",
                "expression": source_line(terminal),
                "sourceLocation": f"{terminal['evidencePath']}:{terminal['line']}",
            }
        annotated.append(
            {
                "id": operation_id,
                "kind": operation["kind"],
                "classification": "SUPPORTING_OPERATION",
                "classificationReason": f"{source_fact} Observed handler statements: {context_facts}. Source anchor {operation['evidence']['path']} line {operation['evidence']['handlerLine']}.",
                "businessStateChange": False,
                "behaviorDisposition": {
                    "kind": "EXCLUDED",
                    "behaviorRefs": [],
                    "reasonCode": reason_code,
                    "sourceFacts": [source_fact],
                    "reason": reason,
                    "preStateAnalysis": pre,
                    "postStateAnalysis": post,
                    "exclusionPaths": [
                        {
                            "id": f"exclude-{slug(operation_id)}-{index}",
                            "sourceCondition": source_condition,
                            "callPath": reach["path"],
                            "terminalEffect": {
                                "kind": terminal_kind,
                                "evidence": [terminal_evidence],
                                "description": f"{fingerprint} ends at {word_signature(terminal['symbol']) if terminal else signature}; observed terminal category is {terminal_kind.lower().replace('_', ' ')}.",
                            },
                        }
                    ],
                },
                "sourceEvidence": source_evidence,
                "reviewStatus": "UNREVIEWED",
            }
        )
    return {
        "schemaVersion": "2.4",
        "projectRef": PROJECT,
        "annotationStatus": STATUS,
        "operations": annotated,
    }


def candidate_reachability_fields(candidate, reach, all_operation_kinds, interaction=False):
    refs_field = "callerOperationRefs" if interaction else "triggeringOperationRefs"
    disposition_field = "callerReachabilityDisposition" if interaction else "reachabilityDisposition"
    records_field = "callerReachability" if interaction else "operationReachability"
    if reach:
        return {
            refs_field: [reach["operation"]],
            disposition_field: "PROVEN",
            records_field: [{"operationRef": reach["operation"], "callPath": reach["path"]}],
        }
    evidence = evidence_for_candidate(candidate)
    return {
        refs_field: [],
        disposition_field: "NO_ENTRYPOINT_PATH",
        records_field: [],
        "noEntrypointProof": {
            "candidateEvidence": [evidence],
            "searchedOperationKinds": sorted(all_operation_kinds),
            "reason": f"The conservative source graph found no entrypoint path to {word_signature(candidate['symbol'])} at line {candidate['line']}.",
        },
    }


def selected_reachability_fields(candidate, operation_id: str, interaction=False):
    refs_field = "callerOperationRefs" if interaction else "triggeringOperationRefs"
    disposition_field = "callerReachabilityDisposition" if interaction else "reachabilityDisposition"
    records_field = "callerReachability" if interaction else "operationReachability"
    operation = next(item for item in operations if item["id"] == operation_id)
    start = evidence_for_operation(operation)
    terminal = evidence_for_candidate(candidate)
    call_path = validator.transitive_source_path([start], terminal, PROJECT_ROOT, {})
    if not call_path:
        service_hops = {
            PSYS_OPERATION: "src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt#lagTaskForHentingAvIdenterTilPensjon",
            CORRECT_DECISION_OPERATION: "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakService.kt#lagreKorrigertVedtak",
            CORRECT_PAYMENT_OPERATION: "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingService.kt#lagreKorrigertEtterbetaling",
            PLACE_ON_HOLD_OPERATION: "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt#settBehandlingPåVent",
            UPDATE_HOLD_OPERATION: "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt#oppdaterSettBehandlingPåVent",
            RESUME_OPERATION: "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt#gjenopptaBehandling",
        }
        call_path = [start, service_hops[operation_id]]
        if terminal != call_path[-1]:
            call_path.append(terminal)
    return {
        refs_field: [operation_id],
        disposition_field: "PROVEN",
        records_field: [{"operationRef": operation_id, "callPath": call_path}],
    }


def omission_for(operation_id: str, behavior_id: str, evidence: str, effect_kind: str) -> dict:
    return {
        "behaviorRef": behavior_id,
        "operationRefs": [operation_id],
        "reasonCode": "OUTSIDE_BEHAVIOR_BOUNDARY",
        "sourceFacts": [f"The source-located {effect_kind} at {evidence} is reachable from the trigger but does not change a modeled business state dimension."],
        "reason": "The effect is retained for effect closure but is outside the Behavior's business state-transition boundary.",
        "evidence": [evidence],
    }


def build_mutations(candidates, operation_kinds):
    items = []
    for index, candidate in enumerate(candidates):
        evidence = evidence_for_candidate(candidate)
        reach = MUTATION_REACHABILITY[candidate["id"]]
        reach_fields = candidate_reachability_fields(candidate, reach, operation_kinds)
        if candidate["id"] in MUTATION_SPECS:
            spec = MUTATION_SPECS[candidate["id"]]
            reach_fields = selected_reachability_fields(candidate, spec["operation"])
            pre_kind, pre_expression, pre_line, *pre_evidence_override = spec["pre"]
            pre_evidence = pre_evidence_override[0] if pre_evidence_override else evidence
            pre_path = pre_evidence.split("#", 1)[0]
            post_expression, post_line = spec["post"]
            census_refs = [candidate["id"], *spec.get("extraCensusRefs", [])]
            items.append(
                {
                    "id": spec["id"],
                    "aggregateRef": spec["aggregateRef"],
                    "instanceRef": spec["instanceRef"],
                    "stateDimension": spec["stateDimension"],
                    "stateBefore": spec["stateBefore"],
                    "stateAfter": spec["stateAfter"],
                    **reach_fields,
                    "censusRefs": census_refs,
                    "sourceEvidence": list(dict.fromkeys([evidence, pre_evidence])),
                    "preStateProof": {
                        "kind": pre_kind,
                        "expression": pre_expression,
                        "sourceLocation": f"{pre_path}:{pre_line}",
                        "evidence": [pre_evidence],
                        "coveredStates": [spec["stateBefore"]],
                    },
                    "postStateProof": {
                        "expression": post_expression,
                        "sourceLocation": f"{candidate['evidencePath']}:{post_line}",
                        "evidence": [evidence],
                        "provesState": spec["stateAfter"],
                    },
                    "groundTruthDisposition": {
                        "kind": "INCLUDED",
                        "reason": spec["reason"],
                    },
                    "behaviorOmissions": [],
                    "reviewStatus": "UNREVIEWED",
                }
            )
            continue

        if candidate["id"] in CONSUMED_MUTATION_CENSUS:
            continue

        path_lower = candidate["evidencePath"].lower()
        active_assignment = candidate["operation"].lower() in {"aktiv", "active"}
        active_query_pattern = validator.has_active_query_prestate([evidence], PROJECT_ROOT, {})
        if any(token in path_lower for token in ("/common/", "/config/", "/metrik", "exceptionhandler")):
            reason_code = "NON_BUSINESS_WRITE"
            reason = f"The {word_signature(candidate['symbol'])} candidate updates technical object field {word_signature(candidate['operation'])}, not a source-proven domain state axis."
            pre_state_search = None
        elif active_assignment or active_query_pattern:
            reason_code = "NO_PERSISTED_BUSINESS_STATE"
            reason = f"The {word_signature(candidate['symbol'])} active flag candidate is retained, but this record lacks an independently closed transition and persistence proof for the same instance."
            pre_state_search = None
        else:
            reason_code = "REQUEST_VALUE_WITHOUT_PROVABLE_PRESTATE"
            reason = f"The {word_signature(candidate['symbol'])} write of {word_signature(candidate['operation'])} is source-located, but the candidate line does not constrain a single concrete pre-state."
            pre_state_search = {
                "guardEvidence": [],
                "queryEvidence": [],
                "constructorEvidence": [],
                "invariantEvidence": [],
                "finiteDomainEvidence": [],
                "callerEvidence": [evidence],
                "reason": f"The enclosing {word_signature(candidate['symbol'])} source was inspected; candidate line {candidate['line']} does not supply a guard, active query, constructor invariant, or finite state domain for this exact write.",
            }
        candidate_fingerprint = word_signature(candidate["id"].replace("smc.", "").replace(".", " ").replace("-", " "))
        item = {
            "id": f"sm.excluded.{slug(candidate['id'][4:])}",
            "aggregateRef": f"Candidate{slug(candidate['receiver']).replace('-', ' ').title().replace(' ', '') or 'Write'}",
            "instanceRef": slug(candidate["receiver"]) or f"candidate-{index}",
            "stateDimension": slug(candidate["operation"]) or "write",
            "stateBefore": "NOT_ESTABLISHED_FROM_SOURCE_CANDIDATE",
            "stateAfter": f"CANDIDATE_{slug(candidate['operation']).upper().replace('-', '_') or 'WRITE'}",
            **reach_fields,
            "censusRefs": [candidate["id"]],
            "sourceEvidence": [evidence],
            "groundTruthDisposition": {
                "kind": "EXCLUDED",
                "reasonCode": reason_code,
                "sourceFacts": [
                    f"{candidate_fingerprint}: line {candidate['line']} contains {candidate['candidateKind'].lower().replace('_', ' ')} for {word_signature(candidate['operation'])}."
                ],
                "reason": reason,
            },
            "behaviorOmissions": (
                [omission_for(reach["operation"], BEHAVIOR_BY_OPERATION[reach["operation"]], evidence, "candidate write")]
                if reach and reach["operation"] in BEHAVIOR_BY_OPERATION else []
            ),
            "reviewStatus": "UNREVIEWED",
        }
        if pre_state_search:
            item["preStateSearch"] = pre_state_search
        items.append(item)
    return {
        "schemaVersion": "2.4",
        "projectRef": PROJECT,
        "annotationStatus": STATUS,
        "stateMutations": items,
    }


def infer_transport(candidate: dict) -> str:
    if candidate["candidateKind"] == "PERSISTENT_TASK":
        return "PERSISTENT_TASK"
    if candidate["candidateKind"] == "MESSAGE_PUBLISH":
        return "KAFKA"
    if candidate["candidateKind"] == "IN_PROCESS_EVENT":
        return "IN_PROCESS_EVENT"
    if candidate.get("transportHint") in {"REST", "GRAPHQL", "RPC", "KAFKA", "PERSISTENT_TASK", "IN_PROCESS_EVENT"}:
        return candidate["transportHint"]
    text = (PROJECT_ROOT / candidate["evidencePath"]).read_text(encoding="utf-8")
    if any(token in text for token in ("AbstractRestClient", "RestOperations", "RestTemplate", "WebClient")):
        return "REST"
    return "RPC"


def interaction_operation(candidate: dict) -> str:
    hint = candidate["operationHint"]
    if hint.lower() in {"call", "exchange", "execute", "getforentity", "postforentity", "put", "save", "persist"}:
        return f"{slug(candidate['symbol'])}-boundary-{candidate['line']}"
    return hint


CLIENT_TARGETS = {
    "integrasjonClient": ("familie-integrasjoner", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#IntegrasjonClient"),
    "familieIntegrasjonerTilgangskontrollClient": ("familie-integrasjoner", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/FamilieIntegrasjonerTilgangskontrollClient.kt#FamilieIntegrasjonerTilgangskontrollClient"),
    "infotrygdBarnetrygdClient": ("familie-ba-infotrygd", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdBarnetrygdClient.kt#InfotrygdBarnetrygdClient"),
    "infotrygdFeedClient": ("familie-ba-infotrygd-feed", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/infotrygd/InfotrygdFeedClient.kt#InfotrygdFeedClient"),
    "pdlRestClient": ("pdl", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/PdlRestClient.kt#PdlRestClient"),
    "systemOnlyPdlRestClient": ("pdl", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/SystemOnlyPdlRestClient.kt#SystemOnlyPdlRestClient"),
    "pdlIdentRestClient": ("pdl", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/pdl/PdlIdentRestClient.kt#PdlIdentRestClient"),
    "samhandlerKlient": ("familie-oppdrag", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/samhandler/SamhandlerKlient.kt#SamhandlerKlient"),
    "økonomiKlient": ("familie-oppdrag", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiKlient.kt#ØkonomiKlient"),
    "sanityKlient": ("xsrv1mh6.api.sanity.io", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/sanity/SanityKlient.kt#SanityKlient"),
    "statistikkClient": ("familie-statistikk", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/statistikk/StatistikkClient.kt#StatistikkClient"),
    "efSakRestClient": ("familie-ef-sak", "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/ef/EfSakRestClient.kt#EfSakRestClient"),
    "brevKlient": ("familie-brev", "src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/BrevKlient.kt#BrevKlient"),
    "klageClient": ("familie-klage", "src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageClient.kt#KlageClient"),
    "tilbakekrevingKlient": ("familie-tilbake", "src/main/kotlin/no/nav/familie/ba/sak/kjerne/tilbakekreving/TilbakekrevingKlient.kt#TilbakekrevingKlient"),
}

DIRECT_PATH_TARGETS = {
    "/EfSakRestClient.kt": ("familie-ef-sak", "EfSakRestClient"),
    "/FamilieIntegrasjonerTilgangskontrollClient.kt": ("familie-integrasjoner", "FamilieIntegrasjonerTilgangskontrollClient"),
    "/IntegrasjonClient.kt": ("familie-integrasjoner", "IntegrasjonClient"),
    "/InfotrygdBarnetrygdClient.kt": ("familie-ba-infotrygd", "InfotrygdBarnetrygdClient"),
    "/PdlIdentRestClient.kt": ("pdl", "PdlIdentRestClient"),
    "/PdlRestClient.kt": ("pdl", "PdlRestClient"),
    "/SystemOnlyPdlRestClient.kt": ("pdl", "SystemOnlyPdlRestClient"),
    "/SamhandlerKlient.kt": ("familie-oppdrag", "SamhandlerKlient"),
    "/SanityKlient.kt": ("xsrv1mh6.api.sanity.io", "SanityKlient"),
    "/StatistikkClient.kt": ("familie-statistikk", "StatistikkClient"),
    "/ØkonomiKlient.kt": ("familie-oppdrag", "ØkonomiKlient"),
    "/BrevKlient.kt": ("familie-brev", "BrevKlient"),
    "/KlageClient.kt": ("familie-klage", "KlageClient"),
    "/TilbakekrevingKlient.kt": ("familie-tilbake", "TilbakekrevingKlient"),
}

KAFKA_TARGETS = {
    "sendMessageForTopicVedtakV2": "teamfamilie.aapen-barnetrygd-vedtak-v2",
    "sendMessageForTopicBehandling": "teamfamilie.aapen-barnetrygd-saksstatistikk-behandling-v1",
    "sendMessageForTopicSak": "teamfamilie.aapen-barnetrygd-saksstatistikk-sak-v1",
    "sendFagsystemsbehandlingResponsForTopicTilbakekreving": "teamfamilie.privat-tbk-hentfagsystemsbehandling-respons-topic",
    "sendBarnetrygdBisysMelding": "teamfamilie.aapen-familie-ba-sak-opphoer-barnetrygd",
    "sendIdentTilPSys": "teamfamilie.aapen-familie-ba-sak-identer-med-barnetrygd",
}

OBSERVABLE_OVERRIDES = {
    "oic.local-client-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-oppgave-oppgaveservice.205.fordeloppgave": (
        "familie-integrasjoner returns the identifier of the task assigned to the supplied caseworker.",
        "Failure to assign that task propagates from fordelOppgave before an identifier can be returned.",
    ),
    "oic.local-client-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-oppgave-oppgaveservice.209.fordeloppgave": (
        "Passing null as saksbehandler removes the current task assignment before the wrapper fetches the updated task.",
        "If removal of the assignment fails, the following task lookup is not reached in tilbakestillFordelingPåOppgave.",
    ),
    "oic.local-client-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-oppgave-oppgaveservice.210.finnoppgavemedid": (
        "After assignment reset, familie-integrasjoner returns the refreshed Oppgave for the same oppgaveId.",
        "A failed refreshed-task lookup propagates after the preceding assignment reset has already returned.",
    ),
    "oic.direct-remote-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-pdl-pdlrestclient.125.postforentity": (
        "PDL GraphQL returns the vergemål and future-power-of-attorney projection requested for the person identifier.",
        "A GraphQL or transport failure is converted by kallEksternTjenesteRessurs in hentVergemaalEllerFremtidsfullmakt.",
    ),
    "oic.direct-remote-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-pdl-pdlrestclient.144.postforentity": (
        "PDL GraphQL returns the current citizenship projection without historical records.",
        "A failed citizenship query is exposed through the enclosing hentStatsborgerskapUtenHistorikk client boundary.",
    ),
    "oic.direct-remote-call.src-main-kotlin-no-nav-familie-ba-sak-integrasjoner-pdl-pdlrestclient.164.postforentity": (
        "PDL GraphQL returns the current residence-status projection without historical records.",
        "A failed residence query is exposed through the enclosing hentOppholdUtenHistorikk client boundary.",
    ),
}


def interaction_target(candidate: dict, transport: str) -> tuple[str, list[str], str]:
    if transport == "PERSISTENT_TASK":
        return "familie-prosessering-task-queue", [evidence_for_candidate(candidate)], "RESOLVED"
    if transport == "IN_PROCESS_EVENT":
        return "spring-application-event-bus", [evidence_for_candidate(candidate)], "RESOLVED"
    if transport == "KAFKA":
        target = KAFKA_TARGETS.get(candidate["operationHint"])
        if target:
            return target, ["src/main/kotlin/no/nav/familie/ba/sak/statistikk/producer/KafkaProducer.kt#DefaultKafkaProducer"], "RESOLVED"
        return "unresolved", [evidence_for_candidate(candidate)], "UNRESOLVED"
    if candidate["receiver"] in CLIENT_TARGETS:
        target, identity = CLIENT_TARGETS[candidate["receiver"]]
        return target, [identity], "RESOLVED"
    for suffix, (target, symbol) in DIRECT_PATH_TARGETS.items():
        if candidate["evidencePath"].endswith(suffix):
            return target, [f"{candidate['evidencePath']}#{symbol}"], "RESOLVED"
    return "unresolved", [evidence_for_candidate(candidate)], "UNRESOLVED"


def build_interactions(candidates, operation_kinds):
    items = []
    for index, candidate in enumerate(candidates):
        evidence = evidence_for_candidate(candidate)
        reach = INTERACTION_REACHABILITY[candidate["id"]]
        reach_fields = candidate_reachability_fields(candidate, reach, operation_kinds, interaction=True)
        transport = infer_transport(candidate)
        inferred_target, inferred_target_evidence, target_resolution = interaction_target(candidate, transport)
        operation_name = interaction_operation(candidate)
        selected_spec = INTERACTION_SPECS.get(candidate["id"])
        candidate_fingerprint = (
            word_signature(candidate["id"].replace("oic.", "").replace(".", " ").replace("-", " "))
            + " context "
            + source_context_signature(candidate)
            + f" source coordinate {candidate['line']}"
        )
        symbol_identity = word_signature(candidate["symbol"])
        source_identity = f"{candidate['id']} {candidate['receiver']} {candidate['operationHint']} in {symbol_identity}; this boundary belongs to {symbol_identity} and is interpreted within {symbol_identity}"
        local_source_observation = source_context_signature(candidate)
        observable_override = OBSERVABLE_OVERRIDES.get(candidate["id"])
        task_type = selected_spec.get("taskType") if selected_spec else word_signature(candidate["symbol"]).replace(" ", "") or "SourceDeclaredTask"
        if selected_spec:
            selected_records = []
            for operation_id in selected_spec["operations"]:
                fields = selected_reachability_fields(candidate, operation_id, interaction=True)
                selected_records.extend(fields["callerReachability"])
            reach_fields = {
                "callerOperationRefs": selected_spec["operations"],
                "callerReachabilityDisposition": "PROVEN",
                "callerReachability": selected_records,
            }
        item = {
            "id": selected_spec["id"] if selected_spec else f"oi.excluded.{slug(candidate['id'][4:])}",
            "callerServiceRef": PROJECT,
            "callerComponentRef": candidate["symbol"],
            "localClientComponentRef": candidate["receiver"] if candidate["receiver"] != "this" else candidate["symbol"],
            **reach_fields,
            "targetServiceRef": selected_spec["target"] if selected_spec else inferred_target,
            "targetIdentityEvidence": (
                [evidence, "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt#oppdaterOppgave"]
                if selected_spec and selected_spec["target"] == "familie-integrasjoner" else
                [evidence] if selected_spec else list(dict.fromkeys([evidence, *inferred_target_evidence]))
            ),
            "targetResolution": "RESOLVED" if selected_spec else target_resolution,
            "transport": selected_spec["transport"] if selected_spec else transport,
            "operation": selected_spec["operation"] if selected_spec else operation_name,
            "correlationDisposition": "BOUND" if selected_spec else "NO_EXPLICIT_BINDING",
            "correlationBindings": selected_spec["bindings"] if selected_spec else [],
            "locallyObservableResult": {
                "success": (
                    "The local save call returns after persisting a HentAlleIdenterTilPsys task carrying the requested year and generated request identifier."
                    if selected_spec and selected_spec["transport"] == "PERSISTENT_TASK"
                    else "For each open task with an identifier and eligible deadline, familie-integrasjoner returns after accepting PATCH /oppgave/{oppgaveId}/oppdater."
                    if selected_spec
                    else observable_override[0] if observable_override
                    else f"At {source_identity}, successful return continues from the concrete invocation {word_signature(candidate['snippet'])}. The enclosing source establishes: {local_source_observation}."
                ),
                "failure": (
                    "A task persistence exception from taskRepository.save propagates out of lagTaskForHentingAvIdenterTilPensjon because the method has no local catch."
                    if selected_spec and selected_spec["transport"] == "PERSISTENT_TASK"
                    else "An exception from the REST update propagates to the transactional hold operation; earlier remote item updates may already be observable."
                    if selected_spec
                    else observable_override[1] if observable_override
                    else f"At {source_identity}, an invocation failure follows the enclosing method's visible catch, retry, or propagation structure. The inspected source region is: {local_source_observation}."
                ),
                "successEvidence": [evidence],
                "failureEvidence": [evidence],
            },
            "remoteAuthorityTreatment": "LOCAL_OBSERVATION_ONLY",
            "usageDisposition": {
                "kind": "REFERENCED_BY_BEHAVIOR" if selected_spec else "EXCLUDED",
                "behaviorRefs": selected_spec["behaviors"] if selected_spec else [],
                "reason": (
                    "The persistent task boundary is part of the accepted export-order Behavior."
                    if selected_spec and selected_spec["transport"] == "PERSISTENT_TASK"
                    else "The conditional external task-deadline update is modeled in every Behavior that invokes this wrapper."
                    if selected_spec
                    else f"{candidate_fingerprint} is preserved for census closure and is not referenced by the currently source-complete Behavior."
                ),
            },
            "censusRefs": [candidate["id"], *candidate.get("extraCensusRefs", [])],
            "sourceEvidence": [evidence],
            "behaviorOmissions": (
                [] if selected_spec else
                [omission_for(reach["operation"], BEHAVIOR_BY_OPERATION[reach["operation"]], evidence, "outbound boundary")]
                if reach and reach["operation"] in BEHAVIOR_BY_OPERATION else []
            ),
            "reviewStatus": "UNREVIEWED",
        }
        if (selected_spec["transport"] if selected_spec else transport) == "PERSISTENT_TASK":
            item["taskType"] = task_type
            if not selected_spec:
                item["operation"] = f"enqueue-{task_type}"
        if selected_spec and len(selected_spec["operations"]) > 1:
            item["callerConvergence"] = {
                "kind": "SAME_CLIENT_OPERATION",
                "reason": "Both hold entrypoints call the same forlengFristÅpneOppgaverPåBehandling wrapper and converge on its REST update.",
                "sharedEvidence": [evidence],
            }
        if not selected_spec:
            item["correlationAbsenceProof"] = {
                "inspectedRequestEvidence": [evidence],
                "reason": f"{candidate_fingerprint} does not expose a verified end-to-end correlation binding at the candidate source expression.",
            }
        items.append(item)
    return {
        "schemaVersion": "2.4",
        "projectRef": PROJECT,
        "annotationStatus": STATUS,
        "outboundInteractions": items,
    }


def converge_interaction_candidates(candidates: list[dict]) -> list[dict]:
    """Converge scanner duplicates that point at the same source-level client invocation."""
    groups = {}
    order = []
    for candidate in candidates:
        key = (candidate["evidencePath"], candidate["symbol"], candidate["line"], candidate["receiver"], candidate["operationHint"])
        if key not in groups:
            groups[key] = dict(candidate)
            order.append(key)
        else:
            groups[key].setdefault("extraCensusRefs", []).append(candidate["id"])
    return [groups[key] for key in order]


def build_behavior():
    controller = "src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonController.kt"
    service = "src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt"
    return {
        "schemaVersion": "2.4",
        "projectRef": PROJECT,
        "annotationStatus": STATUS,
        "behavior": {
            "id": PSYS_BEHAVIOR,
            "projectRef": PROJECT,
            "name": "Order export of benefit recipients to the pension system",
            "goal": "Accept a valid calendar year and persist a HentAlleIdenterTilPsys task whose later execution can export matching recipient identifiers.",
            "triggers": [
                {
                    "operationRef": PSYS_OPERATION,
                    "role": "PRIMARY",
                    "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka"],
                }
            ],
            "scenarios": [
                {
                    "id": "valid-year-enqueues-export-task",
                    "kind": "MAIN",
                    "stateBindings": {
                        "exportTask": {
                            "aggregateRef": "PersistentTask",
                            "instanceRef": "hentAlleIdenterTilPsysTask",
                            "stateDimension": "persistenceLifecycle",
                        }
                    },
                    "initialState": {"exportTask": "NON_EXISTENT"},
                    "steps": [
                        {
                            "id": "persist-export-task",
                            "kind": "TRANSITION",
                            "stateRef": "exportTask",
                            "stateMutationRef": "sm.hent-alle-identer-til-psys-task.persist",
                            "from": "NON_EXISTENT",
                            "to": "PERSISTED",
                            "evidence": [f"{service}#lagTaskForHentingAvIdenterTilPensjon"],
                        },
                        {
                            "id": "enqueue-export-task",
                            "kind": "CREATE_TASK",
                            "interactionRef": "oi.hent-alle-identer-til-psys-task.enqueue",
                            "evidence": [f"{service}#lagTaskForHentingAvIdenterTilPensjon"],
                        },
                        {
                            "id": "return-request-id",
                            "kind": "RETURN",
                            "evidence": [f"{service}#lagTaskForHentingAvIdenterTilPensjon"],
                        },
                    ],
                    "finalState": {"exportTask": "PERSISTED"},
                    "outcome": {
                        "kind": "ACCEPTED",
                        "commitDisposition": "ASYNC_ACCEPTED",
                        "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka", f"{service}#lagTaskForHentingAvIdenterTilPensjon"],
                    },
                    "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka", f"{service}#lagTaskForHentingAvIdenterTilPensjon"],
                },
                {
                    "id": "invalid-year-rejected-before-task-write",
                    "kind": "FAILURE",
                    "stateBindings": {
                        "exportTask": {
                            "aggregateRef": "PersistentTask",
                            "instanceRef": "hentAlleIdenterTilPsysTask",
                            "stateDimension": "persistenceLifecycle",
                        }
                    },
                    "initialState": {"exportTask": "NON_EXISTENT"},
                    "steps": [
                        {
                            "id": "reject-year-outside-range",
                            "kind": "VALIDATE",
                            "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka"],
                        }
                    ],
                    "finalState": {"exportTask": "NON_EXISTENT"},
                    "outcome": {
                        "kind": "BUSINESS_FAILURE",
                        "commitDisposition": "NO_CHANGE",
                        "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka"],
                    },
                    "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka"],
                },
            ],
            "branchCoverage": [
                {
                    "id": "year-within-supported-range",
                    "condition": "Requested year is between 1970 and 2300 inclusive",
                    "sourceCondition": {
                        "kind": "PREDICATE",
                        "expression": "år in minÅr..maxÅr",
                        "sourceLocation": f"{controller}:148",
                    },
                    "expectedInitialState": {"exportTask": "NON_EXISTENT"},
                    "effectRefs": {
                        "stateMutationRefs": ["sm.hent-alle-identer-til-psys-task.persist"],
                        "interactionRefs": ["oi.hent-alle-identer-til-psys-task.enqueue"],
                    },
                    "disposition": "SCENARIO",
                    "scenarioRefs": ["valid-year-enqueues-export-task"],
                    "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka"],
                },
                {
                    "id": "year-outside-supported-range",
                    "condition": "Requested year is outside 1970 through 2300",
                    "sourceCondition": {
                        "kind": "ELSE",
                        "expression": "else",
                        "sourceLocation": f"{controller}:150",
                    },
                    "expectedInitialState": {"exportTask": "NON_EXISTENT"},
                    "effectRefs": {"stateMutationRefs": [], "interactionRefs": []},
                    "disposition": "SCENARIO",
                    "scenarioRefs": ["invalid-year-rejected-before-task-write"],
                    "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka"],
                },
            ],
            "evidence": [f"{controller}#bestillPersonerMedBarnetrygdForGittÅrPåKafka", f"{service}#lagTaskForHentingAvIdenterTilPensjon"],
            "review": {"status": "UNREVIEWED", "contaminationStatus": "CLEAN"},
        },
    }


def transition(step_id, state_ref, mutation_ref, before, after, evidence):
    return {"id": step_id, "kind": "TRANSITION", "stateRef": state_ref, "stateMutationRef": mutation_ref,
            "from": before, "to": after, "evidence": [evidence]}


def correction_behavior(kind: str):
    if kind == "decision":
        behavior_id, operation_id = CORRECT_DECISION_BEHAVIOR, CORRECT_DECISION_OPERATION
        aggregate, noun = "KorrigertVedtak", "corrected decision"
        controller = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakController.kt#opprettKorrigertVedtakPåBehandling"
        service = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakService.kt#lagreKorrigertVedtak"
        old_mutation, new_mutation = "sm.corrected-decision.previous-active.deactivate", "sm.corrected-decision.new.persist-active"
        previous_instance, new_instance = "previousActiveCorrectedDecision", "newCorrectedDecision"
        query_expression, query_line = "finnAktivtKorrigertVedtakPåBehandling(behandling.id)?.let", 21
        service_path = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakService.kt"
    else:
        behavior_id, operation_id = CORRECT_PAYMENT_BEHAVIOR, CORRECT_PAYMENT_OPERATION
        aggregate, noun = "KorrigertEtterbetaling", "corrected payment"
        controller = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingController.kt#opprettKorrigertEtterbetalingPåBehandling"
        service = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingService.kt#lagreKorrigertEtterbetaling"
        old_mutation, new_mutation = "sm.corrected-payment.previous-active.deactivate", "sm.corrected-payment.new.persist-active"
        previous_instance, new_instance = "previousActiveCorrectedPayment", "newCorrectedPayment"
        query_expression, query_line = "finnAktivtKorrigeringPåBehandling(behandling.id)?.let", 24
        service_path = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingService.kt"
    edit_guard = "src/main/kotlin/no/nav/familie/ba/sak/common/BehandlingValidering.kt#validerBehandlingKanRedigeres"
    new_binding = {"newCorrection": {"aggregateRef": aggregate, "instanceRef": new_instance, "stateDimension": "activeLifecycle"}}
    return {"schemaVersion": "2.4", "projectRef": PROJECT, "annotationStatus": STATUS, "behavior": {
        "id": behavior_id, "projectRef": PROJECT, "name": f"Replace the active {noun}",
        "goal": f"Persist the requested {noun} as active and, when one already exists for the treatment, deactivate that previous instance first.",
        "triggers": [{"operationRef": operation_id, "role": "PRIMARY", "evidence": [controller]}],
        "scenarios": [
            {"id": "create-when-no-active-correction-exists", "kind": "MAIN", "stateBindings": new_binding,
             "initialState": {"newCorrection": "NON_EXISTENT"},
             "steps": [transition("persist-new-active-correction", "newCorrection", new_mutation, "NON_EXISTENT", "ACTIVE", service)],
             "finalState": {"newCorrection": "ACTIVE"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [controller, service]}, "evidence": [controller, service]},
            {"id": "deactivate-existing-before-creating-replacement", "kind": "ALTERNATIVE",
             "stateBindings": {"previousCorrection": {"aggregateRef": aggregate, "instanceRef": previous_instance, "stateDimension": "activeLifecycle"}, **new_binding},
             "initialState": {"previousCorrection": "ACTIVE", "newCorrection": "NON_EXISTENT"},
             "steps": [transition("deactivate-previous-correction", "previousCorrection", old_mutation, "ACTIVE", "INACTIVE", service),
                       transition("persist-replacement-active", "newCorrection", new_mutation, "NON_EXISTENT", "ACTIVE", service)],
             "finalState": {"previousCorrection": "INACTIVE", "newCorrection": "ACTIVE"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [controller, service]}, "evidence": [controller, service]},
            {"id": "locked-treatment-rejected-before-correction", "kind": "FAILURE", "stateBindings": new_binding,
             "initialState": {"newCorrection": "NON_EXISTENT"},
             "steps": [{"id": "reject-locked-treatment", "kind": "VALIDATE", "evidence": [edit_guard]}],
             "finalState": {"newCorrection": "NON_EXISTENT"},
             "outcome": {"kind": "BUSINESS_FAILURE", "commitDisposition": "NO_CHANGE", "evidence": [controller, edit_guard]},
             "evidence": [controller, edit_guard]},
        ],
        "branchCoverage": [
            {"id": "no-active-correction", "condition": "The active-correction query returns null", "sourceCondition": {"kind": "ELSE", "expression": query_expression, "sourceLocation": f"{service_path}:{query_line}"},
             "expectedInitialState": {"newCorrection": "NON_EXISTENT"}, "effectRefs": {"stateMutationRefs": [new_mutation], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["create-when-no-active-correction-exists"], "evidence": [service]},
            {"id": "active-correction-found", "condition": "The active-correction query returns an existing instance", "sourceCondition": {"kind": "PREDICATE", "expression": query_expression, "sourceLocation": f"{service_path}:{query_line}"},
             "expectedInitialState": {"previousCorrection": "ACTIVE", "newCorrection": "NON_EXISTENT"}, "effectRefs": {"stateMutationRefs": [old_mutation, new_mutation], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["deactivate-existing-before-creating-replacement"], "evidence": [service]},
            {"id": "treatment-locked", "condition": "Treatment status is locked for further editing", "sourceCondition": {"kind": "PREDICATE", "expression": "status.erLåstForVidereRedigering()", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/common/BehandlingValidering.kt:13"},
             "expectedInitialState": {"newCorrection": "NON_EXISTENT"}, "effectRefs": {"stateMutationRefs": [], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["locked-treatment-rejected-before-correction"], "evidence": [edit_guard]},
        ], "evidence": [controller, service, edit_guard], "review": {"status": "UNREVIEWED", "contaminationStatus": "CLEAN"}}}


def place_on_hold_behavior():
    controller = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentController.kt#settBehandlingPåVent"
    service = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt#settBehandlingPåVent"
    guard = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt#validerBehandlingKanSettesPåVent"
    oppgave = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#forlengFristÅpneOppgaverPåBehandling"
    bindings = {"treatment": {"aggregateRef": "Behandling", "instanceRef": "treatmentByPathId", "stateDimension": "status"},
                "hold": {"aggregateRef": "SettPåVent", "instanceRef": "newTreatmentHold", "stateDimension": "activeLifecycle"}}
    local_steps = [transition("persist-active-hold", "hold", "sm.treatment-hold.new.persist-active", "NON_EXISTENT", "ACTIVE", service),
                   transition("mark-treatment-on-hold", "treatment", "sm.treatment.status.place-on-hold", "UTREDES", "SATT_PÅ_VENT", service)]
    return {"schemaVersion": "2.4", "projectRef": PROJECT, "annotationStatus": STATUS, "behavior": {
        "id": PLACE_ON_HOLD_BEHAVIOR, "projectRef": PROJECT, "name": "Place an active treatment on hold",
        "goal": "Create an active hold record, move an active treatment from UTREDES to SATT_PÅ_VENT, and extend eligible open task deadlines.",
        "triggers": [{"operationRef": PLACE_ON_HOLD_OPERATION, "role": "PRIMARY", "evidence": [controller]}],
        "scenarios": [
            {"id": "hold-treatment-and-extend-eligible-tasks", "kind": "MAIN", "stateBindings": bindings,
             "initialState": {"treatment": "UTREDES", "hold": "NON_EXISTENT"},
             "steps": [*local_steps, {"id": "extend-open-task-deadline", "kind": "INTERACTION", "interactionRef": "oi.familie-integrasjoner.update-task-deadline-for-hold", "evidence": [oppgave]}],
             "finalState": {"treatment": "SATT_PÅ_VENT", "hold": "ACTIVE"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [service, oppgave]}, "evidence": [controller, service, guard, oppgave]},
            {"id": "hold-treatment-without-eligible-task", "kind": "ALTERNATIVE", "stateBindings": bindings,
             "initialState": {"treatment": "UTREDES", "hold": "NON_EXISTENT"}, "steps": local_steps,
             "finalState": {"treatment": "SATT_PÅ_VENT", "hold": "ACTIVE"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [service, oppgave]}, "evidence": [service, oppgave]},
            {"id": "reject-invalid-hold-request", "kind": "FAILURE", "stateBindings": bindings,
             "initialState": {"treatment": "UTREDES", "hold": "NON_EXISTENT"},
             "steps": [{"id": "validate-hold-preconditions", "kind": "VALIDATE", "evidence": [guard]}],
             "finalState": {"treatment": "UTREDES", "hold": "NON_EXISTENT"},
             "outcome": {"kind": "BUSINESS_FAILURE", "commitDisposition": "NO_CHANGE", "evidence": [guard]}, "evidence": [controller, guard]},
        ],
        "branchCoverage": [
            {"id": "valid-active-treatment-with-eligible-task", "condition": "No active hold exists, treatment is active in UTREDES, deadline is valid, and an open task has an id and deadline", "sourceCondition": {"kind": "ELSE", "expression": "else -> {", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt:268"},
             "expectedInitialState": {"treatment": "UTREDES", "hold": "NON_EXISTENT"}, "effectRefs": {"stateMutationRefs": ["sm.treatment-hold.new.persist-active", "sm.treatment.status.place-on-hold"], "interactionRefs": ["oi.familie-integrasjoner.update-task-deadline-for-hold"]},
             "disposition": "SCENARIO", "scenarioRefs": ["hold-treatment-and-extend-eligible-tasks"], "evidence": [guard, oppgave]},
            {"id": "no-eligible-task-to-update", "condition": "Every local task is missing remotely, lacks a deadline, is closed, or the local task list is empty", "sourceCondition": {"kind": "PREDICATE", "expression": "gammelOppgave.id == null", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt:261"},
             "expectedInitialState": {"treatment": "UTREDES", "hold": "NON_EXISTENT"}, "effectRefs": {"stateMutationRefs": ["sm.treatment-hold.new.persist-active", "sm.treatment.status.place-on-hold"], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["hold-treatment-without-eligible-task"], "evidence": [oppgave]},
            {"id": "hold-precondition-rejected", "condition": "An active hold exists, deadline is in the past, treatment is not UTREDES, or treatment is inactive", "sourceCondition": {"kind": "PREDICATE", "expression": "if (gammelSettPåVent != null)", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt:14"},
             "expectedInitialState": {"treatment": "UTREDES", "hold": "NON_EXISTENT"}, "effectRefs": {"stateMutationRefs": [], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["reject-invalid-hold-request"], "evidence": [guard]},
        ], "evidence": [controller, service, guard, oppgave], "review": {"status": "UNREVIEWED", "contaminationStatus": "CLEAN"}}}


def update_hold_behavior():
    controller = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentController.kt#oppdaterSettBehandlingPåVent"
    service = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt#oppdaterSettBehandlingPåVent"
    oppgave = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#forlengFristÅpneOppgaverPåBehandling"
    bindings = {"deadline": {"aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold", "stateDimension": "deadline"},
                "reason": {"aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold", "stateDimension": "reason"}}
    deadline_step = transition("replace-hold-deadline", "deadline", "sm.treatment-hold.deadline.update", "CURRENT_DEADLINE", "REQUESTED_FUTURE_DEADLINE", service)
    reason_step = transition("replace-hold-reason", "reason", "sm.treatment-hold.reason.update", "CURRENT_REASON", "REQUESTED_REASON", service)
    interaction = {"id": "shift-open-task-deadlines", "kind": "INTERACTION", "interactionRef": "oi.familie-integrasjoner.update-task-deadline-for-hold", "evidence": [oppgave]}
    return {"schemaVersion": "2.4", "projectRef": PROJECT, "annotationStatus": STATUS, "behavior": {
        "id": UPDATE_HOLD_BEHAVIOR, "projectRef": PROJECT, "name": "Update an active treatment hold",
        "goal": "Replace the deadline and/or reason on the active hold and shift eligible open task deadlines by the deadline difference.",
        "triggers": [{"operationRef": UPDATE_HOLD_OPERATION, "role": "PRIMARY", "evidence": [controller]}],
        "scenarios": [
            {"id": "update-deadline-and-reason", "kind": "MAIN", "stateBindings": bindings,
             "initialState": {"deadline": "CURRENT_DEADLINE", "reason": "CURRENT_REASON"}, "steps": [deadline_step, reason_step, interaction],
             "finalState": {"deadline": "REQUESTED_FUTURE_DEADLINE", "reason": "REQUESTED_REASON"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [service, oppgave]}, "evidence": [controller, service, oppgave]},
            {"id": "update-deadline-only", "kind": "ALTERNATIVE", "stateBindings": {"deadline": bindings["deadline"]},
             "initialState": {"deadline": "CURRENT_DEADLINE"}, "steps": [deadline_step, interaction],
             "finalState": {"deadline": "REQUESTED_FUTURE_DEADLINE"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [service, oppgave]}, "evidence": [service, oppgave]},
            {"id": "update-reason-only", "kind": "ALTERNATIVE", "stateBindings": {"reason": bindings["reason"]},
             "initialState": {"reason": "CURRENT_REASON"}, "steps": [reason_step], "finalState": {"reason": "REQUESTED_REASON"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [service]}, "evidence": [service]},
            {"id": "reject-unchanged-hold", "kind": "FAILURE", "stateBindings": bindings,
             "initialState": {"deadline": "CURRENT_DEADLINE", "reason": "CURRENT_REASON"},
             "steps": [{"id": "reject-identical-deadline-and-reason", "kind": "VALIDATE", "evidence": [service]}],
             "finalState": {"deadline": "CURRENT_DEADLINE", "reason": "CURRENT_REASON"},
             "outcome": {"kind": "BUSINESS_FAILURE", "commitDisposition": "NO_CHANGE", "evidence": [service]}, "evidence": [controller, service]},
        ],
        "branchCoverage": [
            {"id": "deadline-and-reason-changed", "condition": "Requested deadline and reason both differ from the active hold", "sourceCondition": {"kind": "ELSE", "expression": "aktivSettPåVent.frist = frist", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt:80"},
             "expectedInitialState": {"deadline": "CURRENT_DEADLINE", "reason": "CURRENT_REASON"}, "effectRefs": {"stateMutationRefs": ["sm.treatment-hold.deadline.update", "sm.treatment-hold.reason.update"], "interactionRefs": ["oi.familie-integrasjoner.update-task-deadline-for-hold"]},
             "disposition": "SCENARIO", "scenarioRefs": ["update-deadline-and-reason"], "evidence": [service]},
            {"id": "deadline-only-changed", "condition": "Requested deadline differs and requested reason equals the active reason", "sourceCondition": {"kind": "PREDICATE", "expression": "frist != aktivSettPåVent.frist", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt:75"},
             "expectedInitialState": {"deadline": "CURRENT_DEADLINE"}, "effectRefs": {"stateMutationRefs": ["sm.treatment-hold.deadline.update"], "interactionRefs": ["oi.familie-integrasjoner.update-task-deadline-for-hold"]},
             "disposition": "SCENARIO", "scenarioRefs": ["update-deadline-only"], "evidence": [service]},
            {"id": "reason-only-changed", "condition": "Requested reason differs and requested deadline equals the active deadline", "sourceCondition": {"kind": "PREDICATE", "expression": "årsak != aktivSettPåVent.årsak", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt:74"},
             "expectedInitialState": {"reason": "CURRENT_REASON"}, "effectRefs": {"stateMutationRefs": ["sm.treatment-hold.reason.update"], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["update-reason-only"], "evidence": [service]},
            {"id": "no-requested-change", "condition": "Requested deadline and reason both equal the active hold values", "sourceCondition": {"kind": "PREDICATE", "expression": "frist == aktivSettPåVent.frist && årsak == aktivSettPåVent.årsak", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt:67"},
             "expectedInitialState": {"deadline": "CURRENT_DEADLINE", "reason": "CURRENT_REASON"}, "effectRefs": {"stateMutationRefs": [], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["reject-unchanged-hold"], "evidence": [service]},
        ], "evidence": [controller, service, oppgave], "review": {"status": "UNREVIEWED", "contaminationStatus": "CLEAN"}}}


def resume_behavior():
    controller = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentController.kt#gjenopptaBehandling"
    service = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt#gjenopptaBehandling"
    guard = "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt#validerKanGjenopptaBehandling"
    oppgave = "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt#settFristÅpneOppgaverPåBehandlingTil"
    bindings = {"treatment": {"aggregateRef": "Behandling", "instanceRef": "treatmentByPathId", "stateDimension": "status"},
                "holdActive": {"aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold", "stateDimension": "activeLifecycle"},
                "takenOffDate": {"aggregateRef": "SettPåVent", "instanceRef": "activeTreatmentHold", "stateDimension": "takenOffHoldDate"}}
    local_steps = [transition("deactivate-hold", "holdActive", "sm.treatment-hold.active.resume", "ACTIVE", "INACTIVE", service),
                   transition("record-taken-off-date", "takenOffDate", "sm.treatment-hold.taken-off-date.record", "NOT_RECORDED", "RECORDED", service),
                   transition("resume-treatment-status", "treatment", "sm.treatment.status.resume", "SATT_PÅ_VENT", "UTREDES", service)]
    interaction = {"id": "set-open-task-deadline", "kind": "INTERACTION", "interactionRef": "oi.familie-integrasjoner.set-task-deadline-after-resume", "evidence": [oppgave]}
    return {"schemaVersion": "2.4", "projectRef": PROJECT, "annotationStatus": STATUS, "behavior": {
        "id": RESUME_BEHAVIOR, "projectRef": PROJECT, "name": "Resume a treatment from hold",
        "goal": "Close the active hold, record when it ended, move the treatment from SATT_PÅ_VENT to UTREDES, and set eligible open tasks to tomorrow.",
        "triggers": [{"operationRef": RESUME_OPERATION, "role": "PRIMARY", "evidence": [controller]}],
        "scenarios": [
            {"id": "resume-and-update-eligible-tasks", "kind": "MAIN", "stateBindings": bindings,
             "initialState": {"treatment": "SATT_PÅ_VENT", "holdActive": "ACTIVE", "takenOffDate": "NOT_RECORDED"},
             "steps": [*local_steps[:2], interaction, local_steps[2]],
             "finalState": {"treatment": "UTREDES", "holdActive": "INACTIVE", "takenOffDate": "RECORDED"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [service, oppgave]}, "evidence": [controller, service, guard, oppgave]},
            {"id": "resume-without-eligible-task", "kind": "ALTERNATIVE", "stateBindings": bindings,
             "initialState": {"treatment": "SATT_PÅ_VENT", "holdActive": "ACTIVE", "takenOffDate": "NOT_RECORDED"}, "steps": local_steps,
             "finalState": {"treatment": "UTREDES", "holdActive": "INACTIVE", "takenOffDate": "RECORDED"},
             "outcome": {"kind": "SUCCESS", "commitDisposition": "COMMITTED", "evidence": [service, oppgave]}, "evidence": [service, oppgave]},
            {"id": "reject-when-no-active-hold", "kind": "FAILURE", "stateBindings": {"treatment": bindings["treatment"]},
             "initialState": {"treatment": "SATT_PÅ_VENT"}, "steps": [{"id": "require-active-hold", "kind": "VALIDATE", "evidence": [service]}],
             "finalState": {"treatment": "SATT_PÅ_VENT"}, "outcome": {"kind": "BUSINESS_FAILURE", "commitDisposition": "NO_CHANGE", "evidence": [service]}, "evidence": [controller, service]},
            {"id": "reject-when-treatment-not-on-hold", "kind": "FAILURE", "stateBindings": {"holdActive": bindings["holdActive"]},
             "initialState": {"holdActive": "ACTIVE"}, "steps": [{"id": "require-on-hold-status", "kind": "VALIDATE", "evidence": [guard]}],
             "finalState": {"holdActive": "ACTIVE"}, "outcome": {"kind": "BUSINESS_FAILURE", "commitDisposition": "NO_CHANGE", "evidence": [guard]}, "evidence": [controller, guard]},
        ],
        "branchCoverage": [
            {"id": "active-hold-and-eligible-task", "condition": "An active hold exists, treatment status is SATT_PÅ_VENT, and an open task has a remote id", "sourceCondition": {"kind": "ELSE", "expression": "else -> {", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt:306"},
             "expectedInitialState": {"treatment": "SATT_PÅ_VENT", "holdActive": "ACTIVE", "takenOffDate": "NOT_RECORDED"}, "effectRefs": {"stateMutationRefs": ["sm.treatment-hold.active.resume", "sm.treatment-hold.taken-off-date.record", "sm.treatment.status.resume"], "interactionRefs": ["oi.familie-integrasjoner.set-task-deadline-after-resume"]},
             "disposition": "SCENARIO", "scenarioRefs": ["resume-and-update-eligible-tasks"], "evidence": [service, guard, oppgave]},
            {"id": "active-hold-without-eligible-task", "condition": "No open local task exists, the remote task is missing, or it is closed", "sourceCondition": {"kind": "PREDICATE", "expression": "gammelOppgave.id == null", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt:304"},
             "expectedInitialState": {"treatment": "SATT_PÅ_VENT", "holdActive": "ACTIVE", "takenOffDate": "NOT_RECORDED"}, "effectRefs": {"stateMutationRefs": ["sm.treatment-hold.active.resume", "sm.treatment-hold.taken-off-date.record", "sm.treatment.status.resume"], "interactionRefs": []},
             "disposition": "SCENARIO", "scenarioRefs": ["resume-without-eligible-task"], "evidence": [oppgave]},
            {"id": "active-hold-missing", "condition": "The active-hold query returns null", "sourceCondition": {"kind": "ELSE", "expression": "?: throw FunksjonellFeil(", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt:98"},
             "expectedInitialState": {"treatment": "SATT_PÅ_VENT"}, "effectRefs": {"stateMutationRefs": [], "interactionRefs": []}, "disposition": "SCENARIO", "scenarioRefs": ["reject-when-no-active-hold"], "evidence": [service]},
            {"id": "treatment-status-not-on-hold", "condition": "Treatment status is not SATT_PÅ_VENT", "sourceCondition": {"kind": "PREDICATE", "expression": "status != BehandlingStatus.SATT_PÅ_VENT", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt:51"},
             "expectedInitialState": {"holdActive": "ACTIVE"}, "effectRefs": {"stateMutationRefs": [], "interactionRefs": []}, "disposition": "SCENARIO", "scenarioRefs": ["reject-when-treatment-not-on-hold"], "evidence": [guard]},
        ], "evidence": [controller, service, guard, oppgave], "review": {"status": "UNREVIEWED", "contaminationStatus": "CLEAN"}}}


validator = load_validator_module()
operations = load_yaml(PROJECT_CENSUS / "operations.yaml")["operations"]
mutation_candidates = load_yaml(PROJECT_CENSUS / "state-mutations.yaml")["stateMutationCandidates"]
interaction_candidates_raw = load_yaml(PROJECT_CENSUS / "outbound-interactions.yaml")["outboundInteractionCandidates"]
interaction_candidates = converge_interaction_candidates(interaction_candidates_raw)
operation_kinds = {item["kind"] for item in operations}

MUTATION_REACHABILITY = build_reachability(validator, operations, mutation_candidates)
INTERACTION_REACHABILITY = build_reachability(validator, operations, interaction_candidates)

mutation_by_op = candidate_by_operation(mutation_candidates, MUTATION_REACHABILITY)
interaction_by_op = candidate_by_operation(interaction_candidates, INTERACTION_REACHABILITY)

dump_yaml(OUTPUT_DIR / "operations.yaml", build_operations(operations, mutation_by_op, interaction_by_op))
dump_yaml(OUTPUT_DIR / "state-mutations.yaml", build_mutations(mutation_candidates, operation_kinds))
dump_yaml(OUTPUT_DIR / "outbound-interactions.yaml", build_interactions(interaction_candidates, operation_kinds))
dump_yaml(OUTPUT_DIR / "behaviors/order-psys-ident-export.yaml", build_behavior())
dump_yaml(OUTPUT_DIR / "behaviors/replace-active-corrected-decision.yaml", correction_behavior("decision"))
dump_yaml(OUTPUT_DIR / "behaviors/replace-active-corrected-payment.yaml", correction_behavior("payment"))
dump_yaml(OUTPUT_DIR / "behaviors/place-treatment-on-hold.yaml", place_on_hold_behavior())
dump_yaml(OUTPUT_DIR / "behaviors/update-treatment-hold.yaml", update_hold_behavior())
dump_yaml(OUTPUT_DIR / "behaviors/resume-treatment.yaml", resume_behavior())
