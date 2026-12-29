#!/usr/bin/env python3
"""Recompute the Stage 5 acceptance registry from the pinned Stage 4 artifacts."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import subprocess

import yaml


GT = Path(os.environ.get('FAMILIE_STAGE5_GT', Path(__file__).resolve().parents[1]))
PROJECT = GT.parents[2]
REV = '07df01fce9192507bb9114e052e086fd794a44dc'
BEHAVIOR = 'assembled-behaviors/behaviors.yaml'
DISPOSITION = 'reviews/stage-4-disposition.yaml'
PROGRESS = 'reconstruction-progress.yaml'
ACCEPTANCE = 'reviews/stage-5-acceptance.yaml'
DATA = 'task.konsistensavstem-data'
FINDING = 'S5-FINANCE-DATA-EFFECT-DISPOSITION'
REPAIR = 'reviews/stage-5-finance-data-remediation.diff'
STAGES = f'{PROGRESS}#/stages'
REGISTRATION = f'{STAGES}/stage4/externalReviewRegistration'
SRC = 'src/main/kotlin/no/nav/familie/ba/sak/'
spec = spec_from_file_location('stage4', GT / 'reviews/stage-4-check.py')
s4 = module_from_spec(spec)
spec.loader.exec_module(s4)


def ptr(file, *parts):
    return file + '#/' + '/'.join(str(p).replace('~', '~0').replace('/', '~1') for p in parts)


def index(rows, key):
    by_key = {key(row): row for row in rows}
    assert len(rows) == len(by_key)
    return by_key



def counts(rows, field):
    return dict(sorted(Counter(row[field] for row in rows).items()))


def scope(status, allowed, reason=None):
    row = dict(acceptance=status, allowedUse=allowed)
    if reason:
        row['restrictionOrNonAdoptionReason'] = reason
    return row


def baseline(progress):
    stage = progress['stages']['stage4']
    review = stage['externalReview']
    registration = stage['externalReviewRegistration']
    assert stage['status'] == 'COMPLETED' and registration['status'] == 'REGISTERED'
    assert review['status'] == 'PASSED' and review['reviewer'] and review['reviewedAt']
    assert review['sourceRevision'] == REV == progress['sourceBaseline']['revision']
    assert review['sourceTreeSha256'] == progress['sourceBaseline']['treeSha256']
    assert review['contractVersion'] == progress['dslVersion'] == '0.2.8'
    assert '版本：\u00600.2.8\u0060' in (GT / 'dsl-contract.md').read_text().splitlines()[2]
    expected = dict(review['reviewedArtifacts'])
    expected['reviews/stage-4-handoff.md'] = registration['handoffHashes']['registeredSha256']
    assert expected[BEHAVIOR] == review['reviewedBehaviorSha256'] == (
        'b4f6b6ca6d6a29617e4a49086063d1ef4d60f1cf0e4355073bc21a2927aff948')
    assert registration['handoffHashes']['reviewedSha256'] == review['reviewedArtifacts']['reviews/stage-4-handoff.md']
    expected.update({s4.CANDIDATE: review['reviewedCandidateSha256'], review['evidence']: review['evidenceSha256'],
                     'dsl-contract.md': '25e5425abe3e228bd11b1766c6b90db5bf4f497157d068f96b4304c8eefbc49e'})
    for path, digest in expected.items():
        assert s4.sha(GT / path) == digest, path
    if progress['stages']['stage5']['status'] != 'NOT_STARTED':
        assert progress['stages']['stage5']['externalReview'] is not progress['stages']['stage6']['externalReview']
    assert progress['stages']['stage6']['status'] == 'NOT_STARTED'
    assert progress['stages']['stage6']['externalReview']['status'] == 'NOT_REQUESTED'
    return dict(revision=REV, treeSha256=review['sourceTreeSha256'], contractVersion='0.2.8',
                stage4ReviewRef=review['evidence'], stage4ReviewStatus='PASSED',
                stage4ReviewedAt=review['reviewedAt'], stage4HandoffRegistrationRef=REGISTRATION,
                artifactSha256=expected)


def source_checks():
    """Compare ordered source landmarks on prioritized paths against the actual files."""
    def trace(path, start, end, *marks):
        path = SRC + path
        lines = (PROJECT / path).read_text().splitlines()
        assert 1 <= start <= end <= len(lines)
        body = '\n'.join(lines[start - 1:end])
        positions = []
        cursor = 0
        for mark in marks:
            pos = body.index(mark, cursor)
            positions.append(dict(line=start + body.count('\n', 0, pos), token=mark))
            cursor = pos + len(mark)
        return dict(path=path, lines=dict(start=start, end=end), orderedLandmarks=positions)

    wait = 'kjerne/behandling/settpåvent/'
    finance = 'integrasjoner/økonomi/'
    stat = 'statistikk/saksstatistikk/'
    return {
        'wait': [
            trace(wait + 'SettPåVentController.kt', 27, 67, '@PostMapping', 'validerTilgangTilBehandling',
                  'verifiserHarTilgangTilHandling', '.settBehandlingPåVent(', '@PutMapping',
                  'validerTilgangTilBehandling', 'verifiserHarTilgangTilHandling', '.oppdaterSettBehandlingPåVent(',
                  'fortsettbehandling', 'validerTilgangTilBehandling', 'verifiserHarTilgangTilHandling', '.gjenopptaBehandling('),
            trace(wait + 'SettPåVentService.kt', 25, 59, 'findByBehandlingIdAndAktiv(behandlingId, true)',
                  'publiserBehandlingsstatistikk', 'settPåVentRepository.save', 'validerBehandlingKanSettesPåVent',
                  'lagreEllerOppdater(SettPåVent', 'SATT_PÅ_VENT', 'lagreOgFlush', 'forlengFristÅpneOppgaverPåBehandling'),
            trace(wait + 'SettPåVentService.kt', 63, 118, 'finnAktivSettPåVentPåBehandlingThrows', 'frist == aktivSettPåVent.frist',
                  'validerFristErFremITiden', 'lagreEllerOppdater(aktivSettPåVent)', 'forlengFristÅpneOppgaverPåBehandling',
                  'fun gjenopptaBehandling', 'finnAktivSettPåVentPåBehandling(behandlingId)', 'validerKanGjenopptaBehandling',
                  'aktivSettPåVent.aktiv = false', 'lagreEllerOppdater(aktivSettPåVent)', 'settFristÅpneOppgaverPåBehandlingTil',
                  'BehandlingStatus.UTREDES', 'lagreOgFlush'),
            trace(wait + 'SettPåVentUtils.kt', 37, 64, 'frist.isBefore(LocalDate.now())',
                  'status != BehandlingStatus.SATT_PÅ_VENT', 'BehandlingStatus.SATT_PÅ_MASKINELL_VENT'),
            trace('task/TaBehandlingerEtterVentefristAvVentTask.kt', 20, 28, 'finnAktiveSettPåVent()', 'forEach',
                  'frist.isBefore(LocalDate.now())', 'gjenopptaBehandling(behandlingId = it.behandling.id)'),
        ],
        'finance': [
            trace(finance + 'KonsistensavstemmingController.kt', 31, 69, '/dryrun', 'false, LocalDateTime.now()',
                  '/run', 'true, request.triggerTid', 'UUID.randomUUID()', 'batchRepository.saveAndFlush',
                  'taskService.save', 'sendTilØkonomi = sendTilØkonomi'),
            trace('task/KonsistensavstemMotOppdragStartTask.kt', 25, 85, 'task.payload', 'harBatchStatusFerdig',
                  'return', 'erKonsistensavstemmingStartet', 'if (konsistensavstemmingTask.sendTilØkonomi)',
                  'sendKonsistensavstemmingStart', 'chunked', 'forEachIndexed', 'skalOppretteFinnPerioder',
                  'opprettKonsistensavstemmingFinnPerioder', 'chunkNr.inc()', 'opprettKonsistensavstemmingAvsluttTask'),
            trace('task/KonsistensavstemMotOppdragFinnPerioderForRelevanteBehandlingerTask.kt', 28, 67,
                  'task.payload', 'erKonsistensavstemmingKjørtForTransaksjonsidOgChunk', 'return',
                  'hentDataForKonsistensavstemming', 'Task(', 'sendTilØkonomi = taskDto.sendTilØkonomi', 'taskService.save'),
            trace(finance + 'AvstemmingService.kt', 62, 89, 'findByTransaksjonsIdAndChunkNr', 'if (dataChunk.erSendt)',
                  'return', 'if (sendTilØkonomi)', 'økonomiKlient.konsistensavstemOppdragData', 'dry-run', 'dataChunkRepository.save'),
            trace(finance + 'ØkonomiKlient.kt', 124, 148, 'URI.create', 'kallEksternTjenesteRessurs', 'postForEntity'),
            trace('task/KonsistensavstemMotOppdragAvsluttTask.kt', 30, 56, 'task.payload', 'findByTransaksjonsId',
                  'any { !it.erSendt }', 'RekjørSenereException', 'harBatchStatusFerdig', 'return', 'if (konsistensavstemmingAvsluttTask.sendTilØkonomi)',
                  'konsistensavstemOppdragAvslutt', 'dry-run', 'lagreNyStatus'),
        ],
        'decision': [
            trace('kjerne/behandling/BehandlingStegController.kt', 132, 162, 'SAKSBEHANDLER', 'håndterSendTilBeslutter',
                  '@PostMapping(path = ["iverksett-vedtak"]', 'BESLUTTER', 'håndterBeslutningForVedtak'),
            trace('kjerne/steg/StegService.kt', 305, 333, 'behandlingEtterBeslutterSteg =', 'behandlingSkalAutomatiskBesluttes',
                  'håndterBeslutningForVedtak(', 'behandlingEtterBeslutterSteg,', 'Beslutning.GODKJENT', 'fun håndterBeslutningForVedtak'),
            trace('kjerne/steg/BeslutteVedtak.kt', 48, 120, 'IVERKSETTER_VEDTAK', 'AVSLUTTET', 'besluttTotrinnskontroll',
                  'data.beslutning.erGodkjent()', 'nesteSteg', 'IVERKSETT_MOT_OPPDRAG', 'JOURNALFØR_VEDTAKSBREV',
                  'FERDIGSTILLE_BEHANDLING'),
        ],
        'tasksAndThreads': [
            trace('config/TaskRepositoryWrapper.kt', 15, 19, 'fun save(task: Task)', 'taskService.save(task)'),
            trace('task/IverksettMotOppdragTask.kt', 30, 62, 'override fun doTask', 'override fun onCompletion',
                  'taskRepository.save(statusFraOppdragTask)', 'taskRepository.save(sendMeldingTilBisysTask)'),
            trace('task/StatusFraOppdragTask.kt', 41, 56, 'override fun doTask', 'override fun onCompletion',
                  'taskRepository.save(nyTaskV2)'),
            trace('internal/ForvalterService.kt', 154, 187, 'scope.async', 'sjekkChunkMedFagsakerOmDeHarUtbetalingerOver100Prosent(fagsaker)',
                  'slice.nextPageable()', 'deffereds.forEach', 'it.isCancelled', 'it.await()', 'Alle async jobber er kjørt'),
        ],
        'archiveAndDistribution': [
            trace('kjerne/steg/JournalførVedtaksbrev.kt', 73, 127, 'mutableMapOf', 'mottakere.forEach', 'journalførVedtaksbrev(',
                  'journalposterTilDistribusjon[it] = mottakerInfo', 'lagTaskForÅDistribuereVedtaksbrev', 'journalposterTilDistribusjon.forEach',
                  'it.value.erInstitusjonVerge || finnesBrevMottaker', 'taskRepository.save(distribuerTilVergeTask)',
                  'taskRepository.save(distribuerTilSøkerTask)'),
            trace('task/DistribuerDokumentTask.kt', 26, 51, 'task.payload', 'behandlingId == null',
                  'behandlingId != null', 'håndterDistribuerVedtaksbrev', 'throw Feil'),
            trace('kjerne/brev/DokumentDistribueringService.kt', 25, 108, 'catch (ressursException', 'dokumentetErAlleredeDistribuert',
                  'fun prøvDistribuerBrevOgLoggHendelseFraBehandling', 'mottakerErDødUtenDødsboadresse',
                  'mottakerErIkkeDigitalOgHarUkjentAdresse', 'else -> throw', 'copy(behandlingId = null)', 'taskService.save',
                  'opprettBrevIkkeDistribuertUkjentDødsboadresseLogg', 'integrasjonClient.distribuerBrev'),
            trace('kjerne/steg/DistribuerVedtaksbrev.kt', 17, 35, 'prøvDistribuerBrevOgLoggHendelseFraBehandling',
                  'aktivFødselsnummer()', 'FerdigstillBehandlingTask.opprettTask', 'taskRepository.save', 'return'),
        ],
        'outboxAndFragments': [
            trace(stat + 'SaksstatistikkEventListener.kt', 19, 46, 'event.behandlingId != null',
                  'mapTilBehandlingDVH', 'MellomlagringRepository.save', 'typeId = event.behandlingId'),
            trace(stat + 'SaksstatistikkScheduler.kt', 19, 45, 'LeaderClient.isLeader()', 'finnMeldingerKlarForSending()',
                  'for (melding in meldinger)', 'sendMessageForTopicBehandling(melding)', 'catch (e: Exception)'),
            trace(stat + 'domene/SaksstatistikkMellomlagringRepository.kt', 8, 11, 's.sendtTidspunkt IS NULL'),
            trace('statistikk/producer/KafkaProducer.kt', 70, 105, '.get()', 'return response.recordMetadata.offset()',
                  'sendMessageForTopicBehandling', '.get()', 'melding.offsetVerdi', 'melding.sendtTidspunkt',
                  'saksstatistikkMellomlagringRepository.save'),
            trace('task/PubliserVedtakV2Task.kt', 22, 40, 'task.payload.toLong()', 'task.metadata["offset"]',
                  'sendMessageForTopicVedtakV2', 'payload = behandlingsId.toString()'),
            trace('task/HenleggBehandlingTask.kt', 31, 61, 'readValue(task.payload', 'BehandlingStatus.AVSLUTTET',
                  'validerOppgavefristErEtterDato != null', 'singleOrNull()', 'isAfter', 'håndterHenleggBehandling'),
        ],
        'nestedIterations': [
            trace('kjerne/autovedtak/satsendring/SatsendringController.kt', 69, 74, 'listeMedIdenter.forEach',
                  'sjekkOgOpprettSatsendringVedGammelSats(it)'),
            trace('kjerne/autovedtak/satsendring/StartSatsendring.kt', 105, 134, 'finnFagsakerForAktør',
                  'FagsakStatus.LØPENDE', 'løpendeFagsakerForAktør.forEach', 'opprettSatsendringTaskVedGammelSats(fagsak.id)',
                  'if (kanStarteSatsendringPåFagsak(fagsakId))', 'opprettSatsendringForFagsak(fagsakId = fagsakId)'),
        ],
    }


def finite_cases(behaviors, definitions, relations):
    evidence = []
    by_id = {b['id']: b for b in behaviors}

    def record(case_id, surface, cases, refs):
        assert all(case['actual'] == case['expected'] for case in cases), (case_id, cases)
        evidence.append(dict(id=case_id, surface=surface, evidenceRefs=refs, cases=cases))

    def examples(test, fixtures):
        return [dict(input=given, expected=expected, actual=test(**given)) for given, expected in fixtures]

    wait = by_id[s4.WAIT_ID]
    for op in ('update', 'resume'):
        scenario = next(s for s in wait['scenarios'] if s['id'] == op + 'AssociationObserved')
        inp = s4.INPUT
        today = date(2026, 11, 14)
        initial = dict(treatmentId=37, active=True, source='query', selected=True, priorPlace=True,
                       authorized=True, waitStatus='SATT_PÅ_VENT', oldDate='2026-11-15', oldReason='A')

        def evaluate_wait(row=True, treatment=37, deadline='2026-11-16', reason='A', operation=op):
            env = {inp + 'operation': operation}
            for key, val in (('behandlingId', treatment), ('frist', deadline), ('aarsak', reason),
                             ('observedActiveWait', initial if row is True else row)):
                if val is not None:
                    env[inp + key] = val

            def predicate(name, args):
                observed, chosen, verb = args
                assert '现态守卫' in name
                if not isinstance(observed, dict) or observed.get('source') != 'query':
                    return False
                if not (type(chosen) is int and observed['treatmentId'] == chosen and observed['active']
                        and observed['selected'] and observed['priorPlace'] and observed['authorized']):
                    return False
                if verb == 'resume':
                    return observed['waitStatus'] == 'SATT_PÅ_VENT'
                return ((deadline, reason) != (observed['oldDate'], observed['oldReason'])
                        and date.fromisoformat(deadline) >= today)

            return s4.evaluate(scenario['pathCondition'], env, predicate)

        fixtures = [
            ({}, True), ({'row': None}, False), ({'row': {**initial, 'source': 'priorHTTP200'}}, False),
            ({'row': {**initial, 'active': False}}, False), ({'treatment': 38}, False),
            ({'treatment': '37'}, False), ({'treatment': None}, False),
            ({'row': {**initial, 'priorPlace': False}}, False), ({'row': {**initial, 'authorized': False}}, False),
            ({'operation': 'place'}, False),
        ]
        if op == 'update':
            fixtures.extend([({'deadline': '2026-11-15'}, False), ({'deadline': '2026-11-13'}, False),
                             ({'deadline': '2026-11-14'}, True), ({'reason': None}, False)])
        else:
            fixtures.extend([({'row': {**initial, 'waitStatus': 'SATT_PÅ_MASKINELL_VENT'}}, False),
                             ({'row': {**initial, 'waitStatus': 'UTREDES'}}, False)])
        record('wait-' + op, 'ACTUAL_BEHAVIOR_SCENARIO_WITH_SOURCE_PREDICATE_FIXTURE',
               examples(evaluate_wait, fixtures), [scenario['id'], 'sourceComparisons#/wait'])

    join = relations['relation.finance-data-to-close-state']['observedStateJoin']
    assert join['key'] == ['transaksjonsId', 'chunkNr'] and join['requiredRowState'] == {'erSendt': True}
    assert join['requireMatchingRow'] and join['requireNoUnsentRows'] and join['requireBatchNotFinished']
    sent = {'transaksjonsId': 'tx-A', 'chunkNr': 2, 'erSendt': True}

    def finance_join(rows=None, data_observed=True, close_observed=True, batch_finished=False):
        if rows is None or not close_observed:
            return 'UNOBSERVED'
        if any(r['erSendt'] is False for r in rows):
            return 'CLOSE_DELAY'
        if batch_finished:
            return 'CLOSE_NO_OP'
        match = any(tuple(r[k] for k in join['key']) == ('tx-A', 2) and r['erSendt'] is True for r in rows)
        return 'OBSERVED_STATE_JOIN' if data_observed and match else 'CLOSE_CAN_CONTINUE_WITHOUT_JOIN'

    record('finance-state', 'SOURCE_AND_RELATION_MODEL',
           examples(finance_join, [({'rows': [sent]}, 'OBSERVED_STATE_JOIN'),
                                   ({'rows': []}, 'CLOSE_CAN_CONTINUE_WITHOUT_JOIN'),
                                   ({'rows': [{**sent, 'chunkNr': 3}]}, 'CLOSE_CAN_CONTINUE_WITHOUT_JOIN'),
                                   ({'rows': [{**sent, 'transaksjonsId': 'tx-B'}]}, 'CLOSE_CAN_CONTINUE_WITHOUT_JOIN'),
                                   ({'rows': [sent], 'data_observed': False}, 'CLOSE_CAN_CONTINUE_WITHOUT_JOIN'),
                                   ({'rows': [sent], 'close_observed': False}, 'UNOBSERVED'),
                                   ({'rows': [sent], 'batch_finished': True}, 'CLOSE_NO_OP'),
                                   ({'rows': [{**sent, 'erSendt': False}]}, 'CLOSE_DELAY'),
                                   ({'rows': [sent, {**sent, 'chunkNr': 3, 'erSendt': False}]}, 'CLOSE_DELAY')]),
           ['relation.finance-data-to-close-state', 'sourceComparisons#/finance'])

    def activation(kind, save=False, visible=False, received=False, same=False, decoded=False,
                   launch=False, entered=False, same_capture=False, callback=False, returned=False):
        if kind == 'task':
            return save and visible and received and same and decoded
        if kind == 'memory':
            return launch and entered and same_capture
        assert kind == 'callback'
        return callback and same

    task = dict(kind='task', save=True, visible=True, received=True, same=True, decoded=True)
    memory = dict(kind='memory', launch=True, entered=True, same_capture=True)
    callback = dict(kind='callback', callback=True, same=True, returned=True)
    record('activation', 'SOURCE_BOUNDARY_MODEL_WITH_RUNTIME_FACTS_AS_FIXTURES',
           examples(activation, [(task, True), *[({**task, k: False}, False) for k in task if k != 'kind'],
                                 (memory, True), *[({**memory, k: False}, False) for k in memory if k != 'kind'],
                                 (callback, True), ({**callback, 'callback': False}, False),
                                 ({**callback, 'same': False}, False)]),
           ['sourceComparisons#/tasksAndThreads', 'relation.payment-completion-hook',
            'relation.payment-share-scan-dispatch'])

    def outbox(published=True, listener=True, committed=True, leader=True, visible_row=7, sent=False):
        return published and listener and committed and leader and visible_row == 7 and not sent

    record('outbox-target-row', 'SOURCE_BOUNDARY_MODEL_BLOCKED_RELATION',
           examples(outbox, [({}, True), ({'published': False}, False), ({'listener': False}, False),
                             ({'committed': False}, False), ({'leader': False}, False),
                             ({'visible_row': None}, False), ({'visible_row': 8}, False), ({'sent': True}, False)]),
           ['relation.wait-statistics-to-independent-poll', 'sourceComparisons#/outboxAndFragments'])

    def archive(posts, fail_on=None):
        reached = []
        mapping = {}
        for i, post in enumerate(posts):
            if i == fail_on:
                return dict(archived=reached, scheduled=[])
            reached.append(i)
            mapping[post] = i
        return dict(archived=reached, scheduled=list(mapping.values()))

    record('archive-map', 'SOURCE_AND_CONTINUATION_MODEL',
           examples(archive, [({'posts': []}, dict(archived=[], scheduled=[])),
                              ({'posts': ['j', 'j', 'k']}, dict(archived=[0, 1, 2], scheduled=[1, 2])),
                              ({'posts': ['j', 'k'], 'fail_on': 1}, dict(archived=[0], scheduled=[]))]),
           ['sourceComparisons#/archiveAndDistribution', 'task.journalfor-vedtaksbrev:journalArchive,journalScheduleLoop'])

    nested_http = 'op.http.satsendring-controller.utfor-satsendring-pa-liste-identer'
    nested_behavior = next(b for b in behaviors if b['id'] == 'behavior.' + nested_http.removeprefix('op.http.'))
    call = next(n for n in s4.walk(nested_behavior['flow']) if n.get('kind') == 'CALL')
    result = call['resultHandling']['default']['flow'][0]['result']
    effect = next(e for e in result['effectDisposition'] if e['effectRef']['effectId'] == 'identCaseTaskRow')
    loops = ('identifiers', 'runningCases')
    assert tuple(x['loopId'] for x in effect['effectRef']['iterations']) == loops
    found = s4.definition_index(definitions[nested_http])['effects']['identCaseTaskRow']
    assert found[1] == loops
    assert all(n.get('kind') != 'LOOP' for b in behaviors for n in s4.walk(b['flow']))
    for b in behaviors:
        direct = [n for n in s4.walk(b['flow']) if n.get('kind') == 'CALL']
        assert len({n['endpointRef'] for n in direct}) == len(direct)
        assert all(h['control']['kind'] != 'NEXT' for n in direct for h in n['resultHandling']['cases'])

    root = '$calls.' + call['id'] + '.result'

    def project(pairs, outer, inner, envelope=True, effect_field=True):
        row = {'effectDisposition': {tuple(p) for p in pairs}}
        env = {root: row} if envelope else {}
        if envelope and effect_field:
            env[root + '.effectDisposition'] = row['effectDisposition']

        def predicate(_, args):
            return args[1] == 'identCaseTaskRow' and tuple(args[2:]) in args[0]['effectDisposition']

        hits = s4.evaluate_effects({'effectDisposition': [effect]}, env,
                                   dict(zip(loops, (outer, inner))), predicate)
        return [[x['index'] for x in identity['iterations']] for identity, _ in hits]

    record('nested-actual-projection', 'ACTUAL_BEHAVIOR_EFFECT_PROJECTION_WITH_SYNTHETIC_ENVELOPE',
           examples(project, [(dict(pairs=[[0, 1], [2, 0]], outer=[0, 1, 2], inner=[0, 1]), [[0, 1], [2, 0]]),
                              (dict(pairs=[[0, 0]], outer=[], inner=[0]), []),
                              (dict(pairs=[[0, 0]], outer=[0], inner=[0], envelope=False), []),
                              (dict(pairs=[[0, 0]], outer=[0], inner=[0], effect_field=False), [])]),
           [BEHAVIOR, nested_http + '#identCaseTaskRow', 'sourceComparisons#/nestedIterations'])

    def instances(events):
        observed = {}
        for call_id, i, j, remote, state in events:
            key = (nested_http, 'identCaseTaskRow', call_id, (('identifiers', i), ('runningCases', j)))
            assert key not in observed
            observed[key] = [call_id, i, j, remote, state]
        return list(observed.values())

    separate = [['callA', 0, 0, 'LOCAL', 'RETAINED'], ['callB', 0, 0, 'LOCAL', 'UNKNOWN']]
    repeated = [['callA', 0, 0, 'LOCAL', 'RETAINED'], ['callA', 0, 1, 'LOCAL', 'UNKNOWN'],
                ['callA', 1, 0, 'LOCAL', 'RETAINED']]
    record('multiple-call-and-loop-identity', 'CONTRACT_ONLY_SYNTHETIC_SEQUENTIAL_CALLS',
           examples(instances, [({'events': separate}, separate), ({'events': repeated}, repeated),
                                ({'events': []}, [])]), ['dsl-contract.md#5', 'dsl-contract.md#6'])

    def timeout(prior_retained, request_dispatched, response_received):
        effects = ['prior:RETAINED'] if prior_retained else []
        if not request_dispatched:
            return effects + ['current:NOT_EXECUTED']
        return effects + ['current:' + ('OBSERVED_RESPONSE' if response_received else 'UNKNOWN')]

    record('remote-timeout-retains-prior-effects', 'CONTRACT_ONLY_SYNTHETIC_SEQUENTIAL_CALLS',
           examples(timeout, [(dict(prior_retained=True, request_dispatched=True, response_received=False),
                               ['prior:RETAINED', 'current:UNKNOWN']),
                              (dict(prior_retained=True, request_dispatched=False, response_received=False),
                               ['prior:RETAINED', 'current:NOT_EXECUTED'])]), ['dsl-contract.md#6'])
    return evidence


def finance_finding(definitions, relations):
    doc = definitions[DATA]
    flow = doc['flow'][0]['flow']
    steps = s4.definition_index(doc)['steps']
    send = steps['sendData']
    save = steps['markSent']
    end = steps['done']
    assert flow.index(steps['sendEnabled']) < flow.index(steps['setSentFlag']) < flow.index(save)
    assert send in steps['sendEnabled']['then'] and save['localEffects'][0]['id'] == 'chunkSent'
    assert send['externalEffects'][0]['id'] == 'sendDataExternal'
    assert not send.get('onFailure') and not save.get('onFailure')
    assertions = [e['state'] for e in end['result']['effectDisposition'] if e['effectRef']['effectId'] == 'sendDataExternal']
    assert assertions == ['NOT_EXECUTED', 'RETAINED', 'UNKNOWN']
    assert {'sendData', 'markSent'}.isdisjoint(doc['flow'][0]['collect']['sourceFailures']['sources'])
    assert 'observedStateJoin' in relations['relation.finance-data-to-close-state']
    return dict(
        id=FINDING, status='OPEN_SHARED_DEFINITION_REVIEW', definitionId=DATA,
        evidenceRefs=['sourceComparisons#/finance', 'reviews/stage-2-batch-1.yaml#/records/61',
                      'endpoint-facts/continuations/task.konsistensavstem-data.yaml#/flow/0'],
        failedCounterexamples=[
            dict(path='正式 data 的实际 POST 已发出，响应等待发生超时', expected='保留当前 sendData 技术失败身份，远端效果 UNKNOWN，未到 markSent',
                 actual='sendData 缺少失败信封。共享列表声明 UNKNOWN，但没有此失败位置的信封及发生身份。'),
            dict(path='正式 data 的客户端正常返回，随后 markSent 的 save 抛出', expected='保留 POST 已达及正常返回的证据，单独记录 markSent 失败，持久化仍未知',
                 actual='markSent 缺少失败信封，且集合未纳入 sendData 和 markSent；已有 RETAINED 条件没有挂在此失败发生的信封上。'),
            dict(path='dry-run 正常跳过 POST，随后 markSent 的 save 抛出', expected='独立保存失败身份，远端 NOT_EXECUTED，保留已达本地写入尝试',
                 actual='markSent 缺少失败信封，且集合未纳入 markSent。'),
        ],
        scopeCorrection='将 data 失败与正式发送后的效果断言排除出 Stage 6。data 根视图仅可引用触发、绑定、查块、已发送 NO_OP、dry-run 分支与实际源码写入边界。两条相邻关系也收窄。',
        affectedRelationshipIds=['relation.finance-finder-to-data', 'relation.finance-data-to-close-state'],
        affectedCandidateIds=['candidate.finance-reconciliation'],
        affectedBehaviorIds=['behavior.finance-reconciliation'],
        requiredRepair='共享定义需补 sendData 与 markSent 的失败发生、集合及按阶段区分的 effectDisposition，并确认超时、响应后保存失败、dry-run 保存失败及正常返回。保持原定义及已审哈希为历史证据。',
        reReview='共享定义修复后复验其声明版本与 Stage 2 个人记录，重新核定 Stage 3 候选定义哈希及 Stage 4 两条关系用途，再由独立 Stage 5 审查决定扩大范围。')


def check_finance_repair(original):
    patch = GT / REPAIR
    if not patch.exists():
        patch = Path(__file__).with_name(Path(REPAIR).name)
    path = GT / 'endpoint-facts/continuations/task.konsistensavstem-data.yaml'
    # Apply the review patch to bytes in a transient folder. The approved definition remains authoritative.
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as directory:
        source = Path(directory) / path.name
        source.write_bytes(path.read_bytes())
        subprocess.run(['patch', '--batch', '--silent', str(source), str(patch)], check=True, capture_output=True)
        updated = s4.read(source, s4.HistoricalMergeLoader)
        proposed_sha = s4.sha(source)
    assert updated['dslVersion'] == original['dslVersion'] == '0.2.3'
    assert updated['inputs'] == original['inputs'] and updated['outputs'] == original['outputs']
    old = s4.definition_index(original)
    new = s4.definition_index(updated)
    assert new['effects'] == old['effects'] and new['steps'].keys() == old['steps'].keys()
    assert updated['source'] == original['source'] and updated['review'] == original['review']
    for owner in ('sendData', 'markSent'):
        failure, = new['steps'][owner]['onFailure']
        assert failure['handling'] == 'PROPAGATE'
        assert failure['control']['kind'] == 'PROPAGATE_FAILURE'
        assert failure['result']['failures'][0]['step'] == owner
        assert owner in updated['flow'][0]['collect']['sourceFailures']['sources']

    def evaluate(terminal, dispatched, response, save_entered):
        assert not response or dispatched
        conditions = {
            'Actual finance POST dispatch boundary not reached; excludes dispatch with unknown outcome': not dispatched,
            'Actual finance HTTP response was observed for this POST; retains response observation only': response,
            'Actual finance POST dispatch was reached and no HTTP response was observed': dispatched and not response,
            'markSent actual boundary not entered': not save_entered,
            'markSent actual provider/local-save entered with phase/commit unconfirmed': save_entered,
        }
        result = new['ends']['done'] if terminal == 'done' else new['steps'][terminal]['onFailure'][0]['result']
        return dict(failures=[f['step'] for f in result['failures']],
                    remoteAndLocal={e['effectRef']['effectId']: e['state'] for e in result['effectDisposition']
                                    if conditions[e['when']['predicate']]})

    cases = []
    for name, terminal, dispatched, response, save, remote, local in (
        ('before-dispatch', 'sendData', False, False, False, 'NOT_EXECUTED', 'NOT_EXECUTED'),
        ('timeout', 'sendData', True, False, False, 'UNKNOWN', 'NOT_EXECUTED'),
        ('response-then-client-failure', 'sendData', True, True, False, 'RETAINED', 'NOT_EXECUTED'),
        ('post-then-save-failure', 'markSent', True, True, True, 'RETAINED', 'UNKNOWN'),
        ('dry-run-save-failure', 'markSent', False, False, True, 'NOT_EXECUTED', 'UNKNOWN'),
        ('post-normal-return', 'done', True, True, True, 'RETAINED', 'UNKNOWN'),
        ('dry-run-normal-return', 'done', False, False, True, 'NOT_EXECUTED', 'UNKNOWN'),
    ):
        expected = dict(failures=[] if terminal == 'done' else [terminal],
                        remoteAndLocal=dict(sendDataExternal=remote, chunkSent=local))
        actual = evaluate(terminal, dispatched, response, save)
        assert actual == expected, (name, actual, expected)
        cases.append(dict(id=name, expected=expected, actual=actual))
    return dict(status='TARGETED_OFFLINE_PASS_PENDING_INDEPENDENT_REVIEW', patchRef=REPAIR,
                reviewedDefinitionSha256=s4.sha(path), proposedDefinitionSha256=proposed_sha,
                patchSha256=s4.sha(patch), cases=cases,
                publication='REVIEW_PATCH_ONLY', usesAllowedByRepair=False)


def check_commands():
    commands = {
        'sourceBaseline': 'stage-0-audit.py --verify-source',
        'reviewedStage4': 'stage-4-check.py',
        'sharedContract': 'stage-2-contract-check.py',
    }
    checks = {}
    for key, invocation in commands.items():
        command = ['python3', '-B', str((GT / 'reviews').relative_to(PROJECT) / invocation.split()[0]),
                   *invocation.split()[1:]]
        result = subprocess.run(command, cwd=PROJECT, text=True, capture_output=True, check=True)
        checks[key] = dict(command=command, exitCode=result.returncode, result=json.loads(result.stdout))
    return checks


def build(progress, checks):
    base = baseline(progress)
    assert checks['sourceBaseline']['result']['sourceBaseline'] == 'PASS'
    assert checks['sourceBaseline']['result']['dependencyMetadataBaseline'] == 'PASS'
    assert checks['reviewedStage4']['result']['status'] == checks['sharedContract']['result']['status'] == 'PASS'
    assert all(c['exitCode'] == 0 for c in checks.values())
    stage4_result = checks['reviewedStage4']['result']
    original = s4.read_gt(s4.CANDIDATE)
    stage4 = s4.read(GT / DISPOSITION)
    document = s4.read(GT / BEHAVIOR)
    manifest = s4.read_gt('source-manifest.yaml')
    assert len(manifest['sourceBaseline']['files']) == 1532
    entries = index(original['inventory'], lambda r: r['definition']['id'])
    actual_paths = {str(f.relative_to(GT)) for kind in ('definitions', 'continuations')
                    for f in (GT / 'endpoint-facts' / kind).glob('*.yaml')}
    assert {e['definition']['definitionRef'] for e in entries.values()} == actual_paths
    assert len(entries) == checks['sharedContract']['result']['definitionsAndContinuations'] == 209
    census = s4.read_gt('census/operations.yaml')
    http_census = index([o for o in census['operations'] if o['kind'] == 'HTTP'], lambda o: o['id'])
    assert set(http_census) == {k for k, v in entries.items() if v['kind'] == 'Endpoint'} and len(http_census) == 170

    source_endpoints = index(manifest['endpoints'], lambda o: o['id'])
    assert source_endpoints.keys() == http_census.keys()
    legacy_route_differences = index(manifest['indexReconciliation']['routeSpellingDifferences'], lambda o: o['id'])
    definition_rows = []
    parsed = {}
    continuation_rows = []
    uses, locations, candidates, relations = [], [], [], []
    uses_by_definition = defaultdict(list)
    calls_by_use = defaultdict(list)
    continuation_by_use = defaultdict(list)
    relation_by_id = {}
    candidate_by_id = index(original['candidates'], lambda c: c['id'])
    for i, c in enumerate(stage4['candidates']):
        candidate = candidate_by_id[c['candidateId']]
        assert candidate == s4.resolve(c['candidateRef'])
        for j, u in enumerate(c['definitionUses']):
            did = u['definition']['id']
            ref = ptr(DISPOSITION, 'candidates', i, 'definitionUses', j)
            row = dict(id=u['candidateRef'], dispositionRef=ref, definitionId=did, candidateId=c['candidateId'],
                       stage2ReviewRecord=u['stage2ReviewRecord'], allowedPaths=u['allowedPaths'],
                       inputs=u['inputIds'], outputs=u['outputIds'], availabilityRef=u['outputAvailabilityRef'],
                       prohibitedUsesRef=u['assessmentRef'], unresolvedIds=u['unresolvedIds'])
            if u['disposition'] == 'ASSEMBLED_HTTP':
                key = (u['behaviorId'], u['callId'])
                calls_by_use[key].append(u['candidateRef'])
                row.update(behaviorId=key[0], callId=key[1],
                           **scope('PASSED', '只读展示本次共享 HTTP 源根及在用 CALL。'))
            elif u['disposition'] == 'INDEPENDENT_CONTINUATION_ROOT':
                continuation_by_use[did].append(u['candidateRef'])
                row.update(scope('LIMITED', '独立源码执行根。仅在 Task、回调或闭包实际激活的证据存在时解释本次执行。',
                                 '提交可见性、尝试身份、引擎状态和投递需另证。'))
                if did == DATA:
                    row.update(findingId=FINDING, allowedPaths=['入口、payload 绑定、查块与已发送 NO_OP、dry-run 与本地写入的源码位置'])
            elif u['disposition'] == 'FROZEN_HTTP_ASSEMBLY':
                row.update(scope('BLOCKED', '保留原信封和重名效果作审查证据。', u['reason']))
            elif u['disposition'] == 'BOUNDED_SOURCE_FRAGMENT':
                row.update(scope('OBSERVATION_ONLY', '仅标题所指源码片段和阻塞说明。', u['reason']))
            else:
                raise AssertionError(u['disposition'])
            uses.append(row)
            uses_by_definition[did].append(row['id'])
        for j, u in enumerate(c['locationOnly']):
            locations.append(dict(id=u['definition']['id'], candidateId=c['candidateId'],
                                  dispositionRef=ptr(DISPOSITION, 'candidates', i, 'locationOnly', j),
                                  **scope('OBSERVATION_ONLY', '源码定位。', u['reason'])))
        for j, r in enumerate(c['relationshipDispositions']):
            src = s4.resolve(r['candidateRelationRef'])
            mode = r['stage4Mode']
            stage5 = {
                'CONDITIONAL_WITH_EVIDENCE': scope('LIMITED', '仅生成带明示门槛的关系说明。',
                                                   r['ifConditionFalseOrValueUnavailable']),
                'DIRECT_SERVICE_IN_ORIGINAL_ROOT': scope('PASSED', '仅在生产根展开实际同步服务调用。', '目标 HTTP 仅定位。'),
                'BLOCKED': scope('BLOCKED', '显示解除阻塞所需证据。', r.get('reason', r['ifConditionFalseOrValueUnavailable'])),
                'SOURCE_OBSERVATION_ONLY': scope('OBSERVATION_ONLY', '保留生产侧源码保存、启动或其他片段定位。', r.get('reason', '消费绑定仍未闭合。')),
            }[mode]
            extras = {}
            for field in ('producerCall', 'consumerCall', 'consumerRoot', 'sourceDefinitionNodes', 'sourceNodeIds',
                          'producerSites', 'activation', 'completion', 'bindingBlock', 'binding', 'observedStateJoin',
                          'ifOnlySavedOrLaunched', 'originalRoot', 'httpLocatorOnly', 'inheritedWorkerBindingBlocks'):
                if field in r:
                    extras[field] = r[field]
            if r['id'] in ('relation.finance-finder-to-data', 'relation.finance-data-to-close-state'):
                extras['findingId'] = FINDING
                stage5['allowedUse'] = ('finder 的生产与保存及 data 入口绑定仅作条件说明；排除 data 失败及正式发送的结果信封。'
                                       if r['id'].endswith('finder-to-data') else
                                       '只核对 close 的现态匹配；禁止将目标行状态归因于本次 data 写入或推断正式发送结果。')
            s4.evidence(r['sourceEvidence'])
            row = dict(id=r['id'], candidateId=c['candidateId'], kind=r['kind'], sourceStatus=src['status'],
                       stage4Mode=mode, stage4Disposition=r['disposition'], fromDefinition=src['fromDefinition']['id'],
                       toDefinition=src['toDefinition']['id'], staticEvidenceRef=r['candidateRelationRef'],
                       dispositionRef=ptr(DISPOSITION, 'candidates', i, 'relationshipDispositions', j),
                       sourceEvidence=r['sourceEvidence'], requiredConditions=r['requiredConditions'],
                       parameterDependencies=r['parameterDependencies'], unavailable=r['ifConditionFalseOrValueUnavailable'],
                       autoReplayHttp=False, autoExpandWorker=False, **stage5, **extras)
            relations.append(row)
            relation_by_id[r['id']] = r
        adopted = [u for u in uses if u['candidateId'] == c['candidateId']]
        adopted_rel = [r for r in relations if r['candidateId'] == c['candidateId']]
        rel_status = counts(adopted_rel, 'acceptance')
        limited = c['disposition'] == 'PARTIAL_BOUNDED' or any(
            r['acceptance'] != 'PASSED' for r in adopted_rel) or any(u['acceptance'] != 'PASSED' for u in adopted)
        candidates.append(dict(id=c['candidateId'], candidateRef=c['candidateRef'],
                               dispositionRef=ptr(DISPOSITION, 'candidates', i), goal=c['goal'],
                               sourceBoundary=candidate['boundary'], stage4Disposition=c['disposition'],
                               behaviorIds=c['behaviorIds'], useIds=[x['id'] for x in adopted],
                               locationOnlyIds=[x['definition']['id'] for x in c['locationOnly']],
                               relationshipIds=[r['id'] for r in adopted_rel], relationshipAcceptance=rel_status,
                               **scope('LIMITED' if limited else 'PASSED', '按本候选所列 CALL、独立根和关系的逐条许可生成。',
                                       '独立根、关系及冻结片段遵守各自范围。' if limited else None)))

    standalones = {s['definition']['id']: (i, s) for i, s in enumerate(stage4['standalone'])}
    for i, (did, e) in enumerate(entries.items()):
        definition = e['definition']
        path = definition['definitionRef']
        assert s4.sha(GT / path) == e['section7Assessment']['reviewedDefinitionSha256']
        is_tax = did == s4.TAX_TEST
        if is_tax:
            try:
                s4.read(GT / path, s4.HistoricalMergeLoader)
            except ValueError as error:
                assert "duplicate key 'evidence'" in str(error)
                parse_status = str(error)
            else:
                raise AssertionError('Tax test duplicate declaration unexpectedly absent')
            d = yaml.load((GT / path).read_bytes(), Loader=yaml.CSafeLoader)
        else:
            d = s4.read(GT / path, s4.HistoricalMergeLoader)
            parse_status = 'PASS_REVIEWED_LOADER'
        assert d['id'] == did and d['kind'] == e['kind'] and d['dslVersion'] == definition['dslVersion']
        assert d['source']['treeSha256'] == base['treeSha256'] and d['source'] == e['source']
        s4.evidence([d['source']])
        if did in http_census:
            op = source_endpoints[did]
            assert d['method'] == op['method'] and set(d['routes']) == set(op['routes']), did
            assert d['source']['path'] == op['source']['path'], did
            legacy = http_census[did]
            if set(d['routes']) != set(legacy['routes']):
                difference = legacy_route_differences[did]
                assert set(difference['indexRoutes']) == set(legacy['routes'])
                assert set(difference['sourceRoutes']) == set(d['routes'])
        entry_review = e['section7Assessment']['definitionReview']
        assert all(d['review'][k] == v for k, v in entry_review.items() if k in d['review'])
        record = s4.resolve_review_record(e['stage2ReviewRecord'])
        assert record['id'] == did and record['definitionRef'] == path
        if did in continuation_by_use or (uses_by_definition[did] and did not in s4.FROZEN_ROOTS):
            parsed[did] = d
        status, allowed, reason = 'LIMITED', '按 Stage 2 个人记录的源码路径和可用条件引用。', None
        if did in (s4.TAX_TEST, s4.DUPLICATE_EFFECT_ROOT):
            status, allowed, reason = 'BLOCKED', '仅保留历史源码和定义定位。', (
                standalones[did][1]['reason'] if is_tax else 'pageRead 同时在 page 与 pageHttpRequest 声明，冻结整个 HTTP CALL。')
        elif did in s4.FROZEN_ROOTS or did == s4.AGE_LETTER:
            status, allowed = 'OBSERVATION_ONLY', '仅保留源码片段或位置。'
            reason = next((u.get('restrictionOrNonAdoptionReason') for u in uses if u['definitionId'] == did), None)
            reason = reason or next(x['restrictionOrNonAdoptionReason'] for x in locations if x['id'] == did)
        elif did in standalones:
            status, allowed, reason = 'OBSERVATION_ONLY', '单独源码目录和导航。', standalones[did][1]['reason']
        row = dict(id=did, kind=e['kind'], definitionRef=path, definitionSha256=e['section7Assessment']['reviewedDefinitionSha256'],
                   dslVersion=d['dslVersion'], inventoryRef=ptr(s4.CANDIDATE, 'inventory', i),
                   stage2ReviewRecord=e['stage2ReviewRecord'], assessmentRef=e['stage2AssessmentRef'], source=e['source'],
                   sourceGate=e['sourcePathGate'], sourceUse=e['purpose'], parse=parse_status,
                   definitionReview=entry_review, unresolvedIds=e['unresolvedIds'], candidateIds=e['candidateIds'],
                   useIds=uses_by_definition[did], inputIds=[v['id'] for v in d['inputs']],
                   outputIds=[v['id'] for v in d['outputs']], outputAvailabilityRef=path + '#/outputs',
                   prohibitedConclusions=e['sourcePathProhibitedConclusions'],
                   **scope(status, allowed, reason))
        if did == DATA:
            row.update(findingId=FINDING, allowedUse='仅采用已收窄的 data 源码路径。')
        if did in standalones:
            row['standaloneRef'] = ptr(DISPOSITION, 'standalone', standalones[did][0])
        definition_rows.append(row)
        if did in continuation_by_use:
            terminal = s4.definition_index(d)['ends']
            continuation_rows.append(dict(
                id=did, definitionRef=path, useIds=continuation_by_use[did], trigger=d['trigger'],
                flowRef=path + '#/flow', inputIds=row['inputIds'], outputsRef=path + '#/outputs',
                declaredSourceTerminals=[dict(id=step, business=result['business']['status'],
                                              background=result['background']['status']) for step, result in terminal.items()],
                findingIds=[FINDING] if did == DATA else [],
                **scope('LIMITED', '独立共享执行根。' if did != DATA else '仅 data 入口、查块、NO_OP、dry-run 及本地写入源码边界。',
                        '具体实例关联、持久化和引擎完成需实证；不得作为 Behavior CALL。'
                        if did != DATA else '正式发送的效果和 data 失败信封排除，等候共享定义复审。')))

    call_rows = []
    behavior_rows = []
    source_paths = []
    nullable = []
    for i, b in enumerate(document['behaviors']):
        bid = b['id']
        ref = ptr(BEHAVIOR, 'behaviors', i)
        calls = [n for n in s4.walk(b['flow']) if n.get('kind') == 'CALL']
        for call in calls:
            cid, eid = call['id'], call['endpointRef']
            d = parsed[eid]
            assert (bid, cid) in calls_by_use
            assert call['route'] in d['routes'] and call['method'] == d['method']
            requires = [j for j, x in enumerate(b['requires'])
                        if {'literal': eid} in x['expression']['args'] and {'literal': cid} in x['expression']['args']]
            assert len(requires) == 1
            assert b['requires'][requires[0]]['expression']['args'][1] == {'literal': d['availability']['conditions']}, (bid, cid)
            cases = call['resultHandling']['cases']
            result_cases = s4.result_scenarios(call, b['scenarios'])
            assert len(result_cases) == len(cases) + 2
            source_ends = []
            for h in cases[1:]:
                selected = h['flow'][0]['result']['business']['status']
                end_ids = h['when']['all'][-1]['args'][2]['literal']
                source_ends.append(dict(sourceEndIds=end_ids, behaviorBusiness=selected))
            scope_status = 'PASSED'
            limit = '仅限本次调用及共享定义声明的输入、已观察原信封、效果身份和可用结果；部署和 wire 需另证。'
            for val in d['inputs']:
                if val.get('location') == 'BODY' and val.get('pointer') == '' and val['nullable'] is True:
                    nullable.append(dict(behaviorId=bid, callId=cid, definitionId=eid, sourceInputId=val['id'],
                                         scope='EXPLICIT_BODY_WITH_SUPPORTED_NULL'))
                    scope_status = 'LIMITED'
                    limit += ' 缺席 body 的 wire 行为未证。'
            call_rows.append(dict(id=bid + '#' + cid, behaviorRef=ref, callId=cid, definitionId=eid,
                                  definitionRef=entries[eid]['definition']['definitionRef'], dslVersion=d['dslVersion'],
                                  method=call['method'], route=call['route'], sharedSource=d['source'],
                                  guardRef=ref + '/requires/' + str(requires[0]), bindings=call['with'],
                                  sourceRequiredInputs=[v['id'] for v in d['inputs'] if s4.source_required(v)],
                                  sourceAvailability=d['availability'], resultScenarios=[s['id'] for s in result_cases],
                                  firstMatchSourceEnds=source_ends, useIds=calls_by_use[(bid, cid)],
                                  **scope(scope_status, '生成该 CALL 的实际入口和已审本次结果路径。', limit)))
        for s in b['review']['sourceUses']:
            source_paths.append(s['candidateRef'])
        behavior_rows.append(dict(id=bid, behaviorRef=ref, sourceUseRefs=[x['candidateRef'] for x in b['review']['sourceUses']],
                                  callIds=[bid + '#' + n['id'] for n in calls],
                                  nonResultScenarioIds=[s['id'] for s in b['scenarios']
                                                        if 'business' not in s['expected'] and 'control' not in s['expected']],
                                  unresolved=b['unresolved'],
                                  **scope('PASSED', '生成在用单入口或互斥入口的 Behavior 视图，子路径按 CALL 与关系记录执行范围。',
                                          '共用根内只选择一个入口。' if len(calls) > 1 else None)))

    assert len(set(source_paths)) == 147
    assert len(call_rows) == len(calls_by_use) == stage4_result['httpCalls'] == 144
    assert len(behavior_rows) == stage4_result['behaviors'] == 141
    assert len(candidates) == stage4_result['candidates'] == 62
    assert len(continuation_rows) == len(continuation_by_use) == 36
    assert len(uses) == stage4_result['definitionUses'] == 194
    assert counts(relations, 'stage4Mode') == stage4_result['relationshipModes']
    assert len(relations) == len(relation_by_id) == 70
    assert len(locations) == 1 and len(nullable) == 3
    source_confirmation = Counter(r['sourceStatus'] for r in relations)
    assert source_confirmation == {'CONFIRMED_SOURCE_BOUNDED': 51, 'BLOCKED': 19}
    comparisons = source_checks()
    comparisons['legacyRouteSpelling'] = list(legacy_route_differences.values())
    finite = finite_cases(document['behaviors'], parsed, relation_by_id)
    finding = finance_finding(parsed, relation_by_id)
    finding['remediation'] = check_finance_repair(parsed[DATA])
    extras = []
    for r in relations:
        for block in r.get('inheritedWorkerBindingBlocks', []):
            extras.append(dict(relationId=r['id'], **block))
    assert len(extras) == 4
    historical = [dict(**row, evidenceRef=ptr(DISPOSITION, 'historicalBareOutboxDeclarations', i))
                  for i, row in enumerate(stage4['historicalBareOutboxDeclarations'])]
    assert len(historical) == 9 and all(x['disposition'] == 'NOT_ADOPTED' for x in historical)

    # Use path-level allowlists for Stage 6. A definition, candidate, or source status alone cannot grant scope.
    generation = dict(requiredExternalReview=dict(stage='stage5', status='PASSED', requireEvidence=True),
                      behaviorIds=[b['id'] for b in behavior_rows],
                      httpCallIds=[c['id'] for c in call_rows],
                      boundedContinuationRootIds=[c['id'] for c in continuation_rows],
                      originalRootRelationshipIds=[r['id'] for r in relations if r['acceptance'] == 'PASSED'],
                      conditionalNotesOnlyRelationshipIds=[r['id'] for r in relations if r['acceptance'] == 'LIMITED'],
                      blockedRelationshipIds=[r['id'] for r in relations if r['acceptance'] == 'BLOCKED'],
                      observationOnlyRelationshipIds=[r['id'] for r in relations if r['acceptance'] == 'OBSERVATION_ONLY'],
                      openFindings=[FINDING], explicitBodyOnlyCallIds=[r['behaviorId'] + '#' + r['callId'] for r in nullable],
                      requirePerRecordLimits=True, automaticExecutionAllowed=False, includeSourceCatalogAsAcceptedViews=False)
    return dict(artifactKind='STAGE_5_PROJECT_ACCEPTANCE', schemaVersion='1.0', projectId='familie-ba-sak',
                baseline=base, checks=checks,
                evidenceScope=dict(
                    pinnedSourceFiles=1532,
                    sourceComparison='当前源码定向有序定位；其余入口路线与 source census 对照，详细语义及范围沿用逐定义 Stage 2 审查。',
                    static='Stage 4 已受审检查器和 Stage 2 版本化结构检查，另复算全项目文件、引用及覆盖。',
                    finiteOffline='实际 DSL 条件用有限离线信封校验。其余用例按 surface 区分源关系模型和契约级模拟。',
                    runtime=dict(status='NOT_OBSERVED', evidence=[],
                                 requiredFor=['实际 wire 与部署守卫', '数据库提交及跨请求可见', '任务派发、回调与尝试身份',
                                              '线程实际启动、完成及取消', '外部系统响应后业务确认与投递'])),
                coverage=dict(
                    inventory=len(definition_rows), kinds=counts(definition_rows, 'kind'),
                    versions=counts(definition_rows, 'dslVersion'), sourceGates=counts(definition_rows, 'sourceGate'),
                    candidates=len(candidates), behaviors=len(behavior_rows), httpCalls=len(call_rows),
                    independentContinuationRoots=len(continuation_rows), relations=len(relations),
                    sourceConfirmedRelations=dict(source_confirmation),
                    assembledUses=counts(uses, 'acceptance'),
                    acceptanceByPopulation={name: counts(rows, 'acceptance') for name, rows in
                                            (('definitions', definition_rows), ('candidates', candidates),
                                             ('behaviors', behavior_rows), ('httpCalls', call_rows),
                                             ('continuations', continuation_rows), ('relationships', relations))},
                    offlineCases=sum(len(e['cases']) for e in finite),
                    sourceComparisons=sum(len(e) for e in comparisons.values()),
                    failedSharedDefinitionCases=len(finding['failedCounterexamples']),
                    remediationOfflineCases=len(finding['remediation']['cases'])),
                sourceComparisons=comparisons, offlineCounterexamples=finite, openFindings=[finding],
                definitions=definition_rows, candidates=candidates, definitionUses=uses, locationOnlyUses=locations,
                behaviors=behavior_rows, httpCalls=call_rows, independentContinuationRoots=continuation_rows,
                relationships=relations, automaticWorkerBindingBlocks=extras,
                historicalBareOutboxDeclarations=historical, explicitBodyScope=nullable,
                gaps=[
                    dict(id='ABSENT_BODY_WIRE', status='UNVERIFIED', scopeRef=ACCEPTANCE + '#/explicitBodyScope'),
                    dict(id='CROSS_CALL_ENVELOPE_AGGREGATION', status='UNSUPPORTED', scopeRef='dsl-contract.md#5',
                         allowed='同一执行的原 CALL 信封和独立后台根分别保留；契约模拟只用于核对身份规则。'),
                    dict(id='ACTUAL_COMMIT_ACTIVATION_AND_DELIVERY', status='UNOBSERVED',
                         scopeRef=ACCEPTANCE + '#/evidenceScope/runtime'),
                ], stage6Generation=generation)


class NoAliasDumper(yaml.CSafeDumper):
    def ignore_aliases(self, value):
        return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--draft', type=Path, help='Compute a reviewable draft before Stage 5 registration.')
    parser.add_argument('--checks', type=Path, help='Use captured JSON check results from the pre-registration run.')
    args = parser.parse_args()
    progress = s4.read_gt(PROGRESS)
    if args.draft:
        assert progress['stages']['stage5']['status'] == 'NOT_STARTED'
        checks = json.loads(args.checks.read_text()) if args.checks else check_commands()
    else:
        saved = s4.read(GT / ACCEPTANCE)
        checks = saved['checks']
    actual = build(progress, checks)
    if args.draft:
        args.draft.write_text(yaml.dump(actual, Dumper=NoAliasDumper, sort_keys=False, allow_unicode=True, width=116))
    else:
        assert saved == actual, 'Published acceptance registry differs from recomputed evidence'
        stage5 = progress['stages']['stage5']
        for path, record in stage5['execution']['recordedEdits'].items():
            assert s4.sha(GT / path) == record['sha256'] and record['receipt'], path
        assert stage5['externalReview']['status'] in ('NOT_REQUESTED', 'PENDING', 'CHANGES_REQUESTED', 'PASSED')
        if stage5['externalReview']['status'] == 'PASSED':
            assert stage5['externalReview']['evidence']
    print(json.dumps(actual['coverage'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
