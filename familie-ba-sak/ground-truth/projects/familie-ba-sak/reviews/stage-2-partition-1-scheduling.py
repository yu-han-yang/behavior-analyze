#!/usr/bin/env python3
"""Read-only, source-specific scheduling patch proposal; never writes or certifies."""
import copy
import difflib
import json
from pathlib import Path
import yaml

GT = Path(__file__).resolve().parents[1]
SERVICE = 'src/main/kotlin/no/nav/familie/ba/sak/task/OpprettTaskService.kt'
START = 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/StartSatsendring.kt'

def ev(path, handler, start, end):
    return [{'path': path, 'handler': handler, 'lines': {'start': start, 'end': end}}]

def ref(step, field):
    return {'ref': '$steps.' + step + '.result.' + field}

def propose(path, doc):
    old = path.read_text()
    new = yaml.dump(doc, Dumper=yaml.CSafeDumper, allow_unicode=True, sort_keys=False, width=120)
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), n=25, lineterm=''))[2:]
    return '\n'.join(['*** Update File: ' + str(path)] + ['@@' if s.startswith('@@') else s for s in diff])

def repair(doc, multi):
    prefix = 'case' if multi else 'one'
    parent = doc['flow'][2]
    tx = parent['body'][0] if multi else parent
    record, generated, construct, save, restore = tx['body']
    original_effects = copy.deepcopy(doc['flow'][-1]['result']['effectDisposition'])
    case = {'ref': '$loop.cases.item'} if multi else {'ref': '$endpoint.inputs.case'}
    schedule_id = prefix + 'Schedule'
    sources = []
    def envelope(effects=None):
        return {'http': {'status': 'UNKNOWN', 'bodyPresent': 'UNKNOWN'},
                'business': {'status': 'UNKNOWN', 'code': None,
                             'meaning': 'Original scheduling failure propagates; finally failure replaces escaping exception but retains prior diagnostic occurrence; no worker completion inferred'},
                'background': {'status': 'UNKNOWN', 'continuationRefs': ['task.satsendring']},
                'failures': [], 'failureCollections': [ref(schedule_id, 'failures')],
                'effectDisposition': copy.deepcopy(original_effects if effects is None else effects)}
    def failure(node, reason, lines, predicate=None):
        evidence = ev(SERVICE, 'opprettSatsendringTask / overstyrTaskMedNyCallId', *lines)
        sources.append(node['id'])
        result = envelope()
        result['failures'] = [{'kind': 'TECHNICAL', 'reason': reason, 'step': node['id'],
                               'exception': 'Throwable; exact library type UNKNOWN',
                               'propagation': 'No source catch; finally/transaction/advice per actual boundary', 'evidence': evidence}]
        node['onFailure'] = [{'when': {'predicate': predicate or 'This actual source operation throws; not descendant repropagation',
                                      'args': [], 'evidence': evidence},
                              'handling': 'PROPAGATE', 'handlerEvidence': evidence,
                              'result': result, 'control': {'kind': 'PROPAGATE_FAILURE'}}]
    def action(suffix, target, with_, result, lines):
        return {'id': prefix + suffix, 'kind': 'ACTION', 'action': 'COMPUTE', 'target': target,
                'with': with_, 'result': result, 'evidence': ev(SERVICE, 'overstyrTaskMedNyCallId', *lines)}
    month = {'id': prefix + 'Month', 'kind': 'ACTION', 'action': 'COMPUTE',
             'target': 'hentAktivSatsendringstidspunkt returns fixed SATSENDRINGMÅNED_JULI_2023; not current clock month',
             'with': {}, 'result': {'month': {'type': 'YearMonth', 'literal': '2023-07'}},
             'evidence': ev(START, 'hentAktivSatsendringstidspunkt / opprettSatsendringForFagsak', 165, 176)}
    tx['with'] = {'fagsakId': case, 'satstidspunkt': ref(month['id'], 'month')}
    record['with'] = {'fagsakId': case, 'satsTidspunkt': ref(month['id'], 'month'),
                      'id': {'literal': 0}, 'ferdigTidspunkt': {'literal': None}, 'feiltype': {'literal': None}}
    record['result'] = {'record': {'type': 'Satskjøring', 'nullable': False}}
    record['target'] = 'Construct Satskjøring with startTidspunkt=LocalDateTime.now then repository.save; generated sequence id and unique case declaration; flush may occur later at commit'
    failure(record, 'Satskjøring construction / save fails', (117, 119))
    generated['target'] = 'IdUtils.generateId evaluated before helper entry and before try/finally'
    generated['result'] = {'callId': {'type': 'String', 'nullable': False}}
    failure(generated, 'Id generation before try fails; no MDC finally entered', (120, 120))
    original = action('OriginalMdc', 'MDC.get(MDC_CALL_ID) before try; null preserved', {},
                      {'original': {'type': 'String?', 'nullable': True}}, (160, 161))
    failure(original, 'Original MDC read before try fails; no MDC finally entered', (160, 161))
    put = action('OverrideMdc', 'MDC.put(MDC_CALL_ID, generated callId) inside try',
                 {'callId': ref(generated['id'], 'callId')}, {}, (163, 165))
    failure(put, 'MDC override throws inside try; finally still required', (163, 165))
    construct['with'] = {'case': case, 'month': ref(month['id'], 'month'), 'type': {'literal': 'satsendring'}}
    construct['target'] = 'Evaluate Task type, serialize SatsendringTaskDto(case,month), construct Properties fagsakId.toString, then Task under overridden MDC; no created worker result'
    failure(construct, 'DTO serialization / Properties / Task construction fails inside try', (122, 128))
    failure(save, 'TaskRepositoryWrapper.save -> external TaskService.save fails inside try; partial persistence UNKNOWN', (121, 129))
    def restoring(root, failed=False):
        remove = action(('Failure' if failed else '') + 'RemoveMdc', 'finally MDC.remove when original callId null', {}, {}, (166, 168))
        restore_value = action(('Failure' if failed else '') + 'RestoreMdcValue', 'finally MDC.put original nonnull callId',
                               {'original': ref(original['id'], 'original')}, {}, (169, 171))
        failure(remove, 'finally MDC.remove fails; may replace earlier exception', (166, 168))
        failure(restore_value, 'finally MDC.put original fails; may replace earlier exception', (169, 171))
        return {'id': root, 'kind': 'ACTION', 'action': 'COMPUTE',
                'target': 'Source finally null/non-null restoration; no recursive retry if restoration fails',
                'with': {'original': ref(original['id'], 'original')},
                'flow': [{'id': root + 'Null', 'kind': 'DECISION',
                          'condition': {'eq': [ref(original['id'], 'original'), {'literal': None}]},
                          'then': [remove], 'else': [restore_value], 'evidence': ev(SERVICE, 'overstyrTaskMedNyCallId finally', 166, 172)}],
                'evidence': ev(SERVICE, 'overstyrTaskMedNyCallId finally', 166, 172)}
    normal_restore = restoring(restore['id'])
    failed_restore = restoring(prefix + 'FailureRestoreMdc', True)
    try_node = {'id': prefix + 'MdcTry', 'kind': 'ACTION', 'action': 'SYNC_CALL',
                'target': 'Source try MDC override then callback; on escaping Throwable execute finally before repropagation',
                'with': {'case': case, 'month': ref(month['id'], 'month'), 'callId': ref(generated['id'], 'callId')},
                'flow': [put, construct, save], 'evidence': ev(SERVICE, 'overstyrTaskMedNyCallId try/finally', 160, 172),
                'onFailure': [{'when': {'predicate': 'Throwable escapes override or task callback body; restoration has not yet executed', 'args': [],
                                        'evidence': ev(SERVICE, 'overstyrTaskMedNyCallId finally', 163, 172)},
                               'handling': 'PROPAGATE', 'handlerEvidence': ev(SERVICE, 'overstyrTaskMedNyCallId finally', 163, 172),
                               'result': envelope(), 'flow': [failed_restore], 'control': {'kind': 'PROPAGATE_FAILURE'}}]}
    tx['body'] = [record, generated, original, try_node, normal_restore]
    failure(tx, 'Transaction proxy begin/flush/commit/rollback/exit failure at actual service boundary; not propagated child failure', (117, 131),
            'Actual transaction owner operation fails; child failure propagation alone is not a new occurrence')
    tx['onFailure'][0]['result']['effectDisposition'] = copy.deepcopy(original_effects)
    wrapper = {'id': schedule_id, 'kind': 'ACTION', 'action': 'SYNC_CALL',
               'target': 'opprettSatsendringForFagsak selects month then invokes cross-bean REQUIRES_NEW per case; failure prefix records actual operations only',
               'with': {'fagsakId': case}, 'flow': [month, tx],
               'collect': {'failures': {'type': 'FailureCollection', 'sources': sources, 'availability': 'REACHED_PREFIX'}},
               'result': {'failures': {'type': 'FailureCollection', 'nullable': False, 'availability': 'REACHED_PREFIX'}},
               'onFailure': [{'when': {'predicate': 'A child failure or actual transaction failure escapes after any required finally', 'args': [],
                                        'evidence': ev(SERVICE, 'opprettSatsendringTask / finally', 117, 172)},
                               'handling': 'PROPAGATE', 'handlerEvidence': ev(SERVICE, 'opprettSatsendringTask / finally', 117, 172),
                               'result': envelope(), 'control': {'kind': 'PROPAGATE_FAILURE'}}],
               'evidence': ev(START, 'opprettSatsendringForFagsak', 165, 171)}
    if multi:
        parent['body'] = [wrapper]
    else:
        doc['flow'][2] = wrapper
    normal = doc['flow'][-1]['result']
    normal['business']['meaning'] = 'All distinct supplied cases scheduled synchronously; empty set returns success with zero tasks' if multi else 'Supplied case scheduled synchronously; no case existence/access precheck or awaited worker result'
    normal['background']['continuationRefs'] = ['task.satsendring']
    normal['effectDisposition'] = [e for e in normal['effectDisposition'] if e['state'] != 'NOT_EXECUTED']
    for e in normal['effectDisposition']:
        if multi:
            e['quantification']['forEach'][0]['domain'] = 'COMPLETED_ITERATIONS'
        e['when']['predicate'] = 'Producing step returned in this normally completed case; local commit confirmed only if declared REQUIRES_NEW proxy is active; external TaskService persistence/eligibility remains UNKNOWN'
        e['reason'] = 'Normal source service completion proves both saves and finally returned, not deployed proxy/engine or worker completion; no unexecuted effect on successful selected case'
    record_effect = next(e for e in normal['effectDisposition'] if e['effectRef']['effectId'].endswith('SatsRecord'))
    committed = copy.deepcopy(record_effect)
    committed['state'] = 'COMMITTED'
    committed['when']['predicate'] = 'Declared cross-bean REQUIRES_NEW proxy active and normal transaction commit completed for this case'
    committed['reason'] = 'Under verified active proxy, synchronous return is after this independent case commit; earlier commits survive later case/response failure'
    record_effect['when']['predicate'] = 'Normal case service returned but deployed transaction proxy/manager or local commit confirmation unavailable'
    normal['effectDisposition'].insert(0, committed)
    message = {'id': prefix + 'Response', 'kind': 'ACTION', 'action': 'COMPUTE',
               'target': 'Interpolate exact source message then Ressurs.success then ResponseEntity.ok; serialization later is runtime boundary',
               'with': {'cases' if multi else 'case': {'ref': '$endpoint.inputs.cases' if multi else '$endpoint.inputs.case'}},
               'result': {'message': {'type': 'String', 'expression': 'Trigget satsendring for fagsakene $fagsaker' if multi else 'Trigget satsendring for fagsak $fagsakId'},
                          'response': {'type': 'ResponseEntity<Ressurs<String>>'}},
               'evidence': [dict(path=doc['source']['path'], handler=doc['source']['handler'], lines=doc['source']['lines'])]}
    doc['flow'].insert(-1, message)
    doc['dslVersion'] = '0.2.3'
    doc['availability']['unresolved'] = [u['id'] for u in doc['unresolved']]
    doc['objectIdentity']['targets'] = 'Direct supplied case ID; no PersonidentService/PDL lookup in these two routes'
    doc['review']['semanticEvidence'] = 'reviews/stage-2-batch-1.yaml'
    return doc

if __name__ == '__main__':
    print('*** Begin Patch')
    for multi in [False, True]:
        name = 'op.http.satsendring-controller.utfor-satsendring-itask-pa-fagsak' + ('er' if multi else '')
        path = GT / 'endpoint-facts/definitions' / (name + '.yaml')
        doc = yaml.load(path.read_text(), Loader=yaml.CSafeLoader)
        print(propose(path, repair(doc, multi)))
    print('*** End Patch')
