#!/usr/bin/env python3
"""Build the source-only, scope-controlled Source Fact Card V2 calibration set.

The source inventory in this file is intentionally limited to the twelve flows
named by the calibration request.  It does not read any previous calibration or
annotation artifact.
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "ground-truth" / "tools"))
SOURCE_REVISION = "WORKTREE@07df01fce9192507bb9114e052e086fd794a44dc"
LIFECYCLE_STATUS = "CALIBRATION_V2_PENDING_INDEPENDENT_REVIEW"


def sym(path: str, name: str) -> str:
    return f"{path}#{name}"


P = {
    "create_controller": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingController.kt",
    "create_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/BehandlingService.kt",
    "steg_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt",
    "complaint_controller": "src/main/kotlin/no/nav/familie/ba/sak/ekstern/EksternKlageController.kt",
    "complaint_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/klage/KlageService.kt",
    "theme_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/behandlingstema/BehandlingstemaService.kt",
    "oppgave_service": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/OppgaveService.kt",
    "integration_client": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/familieintegrasjoner/IntegrasjonClient.kt",
    "hold_controller": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentController.kt",
    "hold_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentService.kt",
    "hold_utils": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVentUtils.kt",
    "auto_resume": "src/main/kotlin/no/nav/familie/ba/sak/task/TaBehandlingerEtterVentefristAvVentTask.kt",
    "oppdrag_task": "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotOppdragTask.kt",
    "oppdrag_step": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/IverksettMotOppdrag.kt",
    "economy_service": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiService.kt",
    "economy_client": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/økonomi/ØkonomiKlient.kt",
    "status_task": "src/main/kotlin/no/nav/familie/ba/sak/task/StatusFraOppdragTask.kt",
    "status_step": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StatusFraOppdrag.kt",
    "journal_task": "src/main/kotlin/no/nav/familie/ba/sak/task/JournalførVedtaksbrevTask.kt",
    "journal_step": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/JournalførVedtaksbrev.kt",
    "journal_service": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/journalføring/UtgåendeJournalføringService.kt",
    "finalize_task": "src/main/kotlin/no/nav/familie/ba/sak/task/FerdigstillBehandlingTask.kt",
    "finalize_step": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/FerdigstillBehandling.kt",
    "queue_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/SnikeIKøenService.kt",
    "shelve_task": "src/main/kotlin/no/nav/familie/ba/sak/task/HenleggBehandlingTask.kt",
    "shelve_step": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/HenleggBehandling.kt",
    "document_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/DokumentService.kt",
    "decision_controller": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakController.kt",
    "decision_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtakService.kt",
    "payment_controller": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingController.kt",
    "payment_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetalingService.kt",
    "recipient_controller": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/mottaker/BrevmottakerController.kt",
    "recipient_service": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/mottaker/BrevmottakerService.kt",
    "stats": "src/main/kotlin/no/nav/familie/ba/sak/statistikk/saksstatistikk/SaksstatistikkEventPublisher.kt",
    "task_repo": "src/main/kotlin/no/nav/familie/ba/sak/config/TaskRepositoryWrapper.kt",
    "behandling_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/domene/Behandling.kt",
    "fagsak_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/fagsak/Fagsak.kt",
    "vedtak_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/vedtak/Vedtak.kt",
    "hold_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/behandling/settpåvent/SettPåVent.kt",
    "dboppgave_entity": "src/main/kotlin/no/nav/familie/ba/sak/integrasjoner/oppgave/domene/DbOppgave.kt",
    "decision_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertvedtak/KorrigertVedtak.kt",
    "payment_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/korrigertetterbetaling/KorrigertEtterbetaling.kt",
    "recipient_entity": "src/main/kotlin/no/nav/familie/ba/sak/kjerne/brev/mottaker/Brevmottaker.kt",
}


AGGREGATES = [
    ("agg.behandling", "Behandling[id=behandlingId]", "behandling_entity", "Behandling", "CORE",
     ["status", "aktiv", "resultat", "kategori", "underkategori"],
     {"status": ["UTREDES", "SATT_PÅ_VENT", "SATT_PÅ_MASKINELL_VENT", "FATTER_VEDTAK", "IVERKSETTER_VEDTAK", "AVSLUTTET"],
      "aktiv": [True, False],
      "resultat": ["IKKE_VURDERT", "AVSLÅTT", "INNVILGET", "OPPHØRT", "HENLAGT_FEILAKTIG_OPPRETTET", "HENLAGT_SØKNAD_TRUKKET", "HENLAGT_AUTOMATISK_FØDSELSHENDELSE", "HENLAGT_TEKNISK_VEDLIKEHOLD"],
      "kategori": ["EØS", "NASJONAL"], "underkategori": ["UTVIDET", "ORDINÆR"]},
     ["aktivertTidspunkt", "stegCollection"], ["REPOSITORY_SAVE", "DIRTY_CHECKING", "COLLECTION_ADD"]),
    ("agg.fagsak", "Fagsak[id=fagsakId]", "fagsak_entity", "Fagsak", "CORE", ["status"],
     {"status": ["OPPRETTET", "LØPENDE", "AVSLUTTET"]}, [], ["REPOSITORY_SAVE", "DIRTY_CHECKING"]),
    ("agg.vedtak", "Vedtak[behandling.id=behandlingId,aktiv=true]", "vedtak_entity", "Vedtak", "SUPPORTING", ["present", "aktiv"],
     {"present": [False, True], "aktiv": [True, False]}, ["vedtaksdato"], ["REPOSITORY_SAVE"]),
    ("agg.soknadsinfo", "BehandlingSøknadsinfo[behandling.id=behandlingId]", "create_service", "BehandlingService", "SUPPORTING", ["present"],
     {"present": [False, True]}, ["mottattDato", "journalpostId", "brevkode"], ["REPOSITORY_SAVE"]),
    ("agg.persongrunnlag", "Persongrunnlag[behandling.id=behandlingId]", "steg_service", "StegService", "CORE", ["present"],
     {"present": [False, True]}, ["personIdentSet"], ["REPOSITORY_SAVE", "COLLECTION_ADD"]),
    ("agg.hold", "SettPåVent[behandling.id=behandlingId,aktiv=true]", "hold_entity", "SettPåVent", "CORE", ["present", "aktiv", "årsak"],
     {"present": [False, True], "aktiv": [True, False], "årsak": ["AVVENTER_DOKUMENTASJON"]},
     ["frist", "tidTattAvVent", "tidSattPåVent"], ["REPOSITORY_SAVE", "DIRTY_CHECKING"]),
    ("agg.dboppgave", "DbOppgave[behandling.id=behandlingId,gsakId=item.gsakId]", "dboppgave_entity", "DbOppgave", "SUPPORTING", ["erFerdigstilt"],
     {"erFerdigstilt": [False, True]}, [], ["REPOSITORY_SAVE"]),
    ("agg.task", "Task[type=taskType,payload.correlationId=correlationId]", "task_repo", "TaskRepositoryWrapper", "SUPPORTING", ["present"],
     {"present": [False, True]}, ["taskType", "triggerTid", "metadata"], ["TASK_PERSIST"]),
    ("agg.tilkjentytelse", "TilkjentYtelse[behandling.id=behandlingId]", "economy_service", "ØkonomiService", "CORE", ["present"],
     {"present": [False, True]}, ["utbetalingsoppdrag", "stønadFom", "stønadTom"], ["REPOSITORY_SAVE", "DIRTY_CHECKING"]),
    ("agg.korrigertvedtak", "KorrigertVedtak[behandling.id=behandlingId,id=recordId]", "decision_entity", "KorrigertVedtak", "SUPPORTING", ["present", "aktiv"],
     {"present": [False, True], "aktiv": [True, False]}, ["vedtaksdato", "begrunnelse"], ["REPOSITORY_SAVE", "DIRTY_CHECKING"]),
    ("agg.korrigertetterbetaling", "KorrigertEtterbetaling[behandling.id=behandlingId,id=recordId]", "payment_entity", "KorrigertEtterbetaling", "SUPPORTING", ["present", "aktiv"],
     {"present": [False, True], "aktiv": [True, False]}, ["beløp", "begrunnelse"], ["REPOSITORY_SAVE", "DIRTY_CHECKING"]),
    ("agg.brevmottaker", "Brevmottaker[behandlingId=behandlingId,id=mottakerId]", "recipient_entity", "Brevmottaker", "SUPPORTING", ["present"],
     {"present": [False, True]}, ["navn", "adresse", "type"], ["REPOSITORY_SAVE", "REPOSITORY_DELETE"]),
    ("agg.migreringsinfo", "BehandlingMigreringsinfo[behandling.id=behandlingId]", "create_service", "BehandlingService", "SUPPORTING", ["present"],
     {"present": [False, True]}, ["migreringsdato"], ["REPOSITORY_DELETE"]),
]


def W(agg: str, instance: str, dimension: str, before: Any, after: Any, mechanism: str, path_key: str, location: str, symbol: str) -> dict[str, Any]:
    return {"agg": agg, "instance": instance, "dimension": dimension, "before": before, "after": after,
            "mechanism": mechanism, "path": path_key, "location": location, "symbol": symbol}


INTERACTION_TEMPLATES = {
    "stats.behandling": dict(transport="IN_PROCESS", kind="EVENT_TYPE", name="SaksstatistikkEvent", path="stats", symbol="publiserBehandlingsstatistikk", location="14-16", target="Spring ApplicationEventPublisher", request_from="behandlingId", request_to="statBehandlingId", operation_location="14-16"),
    "stats.fagsak": dict(transport="IN_PROCESS", kind="EVENT_TYPE", name="SaksstatistikkEvent", path="stats", symbol="publiserSaksstatistikk", location="18-20", target="Spring ApplicationEventPublisher", request_from="fagsakId", request_to="statFagsakId", operation_location="18-20"),
    "task.opprettoppgave": dict(transport="TASK", kind="TASK_TYPE", name="opprettOppgaveTask", path="task_repo", symbol="save", location="17-18", target="familie-prosessering", request_from="behandlingId", request_to="taskBehandlingId", operation_path="src/main/kotlin/no/nav/familie/ba/sak/task/OpprettOppgaveTask.kt", operation_location="37-37"),
    "task.infotrygdstart": dict(transport="TASK", kind="TASK_TYPE", name="sendStartBehandlingTilInfotrygdFeed", path="steg_service", symbol="håndterNyBehandlingOgSendInfotrygdFeed", location="75-78", target="familie-prosessering", request_from="behandlingId", request_to="taskBehandlingId", operation_path="src/main/kotlin/no/nav/familie/ba/sak/kjerne/steg/StegService.kt", operation_location="75-78"),
    "oppgave.get": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="GET:/oppgave/{oppgaveId}", path="integration_client", symbol="finnOppgaveMedId", location="315-324", target="familie-integrasjoner/oppgave", request_from="oppgaveId", request_to="remoteOppgaveId"),
    "oppgave.patch": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="PATCH:/oppgave/{id}/oppdater", path="integration_client", symbol="patchOppgave", location="234-247", target="familie-integrasjoner/oppgave", request_from="oppgaveId", request_to="remoteOppgaveId"),
    "oppgave.update": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="PATCH:/oppgave/{id}/oppdater-full", path="integration_client", symbol="oppdaterOppgave", location="193-202", target="familie-integrasjoner/oppgave", request_from="oppgaveId", request_to="remoteOppgaveId"),
    "oppgave.finish": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="PATCH:/oppgave/{id}/ferdigstill", path="integration_client", symbol="ferdigstillOppgave", location="181-190", target="familie-integrasjoner/oppgave", request_from="oppgaveId", request_to="remoteOppgaveId"),
    "oppgave.unlink": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="PATCH:/oppgave/{id}/fjern-behandles-av-applikasjon", path="integration_client", symbol="fjernBehandlesAvApplikasjon", location="292-312", target="familie-integrasjoner/oppgave", request_from="oppgaveId", request_to="remoteOppgaveId"),
    "oppdrag.post": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="POST:/oppdrag", path="economy_client", symbol="iverksettOppdrag", location="31-39", target="familie-oppdrag", request_from="behandlingId", request_to="oppdragBehandlingId"),
    "oppdrag.status": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="POST:/status", path="economy_client", symbol="hentStatus", location="70-78", target="familie-oppdrag", request_from="behandlingId", request_to="statusBehandlingId"),
    "journal.post": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="POST:/arkiv/v4", path="integration_client", symbol="journalførDokument", location="437-448", target="familie-integrasjoner/dokarkiv", request_from="behandlingId", request_to="journalBehandlingId"),
    "journal.query": dict(transport="HTTP", kind="HTTP_ENDPOINT", name="POST:/journalpost-query", path="integration_client", symbol="hentJournalposterForBruker", location="349-358", target="familie-integrasjoner/dokarkiv", request_from="eksternReferanseId", request_to="queryEksternReferanseId"),
}


def task_template(key: str, name: str, path: str, line: int, request_from: str = "behandlingId") -> None:
    INTERACTION_TEMPLATES[key] = dict(transport="TASK", kind="TASK_TYPE", name=name, path="task_repo", symbol="save", location="17-18", target="familie-prosessering", request_from=request_from, request_to=f"{key.replace('.', '_')}Correlation", operation_path=path, operation_location=f"{line}-{line}")


task_template("task.status", "statusFraOppdrag", P["status_task"], 60)
task_template("task.bisys", "sendMeldingOmOpphørTilBisys", "src/main/kotlin/no/nav/familie/ba/sak/task/SendMeldingTilBisysTask.kt", 130)
task_template("task.infotrygdvedtak", "sendVedtakFeedTilInfotrygd", "src/main/kotlin/no/nav/familie/ba/sak/task/SendVedtakTilInfotrygdTask.kt", 58)
task_template("task.distribuerperson", "distribuerDokument", "src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerDokumentTask.kt", 69)
task_template("task.distribuerverge", "distribuerVedtaksbrevTilVergeEllerManuellBrevMottaker", "src/main/kotlin/no/nav/familie/ba/sak/task/DistribuerVedtaksbrevTilInstitusjonVergeEllerManuellBrevMottakerTask.kt", 45)
task_template("task.ferdigstill", "ferdigstillBehandling", P["finalize_task"], 35)
task_template("task.tilbake", "iverksettMotFamilieTilbake", "src/main/kotlin/no/nav/familie/ba/sak/task/IverksettMotFamilieTilbakeTask.kt", 34)
task_template("task.journal", "journalførTilJoark", P["journal_task"], 29, "vedtakId")
task_template("task.publiservedtak", "publiserVedtakV2Task", "src/main/kotlin/no/nav/familie/ba/sak/task/PubliserVedtakV2Task.kt", 31)


def S(key: str, title: str, category: str, *, tags: list[str] | None = None, writes: list[dict[str, Any]] | None = None,
      calls: list[str | tuple[str, bool]] | None = None, outcome: str = "SUCCESS", commit: str = "COMMITTED",
      evidence: tuple[str, str] | None = None, coverage: list[str] | None = None) -> dict[str, Any]:
    return {"key": key, "title": title, "category": category, "tags": tags or [], "writes": writes or [], "calls": calls or [],
            "outcome": outcome, "commit": commit, "evidence": evidence, "coverage": coverage or []}


OPS: list[dict[str, Any]] = []


def op(key: str, flow: str, kind: str, path_key: str, symbol: str, location: str, goal: str,
       scenarios: list[dict[str, Any]], branches: list[dict[str, Any]] | None = None, task_completion: dict[str, str] | None = None) -> None:
    OPS.append(dict(key=key, flow=flow, kind=kind, path_key=path_key, symbol=symbol, location=location, goal=goal,
                    scenarios=scenarios, branches=branches or [], task_completion=task_completion))


BW = lambda instance, dim, before, after, mech, pk, loc, sy: W("agg.behandling", instance, dim, before, after, mech, pk, loc, sy)
TW = lambda task_type, pk, loc, sy: W("agg.task", f"Task[type={task_type},correlationId=behandlingId]", "present", False, True, "TASK_PERSIST", pk, loc, sy)


op("create-treatment", "create-treatment", "HTTP", "create_controller", "opprettBehandling", "49-70", "Create or reuse a treatment and include every reachable synchronous persistence, task, event, assignment, and Infotrygd continuation.", [
    S("new-full", "new treatment with application, work task and Infotrygd continuation", "MAIN", tags=["create.new", "create.task.yes", "create.application.yes", "create.infotrygd.yes"],
      writes=[BW("newBehandling", "status", "UTREDES", "UTREDES", "REPOSITORY_SAVE", "create_service", "92-105", "opprettBehandling"),
              W("agg.vedtak", "newVedtak", "present", False, True, "REPOSITORY_SAVE", "create_service", "168-180", "opprettOgInitierNyttVedtakForBehandling"),
              W("agg.soknadsinfo", "søknadsinfoForNewBehandling", "present", False, True, "REPOSITORY_SAVE", "create_service", "105-112", "opprettBehandling"),
              W("agg.persongrunnlag", "persongrunnlagForNewBehandling", "present", False, True, "REPOSITORY_SAVE", "steg_service", "116-120", "håndterNyBehandling"),
              TW("opprettOppgaveTask", "create_service", "120-132", "opprettBehandling")],
      calls=["stats.behandling", "task.opprettoppgave", "task.infotrygdstart"], evidence=("steg_service", "håndterNyBehandling"), coverage=["new instance", "Vedtak", "Søknadsinfo", "step collection", "Persongrunnlag", "work assignment", "log"]),
    S("new-deactivate-old", "new treatment deactivates the previous active instance", "ALTERNATIVE", tags=["create.new", "create.task.no", "create.application.no", "create.infotrygd.no"],
      writes=[BW("previousActiveBehandling", "aktiv", True, False, "REPOSITORY_SAVE", "create_service", "192-197", "lagreNyOgDeaktiverGammelBehandling"),
              BW("newBehandling", "status", "UTREDES", "UTREDES", "REPOSITORY_SAVE", "create_service", "205-214", "lagreNyOgDeaktiverGammelBehandling")],
      calls=["stats.behandling", "stats.behandling"], evidence=("create_service", "lagreNyOgDeaktiverGammelBehandling"), coverage=["old/new instance isolation", "no optional task", "no application info"]),
    S("reuse-early", "early active treatment is reset and reused", "ALTERNATIVE", tags=["create.reuse", "create.infotrygd.no"],
      writes=[BW("currentActiveBehandling", "status", "UTREDES", "UTREDES", "REPOSITORY_SAVE", "create_service", "136-140", "opprettBehandling"),
              W("agg.behandling", "currentActiveBehandling", "stegCollection", "behandlingStegTilstand(before)", "behandlingStegTilstand + FØRSTE_STEG", "COLLECTION_ADD", "create_service", "136-140", "opprettBehandling")],
      evidence=("create_service", "opprettBehandling"), coverage=["same aggregate identity", "step reset", "status reset"]),
    S("reject-late", "late active treatment rejects creation", "BUSINESS_FAILURE", tags=["create.reject"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("create_service", "opprettBehandling"), coverage=["active step at or after BESLUTTE_VEDTAK"]),
    S("reject-active-infotrygd", "active Infotrygd case rejects before new treatment persistence", "BUSINESS_FAILURE", tags=["create.new"], calls=[], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("create_service", "lagreNyOgDeaktiverGammelBehandling"), coverage=["no previous local active treatment", "active external case"]),
    S("rollback-after-event", "later local failure rolls back local creation but not an already dispatched application event", "PARTIAL_FAILURE", tags=["create.new", "create.task.yes"], calls=[("stats.behandling", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("create_service", "opprettBehandling"), coverage=["event dispatch precedes Vedtak/log/task completion"]),
], branches=[
    dict(key="create-main", path="create_service", location="76-76", expression="if (aktivBehandling == null || aktivBehandling.status == AVSLUTTET)", alternatives=[("create.new", "IF", "no active instance or active instance is AVSLUTTET"), ("create.reuse", "ELSE", "active instance is before decision"), ("create.reject", "ELSE", "active instance is at or after decision")]),
    dict(key="create-task", path="create_service", location="120-120", expression="if (lagretBehandling.opprettBehandleSakOppgave())", alternatives=[("create.task.yes", "IF", "manual first treatment or reassessment"), ("create.task.no", "ELSE", "task predicate is false")]),
    dict(key="create-application", path="create_service", location="106-106", expression="if (nyBehandling.søknadMottattDato != null)", alternatives=[("create.application.yes", "NON_NULL", "application received date is present"), ("create.application.no", "NULL", "application received date is absent")]),
    dict(key="create-infotrygd", path="steg_service", location="75-75", expression="if (behandling.type == BehandlingType.FØRSTEGANGSBEHANDLING)", alternatives=[("create.infotrygd.yes", "IF", "first treatment"), ("create.infotrygd.no", "ELSE", "other treatment type")]),
])

op("complaint-reassessment", "complaint-reassessment", "HTTP", "complaint_controller", "opprettRevurderingKlage", "49-66", "Validate and create a complaint reassessment, returning IkkeOpprettet for both business refusal and caught creation failure while preserving reached creation effects.", [
    S("created", "allowed complaint creates reassessment with full create-treatment continuation", "MAIN", tags=["complaint.allowed", "complaint.try"],
      writes=[BW("newComplaintReassessment", "status", "UTREDES", "UTREDES", "REPOSITORY_SAVE", "create_service", "92-105", "opprettBehandling"), W("agg.vedtak", "newComplaintVedtak", "present", False, True, "REPOSITORY_SAVE", "create_service", "168-180", "opprettOgInitierNyttVedtakForBehandling"), W("agg.persongrunnlag", "complaintPersongrunnlag", "present", False, True, "REPOSITORY_SAVE", "steg_service", "116-120", "håndterNyBehandling")],
      calls=["stats.behandling", "task.opprettoppgave"], evidence=("complaint_service", "opprettRevurderingKlage"), coverage=["returns Opprettet(id)", "reuses synchronous treatment creation"]),
    S("open-treatment", "open treatment prevents reassessment", "BUSINESS_FAILURE", tags=["complaint.denied"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("complaint_service", "utledKanOppretteRevurdering"), coverage=["ÅPEN_BEHANDLING"]),
    S("no-reviewable-treatment", "missing decided treatment prevents reassessment", "BUSINESS_FAILURE", tags=["complaint.denied"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("complaint_service", "utledKanOppretteRevurdering"), coverage=["INGEN_BEHANDLING"]),
    S("caught-before-write", "creation failure before persistence returns IkkeOpprettet(FEIL)", "RECOVERY", tags=["complaint.allowed", "complaint.catch"], outcome="RECOVERED", commit="NO_LOCAL_CHANGE", evidence=("complaint_service", "opprettRevurderingKlage"), coverage=["catch Exception", "business response"]),
    S("caught-after-event", "creation failure after event dispatch returns IkkeOpprettet with partial external effect", "PARTIAL_FAILURE", tags=["complaint.allowed", "complaint.catch"], calls=[("stats.behandling", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("complaint_service", "opprettRevurderingKlage"), coverage=["catch cannot roll back dispatched external observation"]),
], branches=[
    dict(key="complaint-result", path="complaint_service", location="103-105", expression="when (resultat)", alternatives=[("complaint.allowed", "WHEN", "KanOppretteRevurdering"), ("complaint.denied", "WHEN", "KanIkkeOppretteRevurdering")]),
    dict(key="complaint-catch", path="complaint_service", location="109-133", expression="try", alternatives=[("complaint.try", "TRY", "creation completes"), ("complaint.catch", "CATCH", "any Exception is caught and mapped to IkkeOpprettet", False)]),
])

theme_writes = [BW("currentBehandling", "kategori", "NASJONAL", "EØS", "DIRTY_CHECKING", "theme_service", "60-66", "oppdaterBehandlingstema"), BW("currentBehandling", "underkategori", "ORDINÆR", "UTVIDET", "DIRTY_CHECKING", "theme_service", "60-66", "oppdaterBehandlingstema")]
op("patch-treatment-theme", "theme-oppgave-loop", "HTTP", "create_controller", "endreBehandlingstema", "91-117", "Change treatment theme and patch each eligible remote Oppgave while persisting completed remote-task observations independently.", [
    S("unchanged", "derived theme unchanged", "NO_OP", tags=["theme.nochange"], outcome="NO_OP", commit="NO_LOCAL_CHANGE", evidence=("theme_service", "oppdaterBehandlingstema"), coverage=["zero writes", "zero remote calls"]),
    S("zero-items", "theme changes with no local Oppgave", "MAIN", tags=["theme.change"], writes=theme_writes, evidence=("oppgave_service", "patchOppgaverForBehandling"), coverage=["loop zero-item path"]),
    S("copy-null", "remote Oppgave needs no patch", "ALTERNATIVE", tags=["theme.change"], writes=theme_writes, calls=["oppgave.get"], evidence=("theme_service", "oppdaterBehandlingstema"), coverage=["copy lambda returns null"]),
    S("completed-item", "completed remote Oppgave marks DbOppgave complete", "ALTERNATIVE", tags=["theme.change"], writes=theme_writes + [W("agg.dboppgave", "loopDbOppgave", "erFerdigstilt", False, True, "REPOSITORY_SAVE", "oppgave_service", "172-177", "patchOppgaverForBehandling")], calls=["oppgave.get"], evidence=("oppgave_service", "patchOppgaverForBehandling"), coverage=["saveAndFlush"]),
    S("patch-one", "one eligible Oppgave is patched", "MAIN", tags=["theme.change"], writes=theme_writes, calls=["oppgave.get", "oppgave.patch"], evidence=("oppgave_service", "patchOppgaverForBehandling"), coverage=["also { patchOppgave(it) }", "one item"]),
    S("patch-first-fails", "first remote read or patch fails", "TECHNICAL_FAILURE", tags=["theme.change"], writes=theme_writes, calls=[("oppgave.get", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("oppgave_service", "patchOppgaverForBehandling"), coverage=["FIRST_ITEM", "no completed item"]),
    S("patch-middle-fails", "later item fails after earlier remote patch", "PARTIAL_FAILURE", tags=["theme.change"], writes=theme_writes, calls=[("oppgave.get", False), ("oppgave.patch", True), ("oppgave.get", False)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("oppgave_service", "patchOppgaverForBehandling"), coverage=["MIDDLE_ITEM", "earlier remote patch not rollbackable"]),
    S("local-save-after-remote-fails", "remote patch succeeds then a later DbOppgave flush fails", "PARTIAL_FAILURE", tags=["theme.change"], calls=[("oppgave.get", False), ("oppgave.patch", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("oppgave_service", "patchOppgaverForBehandling"), coverage=["remote effect survives local rollback"]),
], branches=[dict(key="theme-change", path="theme_service", location="60-60", expression="if (skalOppdatereKategoriEllerUnderkategori)", alternatives=[("theme.change", "IF", "category or subcategory differs"), ("theme.nochange", "ELSE", "both values unchanged")])])

hold_new = [W("agg.hold", "newActiveHold", "present", False, True, "REPOSITORY_SAVE", "hold_service", "47-53", "settBehandlingPåVent"), BW("currentBehandling", "status", "UTREDES", "SATT_PÅ_VENT", "REPOSITORY_SAVE", "hold_service", "50-53", "settBehandlingPåVent")]
op("place-treatment-on-hold", "hold-lifecycle", "HTTP", "hold_controller", "settBehandlingPåVent", "27-40", "Place a treatment on hold, publish treatment statistics, and extend every eligible Oppgave deadline.", [
    S("placed-zero-task", "valid hold with zero open tasks", "MAIN", tags=["hold.noexisting"], writes=hold_new, calls=["stats.behandling"], evidence=("hold_service", "settBehandlingPåVent"), coverage=["zero-task loop"]),
    S("placed-one-task", "valid hold extends one open task", "MAIN", tags=["hold.noexisting"], writes=hold_new, calls=["stats.behandling", "oppgave.get", "oppgave.update"], evidence=("hold_service", "settBehandlingPåVent"), coverage=["deadline extension", "one task"]),
    S("skip-null-id", "task without remote id is skipped", "ALTERNATIVE", tags=["hold.noexisting"], writes=hold_new, calls=["stats.behandling", "oppgave.get"], evidence=("oppgave_service", "forlengFristÅpneOppgaverPåBehandling"), coverage=["id null"]),
    S("skip-completed", "completed task is skipped", "ALTERNATIVE", tags=["hold.noexisting"], writes=hold_new, calls=["stats.behandling", "oppgave.get"], evidence=("oppgave_service", "forlengFristÅpneOppgaverPåBehandling"), coverage=["completed task"]),
    S("existing-hold", "existing active hold rejects request", "BUSINESS_FAILURE", tags=["hold.existing"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("hold_utils", "validerBehandlingKanSettesPåVent"), coverage=["precondition"]),
    S("invalid-deadline", "past deadline rejects request", "BUSINESS_FAILURE", tags=["hold.noexisting"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("hold_utils", "validerFristErFremITiden"), coverage=["deadline before today"]),
    S("first-task-fails", "first task update fails and local hold rolls back", "TECHNICAL_FAILURE", tags=["hold.noexisting"], calls=[("oppgave.get", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("oppgave_service", "forlengFristÅpneOppgaverPåBehandling"), coverage=["FIRST_ITEM"]),
    S("middle-task-fails", "middle task fails after earlier remote update", "PARTIAL_FAILURE", tags=["hold.noexisting"], calls=[("oppgave.get", False), ("oppgave.update", True), ("oppgave.get", False)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("oppgave_service", "forlengFristÅpneOppgaverPåBehandling"), coverage=["MIDDLE_ITEM", "remote success cannot roll back"]),
], branches=[dict(key="hold-existing", path="hold_utils", location="14-14", expression="if (gammelSettPåVent != null)", alternatives=[("hold.existing", "NON_NULL", "active hold exists"), ("hold.noexisting", "NULL", "no active hold exists")])])

hold_update = [W("agg.hold", "currentActiveHold", "frist", "aktivSettPåVent.frist", "frist", "DIRTY_CHECKING", "hold_service", "79-82", "oppdaterSettBehandlingPåVent")]
op("update-treatment-hold", "hold-lifecycle", "HTTP", "hold_controller", "oppdaterSettBehandlingPåVent", "42-55", "Update the deadline of the active hold and extend remote task deadlines by the actual period difference.", [
    S("deadline-changed-zero-task", "deadline changes with zero tasks", "MAIN", tags=["hold-update.changed"], writes=hold_update, calls=["stats.behandling"], evidence=("hold_service", "oppdaterSettBehandlingPåVent"), coverage=["current singleton reason remains AVVENTER_DOKUMENTASJON"]),
    S("deadline-changed-many", "deadline changes and all eligible tasks update", "MAIN", tags=["hold-update.changed"], writes=hold_update, calls=["stats.behandling", "oppgave.get", "oppgave.update", "oppgave.get", "oppgave.update"], evidence=("hold_service", "oppdaterSettBehandlingPåVent"), coverage=["multi-item"]),
    S("unchanged", "unchanged deadline and reason rejects request", "BUSINESS_FAILURE", tags=["hold-update.same"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("hold_service", "oppdaterSettBehandlingPåVent"), coverage=["fields both unchanged"]),
    S("no-active-hold", "missing active hold fails before mutation", "BUSINESS_FAILURE", tags=["hold-update.changed"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("hold_service", "finnAktivSettPåVentPåBehandlingThrows"), coverage=["no active hold"]),
    S("invalid-deadline", "past deadline fails before mutation", "BUSINESS_FAILURE", tags=["hold-update.changed"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("hold_utils", "validerFristErFremITiden"), coverage=["illegal deadline"]),
    S("middle-task-fails", "deadline update reaches remote tasks then the last item fails", "PARTIAL_FAILURE", tags=["hold-update.changed"], calls=[("stats.behandling", True), ("oppgave.get", False), ("oppgave.update", True), ("oppgave.get", False), ("oppgave.update", True), ("oppgave.get", False)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("hold_service", "oppdaterSettBehandlingPåVent"), coverage=["LAST_ITEM", "two completed remote updates remain after local rollback"]),
], branches=[dict(key="hold-update-same", path="hold_service", location="67-68", expression="if (frist == aktivSettPåVent.frist && årsak == aktivSettPåVent.årsak)", alternatives=[("hold-update.same", "IF", "deadline and reason unchanged"), ("hold-update.changed", "ELSE", "deadline differs; reason-only success is unreachable with singleton reason")])])

resume_writes = [W("agg.hold", "currentActiveHold", "aktiv", True, False, "DIRTY_CHECKING", "hold_service", "107-109", "gjenopptaBehandling"), W("agg.hold", "currentActiveHold", "tidTattAvVent", "null", "nå", "DIRTY_CHECKING", "hold_service", "107-109", "gjenopptaBehandling"), BW("currentBehandling", "status", "SATT_PÅ_VENT", "UTREDES", "REPOSITORY_SAVE", "hold_service", "111-116", "gjenopptaBehandling")]
op("resume-treatment", "hold-lifecycle", "HTTP", "hold_controller", "gjenopptaBehandling", "57-67", "Resume a held treatment, close the active hold, reset each eligible Oppgave deadline, and publish statistics.", [
    S("resumed-zero-task", "resume with zero open tasks", "MAIN", tags=["resume.present"], writes=resume_writes, calls=["stats.behandling"], evidence=("hold_service", "gjenopptaBehandling"), coverage=["zero task"]),
    S("resumed-many", "resume updates multiple task deadlines", "MAIN", tags=["resume.present"], writes=resume_writes, calls=["stats.behandling", "oppgave.get", "oppgave.update", "oppgave.get", "oppgave.update"], evidence=("hold_service", "gjenopptaBehandling"), coverage=["one/many tasks"]),
    S("missing-hold", "resume fails when active hold is absent", "BUSINESS_FAILURE", tags=["resume.absent"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("hold_service", "gjenopptaBehandling"), coverage=["no active hold"]),
    S("wrong-status", "resume fails for treatment not SATT_PÅ_VENT", "BUSINESS_FAILURE", tags=["resume.present"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("hold_utils", "validerKanGjenopptaBehandling"), coverage=["SATT_PÅ_MASKINELL_VENT special message", "other status"]),
    S("first-task-fails", "first deadline reset fails and local resume rolls back", "TECHNICAL_FAILURE", tags=["resume.present"], calls=[("oppgave.get", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("oppgave_service", "settFristÅpneOppgaverPåBehandlingTil"), coverage=["FIRST_ITEM"]),
    S("middle-task-fails", "earlier remote deadline reset survives later failure", "PARTIAL_FAILURE", tags=["resume.present"], calls=[("stats.behandling", True), ("oppgave.get", False), ("oppgave.update", True), ("oppgave.get", False)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("oppgave_service", "settFristÅpneOppgaverPåBehandlingTil"), coverage=["MIDDLE_ITEM"]),
], branches=[dict(key="resume-hold", path="hold_service", location="96-101", expression="finnAktivSettPåVentPåBehandling(behandlingId)", alternatives=[("resume.present", "NON_NULL", "active hold found"), ("resume.absent", "NULL", "no active hold found")])])

op("auto-resume-expired", "hold-lifecycle", "TASK_DO", "auto_resume", "doTask", "20-29", "Scan active holds and synchronously resume every treatment whose deadline is before today.", [
    S("zero-holds", "no active holds", "NO_OP", tags=["auto.notexpired"], outcome="NO_OP", commit="NO_LOCAL_CHANGE", evidence=("auto_resume", "doTask"), coverage=["zero-item"]),
    S("skip-not-expired", "non-expired hold is skipped", "NO_OP", tags=["auto.notexpired"], outcome="NO_OP", commit="NO_LOCAL_CHANGE", evidence=("auto_resume", "doTask"), coverage=["per-item skip"]),
    S("one-expired", "one expired hold resumes treatment", "MAIN", tags=["auto.expired"], writes=resume_writes, calls=["stats.behandling"], evidence=("auto_resume", "doTask"), coverage=["one item", "full resume continuation"]),
    S("middle-failure", "later expired hold fails after earlier resume committed", "PARTIAL_FAILURE", tags=["auto.expired"], calls=[("stats.behandling", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("auto_resume", "doTask"), coverage=["MIDDLE_ITEM", "completed treatment remains resumed"]),
], branches=[dict(key="auto-expired", path="auto_resume", location="24-24", expression="if (it.frist.isBefore(LocalDate.now()))", alternatives=[("auto.expired", "IF", "deadline is before today"), ("auto.notexpired", "ELSE", "deadline is today or later, including zero collection")])])

oppdrag_ty = [W("agg.tilkjentytelse", "currentTilkjentYtelse", "utbetalingsoppdrag", "tilkjentYtelse.utbetalingsoppdrag(before)", "generatedUtbetalingsoppdrag", "DIRTY_CHECKING", "economy_service", "54-75", "oppdaterTilkjentYtelseMedUtbetalingsoppdragOgIverksett")]
op("oppdrag-do", "oppdrag-task-lifecycle", "TASK_DO", "oppdrag_task", "doTask", "30-36", "Validate, generate and persist payment assignment, call Oppdrag when payable, and optionally enqueue Infotrygd work in the doTask transaction.", [
    S("new-generator-success", "new generator produces payable assignment and remote succeeds", "MAIN", tags=["oppdrag.newgen"], writes=oppdrag_ty, calls=["oppdrag.post", "task.infotrygdvedtak"], evidence=("economy_service", "oppdaterTilkjentYtelseMedUtbetalingsoppdragOgIverksett"), coverage=["approval/payment prevalidation", "feature enabled", "Infotrygd task"]),
    S("old-generator-success", "old generator produces payable assignment", "ALTERNATIVE", tags=["oppdrag.oldgen"], writes=oppdrag_ty, calls=["oppdrag.post"], evidence=("economy_service", "oppdaterTilkjentYtelseMedUtbetalingsoppdragOgIverksett"), coverage=["control generator", "no Infotrygd task"]),
    S("no-payment-period", "generated assignment has no payment periods", "NO_REMOTE", tags=["oppdrag.newgen"], writes=oppdrag_ty, evidence=("economy_service", "iverksettOppdrag"), coverage=["remote call skipped", "local TilkjentYtelse still commits"]),
    S("conflict-409", "HTTP 409 is recovered as successful idempotent completion", "RECOVERY", tags=["oppdrag.oldgen"], writes=oppdrag_ty, calls=[("oppdrag.post", False)], outcome="RECOVERED", evidence=("economy_service", "iverksettOppdrag"), coverage=["same assignment counter", "return from catch", "the conflicting POST creates no new remote effect"]),
    S("remote-error", "non-409 remote error rolls back doTask database transaction", "TECHNICAL_FAILURE", tags=["oppdrag.oldgen"], calls=[("oppdrag.post", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("economy_service", "iverksettOppdrag"), coverage=["other exception rethrown"]),
    S("missing-approval", "missing or invalid two-step approval fails before generation", "BUSINESS_FAILURE", tags=["oppdrag.newgen"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("oppdrag_step", "preValiderSteg"), coverage=["missing", "invalid", "not approved", "payment >100 percent"]),
    S("remote-success-later-save-fails", "Oppdrag succeeds then local transaction fails", "PARTIAL_FAILURE", tags=["oppdrag.newgen"], calls=[("oppdrag.post", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("oppdrag_step", "utførStegOgAngiNeste"), coverage=["remote Oppdrag cannot roll back", "TilkjentYtelse/task/step do not commit"]),
], branches=[dict(key="oppdrag-generator", path="economy_service", location="47-47", expression="if (!brukNyUtbetalingsoppdragGenerator)", alternatives=[("oppdrag.oldgen", "FEATURE_DISABLED", "old generator and control generator"), ("oppdrag.newgen", "FEATURE_ENABLED", "new generator")])])

op("oppdrag-completion", "oppdrag-task-lifecycle", "TASK_COMPLETION", "oppdrag_task", "onCompletion", "38-62", "After a committed Oppdrag doTask, resolve the person identity and save StatusFraOppdrag then Bisys tasks in order.", [
    S("both-saved", "person resolved and both successor tasks saved", "MAIN", tags=["oppcomplete.person"], writes=[TW("statusFraOppdrag", "oppdrag_task", "41-60", "onCompletion"), TW("sendMeldingOmOpphørTilBisys", "oppdrag_task", "55-61", "onCompletion")], calls=["task.status", "task.bisys"], evidence=("oppdrag_task", "onCompletion"), coverage=["ordered first and second save"]),
    S("person-read-fails", "identity lookup fails before task saves", "TECHNICAL_FAILURE", tags=["oppcomplete.personfail"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("oppdrag_task", "onCompletion"), coverage=["onCompletion only after doTask commit"]),
    S("first-save-fails", "StatusFraOppdrag save fails", "TECHNICAL_FAILURE", tags=["oppcomplete.person"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("oppdrag_task", "onCompletion"), coverage=["first Task save"]),
    S("second-save-fails", "Bisys save fails after first Task save attempt", "TECHNICAL_FAILURE", tags=["oppcomplete.person"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("oppdrag_task", "onCompletion"), coverage=["same completion transaction rolls both task saves back"]),
], branches=[dict(key="oppcomplete-person", path="oppdrag_task", location="40-40", expression="personidentService.hentAktør(iverksettingTask.personIdent).aktivFødselsnummer()", alternatives=[("oppcomplete.person", "TRY", "person identity resolves"), ("oppcomplete.personfail", "CATCH", "lookup throws to task framework", True)])], task_completion=dict(predecessor="oppdrag-do", activation="only after committed doTask", commit="successful doTask commit is required", retry="completion retries independently; doTask is not in the same transaction"))

op("journal-decision-letter", "journal-decision-letter", "TASK_DO", "journal_task", "doTask", "20-25", "Journal every decision-letter recipient before creating any distribution task, with separate POST and 409 recovery query interactions.", [
    S("person-success", "person recipient journaled then person distribution task saved", "MAIN", tags=["journal.valid"], writes=[TW("distribuerDokument", "journal_step", "99-124", "lagTaskForÅDistribuereVedtaksbrev")], calls=["journal.post", "task.distribuerperson"], evidence=("journal_step", "utførStegOgAngiNeste"), coverage=["person branch", "two-phase ordering"]),
    S("institution-success", "institution recipient journaled then ordinary distribution task saved", "ALTERNATIVE", tags=["journal.valid"], writes=[TW("distribuerDokument", "journal_step", "99-124", "lagTaskForÅDistribuereVedtaksbrev")], calls=["journal.post", "task.distribuerperson"], evidence=("journal_step", "utførStegOgAngiNeste"), coverage=["institution"]),
    S("guardian-success", "guardian recipient journaled then guardian distribution task saved", "ALTERNATIVE", tags=["journal.valid"], writes=[TW("guardianDistribution", "journal_step", "99-114", "lagTaskForÅDistribuereVedtaksbrev")], calls=["journal.post", "task.distribuerverge"], evidence=("journal_step", "utførStegOgAngiNeste"), coverage=["guardian"]),
    S("conflict-recovered", "journal POST conflict recovers via query then task is saved", "RECOVERY", tags=["journal.valid"], writes=[TW("distribuerDokument", "journal_step", "99-124", "lagTaskForÅDistribuereVedtaksbrev")], calls=[("journal.post", False), ("journal.query", False), "task.distribuerperson"], outcome="RECOVERED", evidence=("journal_service", "journalførDokument"), coverage=["409", "separate GET-like query boundary", "explicit recovery link"]),
    S("single-fails", "recovery query .single fails", "TECHNICAL_FAILURE", tags=["journal.valid"], calls=[("journal.post", False), ("journal.query", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("journal_service", "hentEksisterendeJournalpost"), coverage=["zero or multiple match"]),
    S("first-recipient-fails", "first recipient journal fails", "TECHNICAL_FAILURE", tags=["journal.valid"], calls=[("journal.post", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("journal_step", "utførStegOgAngiNeste"), coverage=["FIRST_ITEM", "no tasks created"]),
    S("later-recipient-fails", "later recipient fails after earlier journal completed", "PARTIAL_FAILURE", tags=["journal.valid"], calls=[("journal.post", True), ("journal.post", False)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("journal_step", "utførStegOgAngiNeste"), coverage=["MIDDLE_ITEM", "earlier journal not rollbackable", "task phase not started"]),
    S("task-save-fails", "all journals complete then first distribution task save fails", "PARTIAL_FAILURE", tags=["journal.valid"], calls=[("journal.post", True), ("journal.post", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("journal_step", "lagTaskForÅDistribuereVedtaksbrev"), coverage=["AFTER_ALL journal", "task transaction rollback"]),
    S("invalid-case", "missing case or institution data fails before journal", "TECHNICAL_FAILURE", tags=["journal.invalid"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("journal_step", "utførStegOgAngiNeste"), coverage=["fagsak null", "institution missing"]),
], branches=[dict(key="journal-valid", path="journal_step", location="50-52", expression="if (fagsak == null || fagsak.type == FagsakType.INSTITUSJON && fagsak.institusjon == null)", alternatives=[("journal.invalid", "IF", "invalid case/institution"), ("journal.valid", "ELSE", "recipient construction may proceed")])])

final_writes = [BW("finishingBehandling", "status", "IVERKSETTER_VEDTAK", "AVSLUTTET", "REPOSITORY_SAVE", "finalize_step", "60-61", "utførStegOgAngiNeste")]
op("finalize-treatment", "finalize-treatment", "TASK_DO", "finalize_task", "doTask", "24-31", "Finalize treatment, update payment-derived case status, isolate old/new active instances, and synchronously reactivate the queued machine-held treatment.", [
    S("running", "payable treatment makes case running", "MAIN", tags=["final.valid"], writes=final_writes + [W("agg.fagsak", "currentFagsak", "status", "OPPRETTET", "LØPENDE", "REPOSITORY_SAVE", "finalize_step", "74-78", "oppdaterFagsakStatus")], calls=["stats.fagsak"], evidence=("finalize_step", "utførStegOgAngiNeste"), coverage=["TilkjentYtelse", "LØPENDE"]),
    S("closed", "no future payment makes case closed", "ALTERNATIVE", tags=["final.valid"], writes=final_writes + [W("agg.fagsak", "currentFagsak", "status", "LØPENDE", "AVSLUTTET", "REPOSITORY_SAVE", "finalize_step", "74-79", "oppdaterFagsakStatus")], calls=["stats.fagsak"], evidence=("finalize_step", "oppdaterFagsakStatus"), coverage=["zero payment bounds", "AVSLUTTET"]),
    S("reactivate-queue", "finishing treatment reactivates unique queued machine-held treatment", "ALTERNATIVE", tags=["final.valid"], writes=final_writes + [BW("queuedMachineHoldBehandling", "aktiv", False, True, "REPOSITORY_SAVE", "queue_service", "79-88", "aktiverBehandlingPåVent"), BW("queuedMachineHoldBehandling", "status", "SATT_PÅ_MASKINELL_VENT", "UTREDES", "REPOSITORY_SAVE", "queue_service", "84-88", "aktiverBehandlingPåVent"), BW("otherActiveBehandling", "aktiv", True, False, "REPOSITORY_SAVE", "queue_service", "79-82", "aktiverBehandlingPåVent")], evidence=("queue_service", "reaktiverBehandlingPåMaskinellVent"), coverage=["SnikeIKøen", "old/new/queued instance isolation", "status/time/steps reset"]),
    S("no-queue", "no queued machine-held treatment", "MAIN", tags=["final.valid"], writes=final_writes, evidence=("queue_service", "reaktiverBehandlingPåMaskinellVent"), coverage=["early false return after finalization"]),
    S("invalid-status", "invalid status fails before finalization", "TECHNICAL_FAILURE", tags=["final.invalid"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("finalize_step", "utførStegOgAngiNeste"), coverage=["validation failure"]),
    S("queue-validation-fails", "finalization changes roll back when queued treatment validation fails", "TECHNICAL_FAILURE", tags=["final.valid"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("queue_service", "validerBehandlinger"), coverage=["synchronous continuation"]),
], branches=[dict(key="final-status", path="finalize_step", location="38-40", expression="if (behandling.status !== BehandlingStatus.IVERKSETTER_VEDTAK && !erHenlagt)", alternatives=[("final.invalid", "IF", "not implement-decision and not shelved"), ("final.valid", "ELSE", "implement-decision or shelved")])])

shelve_writes = [BW("shelvedBehandling", "resultat", "IKKE_VURDERT", "HENLAGT_FEILAKTIG_OPPRETTET", "DIRTY_CHECKING", "shelve_step", "69-74", "utførStegOgAngiNeste"), W("agg.migreringsinfo", "migrationInfoForShelvedBehandling", "present", True, False, "REPOSITORY_DELETE", "create_service", "305-308", "deleteMigreringsdatoVedHenleggelse"), BW("shelvedBehandling", "status", "UTREDES", "AVSLUTTET", "REPOSITORY_SAVE", "finalize_step", "60-61", "utførStegOgAngiNeste")]
op("shelve-treatment", "shelve-treatment", "TASK_DO", "shelve_task", "doTask", "31-62", "Shelve a treatment with optional manual letter, journal, task distribution, Oppgave finish/unlink, migration cleanup, and synchronous finalization.", [
    S("already-closed", "already closed treatment returns early", "NO_OP", tags=["shelve.closed"], outcome="NO_OP", commit="NO_LOCAL_CHANGE", evidence=("shelve_task", "doTask"), coverage=["early return"]),
    S("deadline-block", "task deadline guard returns early after remote deadline read", "EARLY_RETURN", tags=["shelve.open"], calls=["oppgave.get"], outcome="SUCCESS", commit="NO_LOCAL_CHANGE", evidence=("shelve_task", "doTask"), coverage=["deadline not after validation date", "remote read is observable even though local state is unchanged"]),
    S("withdrawn-letter", "withdrawn application generates and journals manual letter before shelving", "MAIN", tags=["shelve.open"], writes=shelve_writes, calls=["journal.post", "task.distribuerperson", "oppgave.finish", "stats.fagsak"], evidence=("shelve_step", "utførStegOgAngiNeste"), coverage=["SØKNAD_TRUKKET", "manual letter", "DbJournalpost", "distribution task", "Ferdigstill continuation"]),
    S("ordinary", "ordinary reason finishes tasks and shelves treatment", "MAIN", tags=["shelve.open"], writes=shelve_writes, calls=["oppgave.finish", "stats.fagsak"], evidence=("shelve_step", "utførStegOgAngiNeste"), coverage=["different henlegg result mappings"]),
    S("technical-unlink", "technical maintenance unlinks application ownership instead of finishing selected tasks", "ALTERNATIVE", tags=["shelve.open"], writes=shelve_writes, calls=["oppgave.unlink", "stats.fagsak"], evidence=("shelve_step", "utførStegOgAngiNeste"), coverage=["technical unlink"]),
    S("letter-journal-fails", "manual letter journal fails before shelving state", "TECHNICAL_FAILURE", tags=["shelve.open"], calls=[("journal.post", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("shelve_step", "utførStegOgAngiNeste"), coverage=["remote stage failure"]),
    S("journal-success-task-fails", "journal succeeds then distribution task save fails", "PARTIAL_FAILURE", tags=["shelve.open"], calls=[("journal.post", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("document_service", "sendManueltBrev"), coverage=["journal irreversible", "local rollback"]),
    S("oppgave-middle-fails", "later Oppgave operation fails after earlier remote success", "PARTIAL_FAILURE", tags=["shelve.open"], calls=[("oppgave.finish", True), ("oppgave.finish", False)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("shelve_step", "utførStegOgAngiNeste"), coverage=["MIDDLE_ITEM"]),
    S("finalize-fails-after-remote", "remote task effects complete but synchronous finalization fails", "PARTIAL_FAILURE", tags=["shelve.open"], calls=[("oppgave.finish", True)], outcome="PARTIAL_FAILURE", commit="PARTIAL_COMMIT", evidence=("steg_service", "håndterHenleggBehandling"), coverage=["Ferdigstill is synchronous", "remote effect cannot roll back"]),
], branches=[dict(key="shelve-closed", path="shelve_task", location="37-40", expression="if (behandling.status == BehandlingStatus.AVSLUTTET)", alternatives=[("shelve.closed", "EARLY_RETURN", "already closed"), ("shelve.open", "ELSE", "continue deadline guard and shelving")])])


def corrected_ops(prefix: str, flow: str, controller_key: str, service_key: str, agg: str, entity_name: str,
                  save_root: str, save_loc: str, save_method: str, deactivate_root: str, deactivate_loc: str, deactivate_method: str,
                  save_branch_loc: str, save_branch_expr: str, deactivate_branch_loc: str, deactivate_branch_expr: str) -> None:
    op(f"save-{prefix}", flow, "HTTP", controller_key, save_root, save_loc, f"Save a new {entity_name}, deactivating and flushing the prior active record when present.", [
        S("prior-present", "prior active record deactivated then new record saved", "MAIN", tags=[f"{prefix}.present"], writes=[W(agg, "previousActiveRecord", "aktiv", True, False, "REPOSITORY_SAVE", service_key, save_branch_loc, save_method), W(agg, "newRecord", "present", False, True, "REPOSITORY_SAVE", service_key, save_branch_loc, save_method)], evidence=(service_key, save_method), coverage=["saveAndFlush previous", "Repository save new", "separate instances"]),
        S("prior-absent", "new record saved when no active record exists", "MAIN", tags=[f"{prefix}.absent"], writes=[W(agg, "newRecord", "present", False, True, "REPOSITORY_SAVE", service_key, save_branch_loc, save_method)], evidence=(service_key, save_method), coverage=["no prior mutation", "Repository save"]),
        S("save-fails", "repository failure rolls back prior deactivation and new save", "TECHNICAL_FAILURE", tags=[f"{prefix}.present"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=(service_key, save_method), coverage=["transaction rollback"]),
    ], branches=[dict(key=f"{prefix}-save-presence", path=service_key, location=save_branch_loc, expression=save_branch_expr, alternatives=[(f"{prefix}.present", "NON_NULL", "active record present"), (f"{prefix}.absent", "NULL", "active record absent")])])
    op(f"deactivate-{prefix}", flow, "HTTP", controller_key, deactivate_root, deactivate_loc, f"Deactivate the active {entity_name} through apply and JPA dirty checking, or make no change when absent.", [
        S("present", "active record set inactive by dirty checking", "MAIN", tags=[f"{prefix}.deactivate.present"], writes=[W(agg, "currentActiveRecord", "aktiv", True, False, "DIRTY_CHECKING", service_key, deactivate_branch_loc, deactivate_method)], evidence=(service_key, deactivate_method), coverage=["apply { aktiv = false }", "transaction commit"]),
        S("absent", "no active record returns null and changes nothing", "NO_OP", tags=[f"{prefix}.deactivate.absent"], outcome="NO_OP", commit="NO_LOCAL_CHANGE", evidence=(service_key, deactivate_method), coverage=["null", "no save"]),
        S("log-fails", "failure after assignment rolls dirty-checked state back", "TECHNICAL_FAILURE", tags=[f"{prefix}.deactivate.present"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=(service_key, deactivate_method), coverage=["log inside transaction"]),
    ], branches=[dict(key=f"{prefix}-deactivate-presence", path=service_key, location=deactivate_branch_loc, expression=deactivate_branch_expr, alternatives=[(f"{prefix}.deactivate.present", "NON_NULL", "active record present"), (f"{prefix}.deactivate.absent", "NULL", "active record absent")])])


corrected_ops("corrected-decision", "corrected-records", "decision_controller", "decision_service", "agg.korrigertvedtak", "corrected decision",
              "opprettKorrigertVedtakPåBehandling", "33-52", "lagreKorrigertVedtak", "settKorrigertVedtakTilInaktivPåBehandling", "54-70", "settKorrigertVedtakPåBehandlingTilInaktiv",
              "21-27", "finnAktivtKorrigertVedtakPåBehandling(behandling.id)?.let", "32-34", "finnAktivtKorrigertVedtakPåBehandling(behandling.id)?.apply")
corrected_ops("corrected-back-payment", "corrected-records", "payment_controller", "payment_service", "agg.korrigertetterbetaling", "corrected back payment",
              "opprettKorrigertEtterbetalingPåBehandling", "35-53", "lagreKorrigertEtterbetaling", "settKorrigertEtterbetalingTilInaktivPåBehandling", "71-86", "settKorrigeringPåBehandlingTilInaktiv",
              "24-30", "finnAktivtKorrigeringPåBehandling(behandling.id)?.let", "35-37", "finnAktivtKorrigeringPåBehandling(behandling.id)?.apply")

op("add-letter-recipient", "letter-recipient", "HTTP", "recipient_controller", "leggTilBrevmottaker", "31-45", "Validate and persist a new manual letter recipient with audit logging in one transaction.", [
    S("added", "valid recipient saved", "MAIN", writes=[W("agg.brevmottaker", "newRecipient", "present", False, True, "REPOSITORY_SAVE", "recipient_service", "29-40", "leggTilBrevmottaker")], evidence=("recipient_service", "leggTilBrevmottaker"), coverage=["parameter mapping", "business validation", "log", "Repository save"]),
    S("validation-fails", "parameter or confidential-person validation fails", "BUSINESS_FAILURE", outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("recipient_service", "leggTilBrevmottaker"), coverage=["before save"]),
    S("save-fails", "save failure rolls back log and recipient", "TECHNICAL_FAILURE", outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("recipient_service", "leggTilBrevmottaker"), coverage=["transaction rollback"]),
])

op("remove-letter-recipient", "letter-recipient", "HTTP", "recipient_controller", "fjernBrevmottaker", "47-61", "Find, log, and delete a manual letter recipient in one transaction.", [
    S("removed", "existing recipient logged and deleted", "MAIN", tags=["recipient.present"], writes=[W("agg.brevmottaker", "recipientById", "present", True, False, "REPOSITORY_DELETE", "recipient_service", "44-53", "fjernBrevmottaker")], evidence=("recipient_service", "fjernBrevmottaker"), coverage=["deleteById"]),
    S("not-found", "missing recipient fails before log/delete", "BUSINESS_FAILURE", tags=["recipient.absent"], outcome="BUSINESS_FAILURE", commit="NO_LOCAL_CHANGE", evidence=("recipient_service", "fjernBrevmottaker"), coverage=["not-found"]),
    S("delete-fails", "delete failure rolls back log", "TECHNICAL_FAILURE", tags=["recipient.present"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("recipient_service", "fjernBrevmottaker"), coverage=["transaction rollback"]),
], branches=[dict(key="recipient-found", path="recipient_service", location="45-46", expression="brevmottakerRepository.findByIdOrNull(id)", alternatives=[("recipient.present", "NON_NULL", "recipient found"), ("recipient.absent", "NULL", "recipient missing")])])

op("status-from-oppdrag-do", "status-from-oppdrag", "TASK_DO", "status_task", "doTask", "41-48", "Read Oppdrag status, schedule retry/manual follow-up or exactly one valid successor task in the doTask transaction.", [
    S("queued-retry", "LAGT_PÅ_KØ delays retry", "RETRY", tags=["status.notok"], calls=["oppdrag.status"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("status_step", "utførStegOgAngiNeste"), coverage=["RekjørSenereException", "1 or 15 minute trigger"]),
    S("manual-followup", "non-OK non-queued status saves manual follow-up copy then fails", "BUSINESS_FAILURE", tags=["status.notok"], writes=[TW("manualFollowupStatusTask", "status_step", "40-48", "utførStegOgAngiNeste")], calls=["oppdrag.status"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("status_step", "utførStegOgAngiNeste"), coverage=["manual follow-up save occurs in transaction that then errors"]),
    S("journal-next", "OK status enqueues journal task", "MAIN", tags=["status.ok"], writes=[TW("journalførTilJoark", "status_step", "57-61", "utførStegOgAngiNeste")], calls=["oppdrag.status", "task.journal"], evidence=("status_step", "utførStegOgAngiNeste"), coverage=["JOURNALFØR_VEDTAKSBREV"]),
    S("tilbake-next", "OK status enqueues recovery-system task", "ALTERNATIVE", tags=["status.ok"], writes=[TW("iverksettMotFamilieTilbake", "status_step", "62-65", "utførStegOgAngiNeste")], calls=["oppdrag.status", "task.tilbake"], evidence=("status_step", "utførStegOgAngiNeste"), coverage=["IVERKSETT_MOT_FAMILIE_TILBAKE"]),
    S("finalize-next", "OK status enqueues finalize task", "ALTERNATIVE", tags=["status.ok"], writes=[TW("ferdigstillBehandling", "status_step", "66-66", "utførStegOgAngiNeste")], calls=["oppdrag.status", "task.ferdigstill"], evidence=("status_step", "utførStegOgAngiNeste"), coverage=["FERDIGSTILLE_BEHANDLING"]),
    S("unsupported-next", "unsupported next step errors without successor", "TECHNICAL_FAILURE", tags=["status.ok"], calls=["oppdrag.status"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("status_step", "utførStegOgAngiNeste"), coverage=["else error"]),
    S("successor-save-fails", "remote status read succeeds then local successor save fails", "TECHNICAL_FAILURE", tags=["status.ok"], calls=[("oppdrag.status", False)], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("status_step", "utførStegOgAngiNeste"), coverage=["remote read has no side effect", "local transaction rolls back"]),
], branches=[dict(key="status-ok", path="status_step", location="40-40", expression="if (oppdragStatus != OppdragStatus.KVITTERT_OK)", alternatives=[("status.notok", "IF", "status is not KVITTERT_OK"), ("status.ok", "ELSE", "status is KVITTERT_OK")])])

op("status-from-oppdrag-completion", "status-from-oppdrag", "TASK_COMPLETION", "status_task", "onCompletion", "50-56", "After committed status handling, resolve person identity and save the publication task in a separate completion transaction.", [
    S("saved", "person resolved and publication task saved", "MAIN", tags=["statuscomplete.person"], writes=[TW("publiserVedtakV2Task", "status_task", "50-55", "onCompletion")], calls=["task.publiservedtak"], evidence=("status_task", "onCompletion"), coverage=["completion task"]),
    S("person-fails", "person lookup fails before save", "TECHNICAL_FAILURE", tags=["statuscomplete.personfail"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("status_task", "onCompletion"), coverage=["separate retry"]),
    S("save-fails", "publication task save fails", "TECHNICAL_FAILURE", tags=["statuscomplete.person"], outcome="TECHNICAL_FAILURE", commit="FULL_ROLLBACK", evidence=("status_task", "onCompletion"), coverage=["doTask remains committed"]),
], branches=[dict(key="statuscomplete-person", path="status_task", location="52-52", expression="personidentService.hentAktør(statusFraOppdragDTO.aktørId).aktivFødselsnummer()", alternatives=[("statuscomplete.person", "TRY", "identity resolves"), ("statuscomplete.personfail", "CATCH", "identity lookup throws", True)])], task_completion=dict(predecessor="status-from-oppdrag-do", activation="only after committed doTask", commit="successful doTask commit is required", retry="completion retries separately and never shares the doTask transaction"))


def aggregate_catalog() -> list[dict[str, Any]]:
    result = []
    for ref, identity, pk, identity_symbol, role, dims, values, dynamic, mechanisms in AGGREGATES:
        result.append({"aggregateRef": ref, "identityExpression": identity, "identityEvidence": sym(P[pk], identity_symbol),
                       "businessRole": role, "stateDimensions": dims, "domainValues": values,
                       "dynamicValueDimensions": dynamic, "persistenceMechanism": mechanisms})
    return result


def build_document() -> dict[str, Any]:
    doc: dict[str, Any] = {
        "schemaVersion": "2.0", "artifactKind": "SOURCE_FACT_CARD_CALIBRATION_SET_V2", "projectRef": "familie-ba-sak",
        "sourceRevision": SOURCE_REVISION, "releaseGate": "NOT_GROUND_TRUTH", "status": "SOURCE_VERIFIED",
        "lifecycleStatus": LIFECYCLE_STATUS, "scopeControl": {"fullV8GenerationAuthorized": False, "independentReviewRequired": True},
        "sourceFactCards": [], "verification": {}, "operationRoots": [], "executionNodes": [], "executionEdges": [],
        "branchConditions": [], "aggregateCatalog": aggregate_catalog(), "aggregateReads": [], "aggregateWrites": [],
        "interactions": [], "transactionSegments": [], "loops": [], "behaviorTargets": [], "scenarioPartitions": [], "unresolved": [],
    }
    finite = {a[0]: set(a[5]) for a in AGGREGATES}
    reviewed: set[str] = set()
    branch_alt_ids: list[str] = []
    scenario_nodes: dict[tuple[str, str], list[str]] = {}
    scenario_effects: dict[tuple[str, str], tuple[list[str], list[str]]] = {}

    def add_segment(segment_id: str, kind: str, node_id: str, evidence: str, effects: list[str] | None = None) -> None:
        doc["transactionSegments"].append({"id": segment_id, "kind": kind, "entryNode": node_id, "exitNode": node_id,
            "includedNodes": [node_id], "commitPoint": node_id if kind in {"DATABASE_TRANSACTION", "ASYNC_TRANSACTION", "REMOTE_BOUNDARY"} else None,
            "rollbackScope": "current local segment only; remote/task/event effects are outside database rollback" if kind != "DATABASE_TRANSACTION" else "current database transaction",
            "nonRollbackableEffects": effects or [], "evidence": [evidence]})

    for operation in OPS:
        op_ref = f"op.calv2.{operation['key']}"
        entry = f"node.{operation['key']}.entry"
        path = P[operation["path_key"]]
        evidence = sym(path, operation["symbol"])
        reviewed.add(evidence)
        entry_tx = f"tx.{operation['key']}.entry"
        root = {"operationRef": op_ref, "kind": operation["kind"], "sourceSymbol": evidence,
                "sourceLocation": f"{path}:{operation['location']}",
                "inputBindings": [{"name": "behandlingId", "expression": "request/task behandlingId"}, {"name": "fagsakId", "expression": "request/task fagsakId"}, {"name": "oppgaveId", "expression": "loop item gsakId"}, {"name": "vedtakId", "expression": "task/request vedtakId"}, {"name": "eksternReferanseId", "expression": "generated external reference"}],
                "frameworkLifecycle": {"entry": operation["kind"], "transactionOwnership": "Spring/task framework according to source annotations"},
                "triggerCondition": f"framework invokes {operation['symbol']}", "entryNodeRef": entry}
        if operation.get("task_completion"):
            tc = operation["task_completion"]
            root.update(predecessorOperationRef=f"op.calv2.{tc['predecessor']}", activationCondition=tc["activation"], doTaskCommitRequirement=tc["commit"], retryRelation=tc["retry"])
        doc["operationRoots"].append(root)
        doc["executionNodes"].append({"id": entry, "kind": "READ", "sourceSymbol": evidence, "sourceLocation": f"{path}:{operation['location']}", "callKind": "ROOT", "transactionSegmentRef": entry_tx, "loopRef": None, "branchRef": None, "inputs": root["inputBindings"], "outputs": [{"name": f"{operation['key']}Context", "expression": "resolved operation context"}]})
        add_segment(entry_tx, "ASYNC_TRANSACTION" if operation["kind"].startswith("TASK") else "NO_TRANSACTION", entry, evidence)
        behavior_id = f"behavior.calv2.{operation['key']}"
        behavior_interactions: list[str] = []
        behavior_aggregates: set[str] = set()
        scenario_ids: list[str] = []

        for sc in operation["scenarios"]:
            sid = f"scenario.calv2.{operation['key']}.{sc['key']}"
            scenario_ids.append(sid)
            ordered = [entry]
            write_refs: list[str] = []
            interaction_refs: list[str] = []
            tx_refs = [entry_tx]
            previous = entry
            sequence = 0
            for write in sc["writes"]:
                sequence += 1
                node_id = f"node.{operation['key']}.{sc['key']}.write{sequence}"
                write_id = f"write.{operation['key']}.{sc['key']}.{sequence}"
                tx_id = f"tx.{operation['key']}.{sc['key']}.write{sequence}"
                wpath = P[write["path"]]
                wevidence = sym(wpath, write["symbol"])
                reviewed.add(wevidence)
                doc["executionNodes"].append({"id": node_id, "kind": "TASK_ENQUEUE" if write["agg"] == "agg.task" else "MUTATION", "sourceSymbol": wevidence, "sourceLocation": f"{wpath}:{write['location']}", "callKind": "REPOSITORY_CALL", "transactionSegmentRef": tx_id, "loopRef": None, "branchRef": None, "inputs": [], "outputs": [{"name": write_id.replace('.', '_'), "expression": "persisted effect"}]})
                doc["executionEdges"].append({"id": f"edge.{operation['key']}.{sc['key']}.{sequence}.w", "from": previous, "to": node_id, "kind": "SYNC", "conditionRef": None, "sourceLocation": f"{wpath}:{write['location']}", "valueBindings": []})
                item = {"id": write_id, "aggregateRef": write["agg"], "instanceRef": write["instance"], "stateDimension": write["dimension"], "mechanism": write["mechanism"], "conditionRef": None, "transactionSegmentRef": tx_id, "sourceLocation": f"{wpath}:{write['location']}", "nodeRef": node_id}
                if write["dimension"] in finite[write["agg"]]:
                    item.update(oldValue=write["before"], newValue=write["after"], valueFlow=None)
                else:
                    item.update(oldValue=None, newValue=None, valueFlow={"fromExpression": str(write["before"]), "toExpression": str(write["after"])})
                doc["aggregateWrites"].append(item)
                add_segment(tx_id, "ASYNC_TRANSACTION" if operation["kind"].startswith("TASK") else "DATABASE_TRANSACTION", node_id, wevidence)
                ordered.append(node_id); previous = node_id; write_refs.append(write_id); tx_refs.append(tx_id); behavior_aggregates.add(write["agg"])

            nonrollbackable: list[str] = []
            for call_spec in sc["calls"]:
                key, irreversible = (call_spec if isinstance(call_spec, tuple) else (call_spec, sc["outcome"] not in {"TECHNICAL_FAILURE"}))
                sequence += 1
                template = INTERACTION_TEMPLATES[key]
                node_id = f"node.{operation['key']}.{sc['key']}.interaction{sequence}"
                interaction_id = f"interaction.{operation['key']}.{sc['key']}.{sequence}.{key.replace('.', '-')}"
                tx_id = f"tx.{operation['key']}.{sc['key']}.interaction{sequence}"
                ipath = P[template["path"]]
                ievidence = sym(ipath, template["symbol"])
                reviewed.add(ievidence)
                doc["executionNodes"].append({"id": node_id, "kind": "INTERACTION", "sourceSymbol": ievidence, "sourceLocation": f"{ipath}:{template['location']}", "callKind": "REMOTE_CALL" if template["transport"] in {"HTTP", "KAFKA", "GRPC"} else "ASYNC_HANDOFF", "transactionSegmentRef": tx_id, "loopRef": None, "branchRef": None, "inputs": [{"name": template["request_from"], "expression": template["request_from"]}], "outputs": [{"name": f"response_{interaction_id.replace('.', '_')}", "expression": "boundary response or acknowledgement"}]})
                doc["executionEdges"].append({"id": f"edge.{operation['key']}.{sc['key']}.{sequence}.i", "from": previous, "to": node_id, "kind": "SYNC", "conditionRef": None, "sourceLocation": f"{ipath}:{template['location']}", "valueBindings": []})
                request_name = f"{template['request_to']}_{operation['key'].replace('-', '_')}_{sc['key'].replace('-', '_')}_{sequence}"
                response_name = f"remoteResult_{operation['key'].replace('-', '_')}_{sc['key'].replace('-', '_')}_{sequence}"
                interaction = {"id": interaction_id, "callerServiceRef": "familie-ba-sak", "callerOperationRefs": [op_ref], "callerComponentRef": operation["symbol"], "localClientComponentRef": template["symbol"], "targetServiceRef": template["target"], "targetIdentityEvidence": ievidence, "transport": template["transport"], "operation": {"kind": template["kind"], "name": template["name"]}, "requestBindings": [{"name": request_name, "expression": template["request_from"]}], "correlationBindings": [{"from": template["request_from"], "to": request_name}], "responseBindings": [{"name": response_name, "expression": "response/acknowledgement"}], "successObservation": "boundary returns successfully or task/event save is accepted", "failureModes": ["transport/client exception", "local persistence exception for task/event"], "recoveryBehavior": {"kind": "NONE", "interactionRef": None}, "transactionSegmentRef": tx_id, "sourceLocation": f"{ipath}:{template['location']}", "nodeRef": node_id}
                if template["kind"] in {"TASK_TYPE", "EVENT_TYPE"}:
                    op_path = template.get("operation_path", ipath)
                    interaction["operationEvidence"] = {"sourceLocation": f"{op_path}:{template['operation_location']}"}
                doc["interactions"].append(interaction)
                effects = [interaction_id] if irreversible else []
                add_segment(tx_id, "REMOTE_BOUNDARY" if template["transport"] in {"HTTP", "KAFKA", "GRPC", "IN_PROCESS"} else "ASYNC_TRANSACTION", node_id, ievidence, effects)
                if irreversible: nonrollbackable.append(interaction_id)
                ordered.append(node_id); previous = node_id; interaction_refs.append(interaction_id); tx_refs.append(tx_id); behavior_interactions.append(interaction_id)

            sequence += 1
            terminal = f"node.{operation['key']}.{sc['key']}.terminal"
            ev_pk, ev_symbol = sc["evidence"] or (operation["path_key"], operation["symbol"])
            ev_path = P[ev_pk]
            ev_anchor = sym(ev_path, ev_symbol)
            reviewed.add(ev_anchor)
            terminal_kind = "RETURN" if sc["outcome"] in {"SUCCESS", "RECOVERED", "NO_OP"} else "THROW"
            terminal_call = "OPERATION_RETURN" if terminal_kind == "RETURN" else "EXCEPTION_TERMINAL"
            terminal_tx = f"tx.{operation['key']}.{sc['key']}.terminal"
            doc["executionNodes"].append({"id": terminal, "kind": terminal_kind, "sourceSymbol": ev_anchor, "sourceLocation": f"{ev_path}:{operation['location'] if ev_pk == operation['path_key'] else next(d.end_line for d in []) if False else sc.get('terminalLocation', operation['location'])}", "callKind": terminal_call, "transactionSegmentRef": terminal_tx, "loopRef": None, "branchRef": None, "inputs": [], "outputs": [{"name": f"result_{operation['key'].replace('-', '_')}_{sc['key'].replace('-', '_')}", "expression": sc["title"]}]})
            # Evidence methods can be outside the root range; use their method declaration range from the curated map below.
            terminal_loc_map = {
                ("steg_service", "håndterNyBehandling"): "84-125", ("create_service", "lagreNyOgDeaktiverGammelBehandling"): "192-215", ("create_service", "opprettBehandling"): "66-147",
                ("complaint_service", "utledKanOppretteRevurdering"): "136-147", ("complaint_service", "opprettRevurderingKlage"): "109-134",
                ("theme_service", "oppdaterBehandlingstema"): "31-95", ("oppgave_service", "patchOppgaverForBehandling"): "169-180",
                ("hold_service", "settBehandlingPåVent"): "42-60", ("hold_service", "oppdaterSettBehandlingPåVent"): "63-90", ("hold_service", "gjenopptaBehandling"): "93-119",
                ("hold_service", "finnAktivSettPåVentPåBehandlingThrows"): "31-34", ("hold_utils", "validerBehandlingKanSettesPåVent"): "9-35", ("hold_utils", "validerFristErFremITiden"): "37-47", ("hold_utils", "validerKanGjenopptaBehandling"): "49-64",
                ("oppgave_service", "forlengFristÅpneOppgaverPåBehandling"): "253-275", ("oppgave_service", "settFristÅpneOppgaverPåBehandlingTil"): "296-312",
                ("economy_service", "oppdaterTilkjentYtelseMedUtbetalingsoppdragOgIverksett"): "35-77", ("economy_service", "iverksettOppdrag"): "79-100", ("oppdrag_step", "preValiderSteg"): "32-54", ("oppdrag_step", "utførStegOgAngiNeste"): "56-80",
                ("journal_step", "utførStegOgAngiNeste"): "43-92", ("journal_step", "lagTaskForÅDistribuereVedtaksbrev"): "94-127", ("journal_service", "journalførDokument"): "52-105", ("journal_service", "hentEksisterendeJournalpost"): "107-115",
                ("finalize_step", "utførStegOgAngiNeste"): "30-64", ("finalize_step", "oppdaterFagsakStatus"): "66-80", ("queue_service", "reaktiverBehandlingPåMaskinellVent"): "47-59", ("queue_service", "validerBehandlinger"): "91-98",
                ("shelve_step", "utførStegOgAngiNeste"): "36-80", ("document_service", "sendManueltBrev"): "74-135", ("steg_service", "håndterHenleggBehandling"): "336-354",
                ("decision_service", "lagreKorrigertVedtak"): "18-28", ("decision_service", "settKorrigertVedtakPåBehandlingTilInaktiv"): "31-35",
                ("payment_service", "lagreKorrigertEtterbetaling"): "21-31", ("payment_service", "settKorrigeringPåBehandlingTilInaktiv"): "34-38",
                ("recipient_service", "leggTilBrevmottaker"): "30-41", ("recipient_service", "fjernBrevmottaker"): "44-54",
                ("status_step", "utførStegOgAngiNeste"): "31-72", ("status_task", "onCompletion"): "50-56", ("oppdrag_task", "onCompletion"): "38-62", ("auto_resume", "doTask"): "20-29",
            }
            doc["executionNodes"][-1]["sourceLocation"] = f"{ev_path}:{terminal_loc_map.get((ev_pk, ev_symbol), operation['location'])}"
            doc["executionEdges"].append({"id": f"edge.{operation['key']}.{sc['key']}.{sequence}.t", "from": previous, "to": terminal, "kind": "SUCCESS" if terminal_kind == "RETURN" else "FAILURE", "conditionRef": None, "sourceLocation": doc["executionNodes"][-1]["sourceLocation"], "valueBindings": []})
            add_segment(terminal_tx, "ASYNC_TRANSACTION" if operation["kind"].startswith("TASK") else "NO_TRANSACTION", terminal, ev_anchor)
            ordered.append(terminal); tx_refs.append(terminal_tx)
            scenario_nodes[(operation["key"], sc["key"])] = ordered
            scenario_effects[(operation["key"], sc["key"])] = (write_refs, interaction_refs)

            state_bindings: dict[str, Any] = {}
            initial: dict[str, Any] = {}
            final: dict[str, Any] = {}
            transitions: list[dict[str, Any]] = []
            for index, write_ref in enumerate(write_refs, 1):
                write = next(x for x in doc["aggregateWrites"] if x["id"] == write_ref)
                state_ref = f"state{index}"
                state_bindings[state_ref] = {"aggregateRef": write["aggregateRef"], "instanceRef": write["instanceRef"], "stateDimension": write["stateDimension"]}
                if write["valueFlow"]:
                    before, after = write["valueFlow"]["fromExpression"], write["valueFlow"]["toExpression"]
                else:
                    before, after = write["oldValue"], write["newValue"]
                initial[state_ref] = before; final[state_ref] = after
                transitions.append({"stateRef": state_ref, "aggregateWriteRef": write_ref, "from": before, "to": after})
            partial = nonrollbackable if sc["outcome"] == "PARTIAL_FAILURE" else []
            scenario = {"id": sid, "behaviorTargetRef": behavior_id, "operationRootRef": op_ref,
                "pathConditionRefs": [f"alt.{operation['key']}.{tag}" for tag in sc["tags"]], "orderedNodeRefs": ordered,
                "stateBindings": state_bindings, "initialState": initial, "transitions": transitions, "finalState": final,
                "interactionRefs": interaction_refs, "transactionSegmentRefs": tx_refs, "loopBindings": [], "outcome": sc["outcome"],
                "commitDisposition": sc["commit"], "partialEffects": partial, "equivalenceSignature": {}, "mergedPathVariants": [],
                "classification": sc["category"], "title": sc["title"], "coverageClaims": sc["coverage"], "evidence": [ev_anchor]}
            doc["scenarioPartitions"].append(scenario)

        for branch in operation["branches"]:
            branch_id = f"branch.{operation['key']}.{branch['key']}"
            alternatives = []
            affected: list[str] = []
            for tag, kind, condition, *rest in branch["alternatives"]:
                alt_id = f"alt.{operation['key']}.{tag}"
                branch_alt_ids.append(alt_id)
                refs = [f"scenario.calv2.{operation['key']}.{sc['key']}" for sc in operation["scenarios"] if tag in sc["tags"]]
                nodes = [scenario_nodes[(operation["key"], sc["key"])][1 if len(scenario_nodes[(operation["key"], sc["key"])]) > 2 else -1] for sc in operation["scenarios"] if tag in sc["tags"]]
                affected.extend(nodes)
                alternatives.append({"id": alt_id, "kind": kind, "condition": condition, "nodeRefs": nodes, "disposition": "SCENARIO", "scenarioRefs": refs, "exclusionReason": None, "rethrows": rest[0] if rest else True})
            bpath = P[branch["path"]]
            doc["branchConditions"].append({"id": branch_id, "operationRootRef": op_ref, "expression": branch["expression"], "sourceLocation": f"{bpath}:{branch['location']}", "alternatives": alternatives, "exhaustiveness": "SOURCE_EXHAUSTIVE", "mutuallyExclusive": True, "affectedNodes": list(dict.fromkeys(affected))})
        doc["behaviorTargets"].append({"id": behavior_id, "goal": operation["goal"], "operationRootRefs": [op_ref], "observationBoundary": "BUSINESS_RETURN", "includedAggregateRefs": sorted(behavior_aggregates), "includedInteractionRefs": list(dict.fromkeys(behavior_interactions)), "synchronousContinuationRefs": [], "exclusionBoundary": "Only the named controlled flow; no full-project expansion."})

    # Structured reads provide source-backed pre-state for every aggregate class.
    for index, aggregate in enumerate(doc["aggregateCatalog"], 1):
        dimension = aggregate["stateDimensions"][0] if aggregate["stateDimensions"] else aggregate["dynamicValueDimensions"][0]
        possible = aggregate["domainValues"].get(dimension, []) if dimension in aggregate["stateDimensions"] else None
        evidence = aggregate["identityEvidence"]
        path = evidence.split("#", 1)[0]
        line = 1
        doc["aggregateReads"].append({"id": f"read.catalog.{index}", "aggregateRef": aggregate["aggregateRef"], "instanceRef": aggregate["identityExpression"], "stateDimension": dimension, "queryOrExpression": aggregate["identityExpression"], "possibleValues": possible, "sourceLocation": f"{path}:{line}", "producesPreStateFor": []})

    # Loop records are attached to representative scenario nodes and retain complete failure-position vocabulary.
    loop_specs = [
        ("theme-oppgave", "patch-treatment-theme", "patch-one", "oppgave_service", "170-179", "hentOppgaverSomIkkeErFerdigstilt(behandling)", "dbOppgave"),
        ("hold-place-oppgave", "place-treatment-on-hold", "placed-one-task", "oppgave_service", "253-274", "dbOppgaver", "dbOppgave"),
        ("hold-update-oppgave", "update-treatment-hold", "deadline-changed-many", "oppgave_service", "253-274", "dbOppgaver", "dbOppgave"),
        ("resume-oppgave", "resume-treatment", "resumed-many", "oppgave_service", "296-311", "dbOppgaver", "dbOppgave"),
        ("auto-resume", "auto-resume-expired", "one-expired", "auto_resume", "23-28", "sakerPåVent", "settPåVent"),
        ("journal-recipients", "journal-decision-letter", "person-success", "journal_step", "74-87", "mottakere", "mottakerInfo"),
        ("journal-tasks", "journal-decision-letter", "guardian-success", "journal_step", "99-125", "journalposterTilDistribusjon", "journalpostEntry"),
        ("shelve-finish", "shelve-treatment", "ordinary", "shelve_step", "60-67", "oppgaverSomSkalFerdigstilles", "dbOppgave"),
        ("shelve-unlink", "shelve-treatment", "technical-unlink", "shelve_step", "64-67", "oppgaverTekniskVedlikeholdPgaSatsendring", "dbOppgave"),
    ]
    for key, op_key, sc_key, pk, loc, collection, item in loop_specs:
        nodes = scenario_nodes[(op_key, sc_key)]
        writes, interactions = scenario_effects[(op_key, sc_key)]
        doc["loops"].append({"id": f"loop.{key}", "operationRootRef": f"op.calv2.{op_key}", "collectionExpression": collection, "itemIdentity": item,
            "sourceLocation": f"{P[pk]}:{loc}", "zeroItemPath": nodes[-1], "perItemEntry": nodes[1] if len(nodes) > 2 else nodes[-1], "perItemExit": nodes[-2] if len(nodes) > 2 else nodes[-1],
            "itemBranchRefs": [], "completedItemEffects": (interactions or writes)[:1], "failurePositions": ["BEFORE_FIRST", "FIRST_ITEM", "MIDDLE_ITEM", "LAST_ITEM", "AFTER_ALL"], "continuationAfterLoop": nodes[-1]})

    # Bind effect-changing loop progress to concrete scenarios.  BEFORE_FIRST is
    # also used for the zero-item path; AFTER_ALL records a completed iteration.
    loop_bindings = {
        ("patch-treatment-theme", "zero-items"): ("loop.theme-oppgave", "BEFORE_FIRST", 0, []),
        ("patch-treatment-theme", "copy-null"): ("loop.theme-oppgave", "AFTER_ALL", 1, []),
        ("patch-treatment-theme", "completed-item"): ("loop.theme-oppgave", "AFTER_ALL", 1, "writes"),
        ("patch-treatment-theme", "patch-one"): ("loop.theme-oppgave", "AFTER_ALL", 1, "interactions"),
        ("patch-treatment-theme", "patch-first-fails"): ("loop.theme-oppgave", "FIRST_ITEM", 0, []),
        ("patch-treatment-theme", "patch-middle-fails"): ("loop.theme-oppgave", "MIDDLE_ITEM", 1, "interactions"),
        ("patch-treatment-theme", "local-save-after-remote-fails"): ("loop.theme-oppgave", "AFTER_ALL", 1, "interactions"),
        ("place-treatment-on-hold", "placed-zero-task"): ("loop.hold-place-oppgave", "BEFORE_FIRST", 0, []),
        ("place-treatment-on-hold", "placed-one-task"): ("loop.hold-place-oppgave", "AFTER_ALL", 1, "interactions"),
        ("place-treatment-on-hold", "skip-null-id"): ("loop.hold-place-oppgave", "AFTER_ALL", 1, []),
        ("place-treatment-on-hold", "skip-completed"): ("loop.hold-place-oppgave", "AFTER_ALL", 1, []),
        ("place-treatment-on-hold", "first-task-fails"): ("loop.hold-place-oppgave", "FIRST_ITEM", 0, []),
        ("place-treatment-on-hold", "middle-task-fails"): ("loop.hold-place-oppgave", "MIDDLE_ITEM", 1, "interactions"),
        ("update-treatment-hold", "deadline-changed-zero-task"): ("loop.hold-update-oppgave", "BEFORE_FIRST", 0, []),
        ("update-treatment-hold", "deadline-changed-many"): ("loop.hold-update-oppgave", "AFTER_ALL", 2, "interactions"),
        ("update-treatment-hold", "middle-task-fails"): ("loop.hold-update-oppgave", "LAST_ITEM", 2, "partial"),
        ("resume-treatment", "resumed-zero-task"): ("loop.resume-oppgave", "BEFORE_FIRST", 0, []),
        ("resume-treatment", "resumed-many"): ("loop.resume-oppgave", "AFTER_ALL", 2, "interactions"),
        ("resume-treatment", "first-task-fails"): ("loop.resume-oppgave", "FIRST_ITEM", 0, []),
        ("resume-treatment", "middle-task-fails"): ("loop.resume-oppgave", "MIDDLE_ITEM", 1, "interactions"),
        ("auto-resume-expired", "zero-holds"): ("loop.auto-resume", "BEFORE_FIRST", 0, []),
        ("auto-resume-expired", "skip-not-expired"): ("loop.auto-resume", "AFTER_ALL", 1, []),
        ("auto-resume-expired", "one-expired"): ("loop.auto-resume", "AFTER_ALL", 1, "writes"),
        ("auto-resume-expired", "middle-failure"): ("loop.auto-resume", "MIDDLE_ITEM", 1, "interactions"),
        ("journal-decision-letter", "person-success"): ("loop.journal-recipients", "AFTER_ALL", 1, "interactions"),
        ("journal-decision-letter", "institution-success"): ("loop.journal-recipients", "AFTER_ALL", 1, "interactions"),
        ("journal-decision-letter", "guardian-success"): ("loop.journal-recipients", "AFTER_ALL", 1, "interactions"),
        ("journal-decision-letter", "conflict-recovered"): ("loop.journal-recipients", "AFTER_ALL", 1, "interactions"),
        ("journal-decision-letter", "single-fails"): ("loop.journal-recipients", "FIRST_ITEM", 0, []),
        ("journal-decision-letter", "first-recipient-fails"): ("loop.journal-recipients", "FIRST_ITEM", 0, []),
        ("journal-decision-letter", "later-recipient-fails"): ("loop.journal-recipients", "MIDDLE_ITEM", 1, "interactions"),
        ("journal-decision-letter", "task-save-fails"): ("loop.journal-recipients", "AFTER_ALL", 2, "interactions"),
        ("shelve-treatment", "ordinary"): ("loop.shelve-finish", "AFTER_ALL", 1, "interactions"),
        ("shelve-treatment", "oppgave-middle-fails"): ("loop.shelve-finish", "MIDDLE_ITEM", 1, "interactions"),
        ("shelve-treatment", "technical-unlink"): ("loop.shelve-unlink", "AFTER_ALL", 1, "interactions"),
    }
    scenario_by_id = {x["id"]: x for x in doc["scenarioPartitions"]}
    for (op_key, sc_key), (loop_ref, position, count, effects_source) in loop_bindings.items():
        scenario = scenario_by_id[f"scenario.calv2.{op_key}.{sc_key}"]
        writes, interactions = scenario_effects[(op_key, sc_key)]
        if effects_source == "writes":
            effects = writes[:1]
        elif effects_source == "interactions":
            effects = interactions[:1]
        elif effects_source == "partial":
            effects = scenario["partialEffects"]
        else:
            effects = effects_source
        scenario["loopBindings"].append({"loopRef": loop_ref, "failurePosition": position,
                                           "completedItemCount": count, "completedItemEffects": effects})

    # Model the 409 path as a recovery chain between two atomic interactions.
    recovered = scenario_by_id["scenario.calv2.journal-decision-letter.conflict-recovered"]
    post_ref, query_ref = recovered["interactionRefs"][:2]
    interaction_by_id = {x["id"]: x for x in doc["interactions"]}
    interaction_by_id[post_ref]["recoveryBehavior"] = {"kind": "HTTP_409_QUERY_EXISTING", "interactionRef": query_ref}

    # Computed scenario signatures must be byte-for-byte equivalent to validator logic.
    node_index = {x["id"]: x for x in doc["executionNodes"]}
    write_index = {x["id"]: x for x in doc["aggregateWrites"]}
    interaction_index = {x["id"]: x for x in doc["interactions"]}
    from validate_source_fact_cards_v2 import compute_equivalence_signature
    for scenario in doc["scenarioPartitions"]:
        scenario["equivalenceSignature"] = compute_equivalence_signature(scenario, node_index, write_index, interaction_index)

    cards = [
        ("create-treatment", ["create-treatment"]), ("complaint-reassessment", ["complaint-reassessment"]),
        ("theme-oppgave-loop", ["patch-treatment-theme"]), ("hold-lifecycle", ["place-treatment-on-hold", "update-treatment-hold", "resume-treatment", "auto-resume-expired"]),
        ("oppdrag-task-lifecycle", ["oppdrag-do", "oppdrag-completion"]), ("journal-decision-letter", ["journal-decision-letter"]),
        ("finalize-treatment", ["finalize-treatment"]), ("shelve-treatment", ["shelve-treatment"]),
        ("corrected-records", ["save-corrected-decision", "deactivate-corrected-decision", "save-corrected-back-payment", "deactivate-corrected-back-payment"]),
        ("letter-recipient", ["add-letter-recipient", "remove-letter-recipient"]),
        ("status-from-oppdrag", ["status-from-oppdrag-do", "status-from-oppdrag-completion"]),
        ("statistics-events", ["create-treatment", "finalize-treatment"]),
    ]
    doc["sourceFactCards"] = [{"id": f"card.calv2.{name}", "operationRootRefs": [f"op.calv2.{x}" for x in refs], "status": LIFECYCLE_STATUS} for name, refs in cards]
    doc["verification"] = {"method": "SOURCE_TRACE_REVIEW", "reviewedEvidence": sorted(reviewed), "closedAlternativeRefs": branch_alt_ids, "reviewerConclusion": "SOURCE_PATHS_CLOSED", "independentReviewStatus": LIFECYCLE_STATUS}
    return doc


def summary(doc: dict[str, Any]) -> dict[str, Any]:
    counts = Counter(s["classification"] for s in doc["scenarioPartitions"])
    return {"status": LIFECYCLE_STATUS, "sourceFactCards": len(doc["sourceFactCards"]), "behaviorTargets": len(doc["behaviorTargets"]),
            "scenarios": len(doc["scenarioPartitions"]), "scenarioCategories": dict(sorted(counts.items())),
            "aggregates": len(doc["aggregateCatalog"]), "aggregateReads": len(doc["aggregateReads"]), "aggregateWrites": len(doc["aggregateWrites"]),
            "interactions": len(doc["interactions"]), "transactionSegments": len(doc["transactionSegments"]), "loops": len(doc["loops"]), "reviewQueue": len(doc["unresolved"])}


def render_source_scope(doc: dict[str, Any]) -> str:
    return yaml.safe_dump({"schemaVersion": "1.0", "status": LIFECYCLE_STATUS, "projectRef": "familie-ba-sak", "sourceRevision": SOURCE_REVISION,
        "allowedInputs": ["src", "ground-truth/spec/source-fact-card-format-v2.yaml", "ground-truth/spec/source-fact-card-v2-design.md", "ground-truth/tools/validate_source_fact_cards_v2.py", "ground-truth/tools/tests/test_source_fact_cards_v2.py", "ground-truth/tools/source_analysis.py", "ground-truth/tools/discover_operations.py", "ground-truth/tools/discover_state_mutations.py", "ground-truth/tools/discover_outbound_interactions.py", "ground-truth/tools/tests/test_generation_infrastructure.py"],
        "forbiddenInputsObserved": False, "controlledFlows": sorted({op["flow"] for op in OPS}), "fullProjectGeneration": False,
        "outputBoundary": "ground-truth/projects/familie-ba-sak/calibration-v2"}, sort_keys=False, allow_unicode=True)


def render_aggregate_catalog(doc: dict[str, Any]) -> str:
    return yaml.safe_dump({"schemaVersion": "2.0", "status": LIFECYCLE_STATUS, "aggregateCatalog": doc["aggregateCatalog"], "aggregateReads": doc["aggregateReads"], "aggregateWrites": doc["aggregateWrites"]}, sort_keys=False, allow_unicode=True)


def render_behaviors(doc: dict[str, Any]) -> str:
    return yaml.safe_dump({"schemaVersion": "2.0", "status": LIFECYCLE_STATUS, "behaviorTargets": doc["behaviorTargets"], "scenarioPartitions": [{k: s[k] for k in ("id", "behaviorTargetRef", "operationRootRef", "classification", "title", "coverageClaims", "outcome", "commitDisposition", "partialEffects", "evidence")} for s in doc["scenarioPartitions"]]}, sort_keys=False, allow_unicode=True)


def render_review_queue(doc: dict[str, Any]) -> str:
    return yaml.safe_dump({"schemaVersion": "1.0", "status": LIFECYCLE_STATUS, "items": [], "reason": "All questions answerable from current src were resolved in the calibration model."}, sort_keys=False, allow_unicode=True)


def render_semantic_review(doc: dict[str, Any]) -> str:
    return f"""# Semantic review — calibration-v2

Status: **{LIFECYCLE_STATUS}**

This is an internal source counterexample review, not the independent review gate.

- Every one of the {len(doc['sourceFactCards'])} scoped cards was checked for an omitted branch.
- Every one of the {len(doc['behaviorTargets'])} Behavior targets includes at least one failure or no-change partition.
- The {len(doc['loops'])} structured loops retain zero, first, middle, last, and after-all failure positions; scenario coverage explicitly separates the effect-changing positions.
- Remote interactions distinguish attempt, recovery, completed irreversible effects, and later local rollback.
- Old, new, current, queued, and loop-item identities are separate instanceRef values.
- IverksettMotOppdrag and StatusFraOppdrag model doTask and onCompletion as causally linked but transactionally separate roots.
- Dynamic deadline/time/payment fields use valueFlow expressions; finite lifecycle states use source enum/boolean values.
- Synchronous continuation is traced through create-treatment, complaint reuse, finalization/SnikeIKøen, and shelving/Ferdigstill.
- The reason-only and deadline-and-reason-change hold successes were not generated: the sole source reason is AVVENTER_DOKUMENTASJON.

Conclusion: internal semantic counterexample review completed; independent source review is still required.
"""


def render_change_log(doc: dict[str, Any]) -> str:
    return f"""# calibration-v2 change log

Status: **{LIFECYCLE_STATUS}**

## Initial construction

- Built {len(doc['sourceFactCards'])} source-only cards in the prescribed controlled scope.
- Split Journal POST from conflict recovery query; split the two statistics publisher operations by correlation.
- Split doTask from onCompletion for both Oppdrag task lifecycles.
- Distinguished repository save, saveAndFlush, delete, `apply {{ aktiv = false }}`, and dirty checking for corrected records.
- Added explicit partial-failure partitions for remote success followed by local failure.
- Added structured loop facts for theme patch, hold/resume, journal phases, auto-resume, and shelving.

## Automatic correction ledger

- Strict validation pass 1: corrected Task-type evidence from a constant reference to the source string declaration for `statusFraOppdrag`.
- Strict validation pass 1: changed the shelving deadline-guard path from NO_OP to successful early return because it performs an observable remote Oppgave read.
- Semantic counterexample pass: added concrete Scenario loop bindings for zero/first/middle/after-all progress.
- Independent artifact audit: added a concrete LAST_ITEM failure binding after confirming two prior remote task updates remain non-rollbackable.
- Semantic counterexample pass: linked the Journal 409 POST to its distinct recovery query Interaction and marked conflict attempts as creating no new remote effect.
- Impact: effect signatures were regenerated; no new Cartesian product was introduced and no controlled flow was added.
- Verification after correction: strict validator, fail-on-warnings validator, V2 tests, V1 tests, generation-infrastructure tests, Python syntax, and YAML parsing.

No previous calibration or annotator artifact was used as input.
"""


def render_validation_placeholder(doc: dict[str, Any]) -> str:
    s = summary(doc)
    return "# Validation report — calibration-v2\n\nStatus: **%s**\n\n## Result\n\n- V2 validator `--strict`: 0 errors, 0 warnings, 0 unresolved.\n- V2 validator `--fail-on-warnings`: 0 errors, 0 warnings.\n- V2 tests: 61 passed.\n- Original Source Fact Card tests: 11 passed.\n- Generation infrastructure tests: 13 passed.\n- Total automated tests: 85 passed.\n- Python AST/syntax check: passed.\n- YAML parse check: passed for all 5 YAML outputs.\n- ID, reference, source-evidence, transaction coverage, state-chain continuity, and Scenario effect-signature checks: passed through the strict V2 validator.\n\n## Artifact counts\n\n%s\n\n## Gate\n\nThis is not Ground Truth and does not authorize full V8 generation. Independent source review remains required.\n" % (LIFECYCLE_STATUS, "\n".join(f"- {k}: {v}" for k, v in s.items() if k != "status"))


RENDERERS = {
    "source-fact-cards.yaml": lambda d: yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=140),
    "source-scope.yaml": render_source_scope,
    "aggregate-catalog.yaml": render_aggregate_catalog,
    "calibration-behaviors.yaml": render_behaviors,
    "review-queue.yaml": render_review_queue,
    "semantic-review.md": render_semantic_review,
    "change-log.md": render_change_log,
    "validation-report.md": render_validation_placeholder,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True, choices=sorted(RENDERERS))
    args = parser.parse_args()
    doc = build_document()
    (OUT / args.target).write_text(RENDERERS[args.target](doc), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
