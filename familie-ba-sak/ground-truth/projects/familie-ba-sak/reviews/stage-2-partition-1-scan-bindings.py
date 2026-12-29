#!/usr/bin/env python3
"""Read-only source-specific patch proposal; no file writes or semantic PASS."""
import copy
import difflib
import json
from pathlib import Path
import yaml

GT = Path(__file__).resolve().parents[1]
path = GT / 'endpoint-facts/continuations/continuation.satsendring.find-missing-rates.yaml'
old = path.read_text()
doc = yaml.load(old, Loader=yaml.CSafeLoader)


def ref(value):
    return {'ref': value}


def step(name, field):
    return ref('$steps.' + name + '.result.' + field)


def loop(name):
    return ref('$loop.' + name + '.item')


def walk(value):
    if isinstance(value, dict):
        if 'id' in value and 'kind' in value:
            yield value
        for key, child in value.items():
            if key not in ('evidence', 'failures', 'effectDisposition', 'handlerEvidence'):
                yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


nodes = {s['id']: s for s in walk(doc['flow'])}
nodes['setContext']['with'] = {'callId': ref('$continuation.inputs.callId')}
nodes['setContext']['result'] = {'initialMissing': {'type': 'List<Long>', 'literal': []}}
nodes['firstPage']['with'] = {'page': {'literal': 0}, 'size': {'literal': 10000}}
for prefix, case_loop in [('scan', 'cases'), ('nextScan', 'nextCases')]:
    latest = nodes[prefix + 'Latest']
    latest['with'] = {'fagsakId': loop(case_loop)}
    latest['target'] = 'finnBehandlinger(nonarchived case) then filter four dismissed results and status AVSLUTTET; maxByOrNull activated time; active flag not filtered'
    nodes[prefix + 'NoTreatment']['condition'] = {'eq': [step(latest['id'], 'latest'), {'literal': None}]}
    nodes[prefix + 'TrueWithoutTreatment']['result'] = {'updated': {'type': 'Boolean', 'literal': True}}
    nodes[prefix + 'ReadTx']['readOnly'] = False
    nodes[prefix + 'ReadTx']['runtime'] = 'Injected default REQUIRED proxy; no source outer transaction, actual thread/ambient/proxy/manager UNKNOWN. Commit call precedes rate comparisons; no independent REQUIRES_NEW declaration.'
    nodes[prefix + 'ReadAndeler']['with'] = {'behandlingId': {'transform': 'SelectedTreatmentId', 'args': [step(latest['id'], 'latest')], 'evidence': latest['evidence']}}
    decorate = nodes[prefix + 'Decorate']
    changes = nodes[prefix + 'Changes']
    include = nodes[prefix + 'IncludeChange']
    include['with'] = {'change': loop(changes['id'])}
    include['result'] = {'change': {'type': 'EndretUtbetalingAndel', 'from': loop(changes['id'])}}
    changes['collect'] = {'included': {'value': step(include['id'], 'change'),
                           'when': {'predicate': 'Current pair selected overlap true and IncludeChange completed', 'args': [loop(changes['id'])]},
                           'ordering': 'Stored change encounter order; duplicates retained', 'failure': 'No completed list on escaping getter failure'}}
    changes['result'] = {'included': {'type': 'List<EndretUtbetalingAndel>', 'collectionBinding': changes['collect']['included']}}
    for suffix in ['Overlap', 'OverlapMissingFields', 'OverlapReversed', 'OverlapMissingAgreement', 'OverlapIntervals']:
        condition = nodes[prefix + suffix]['condition']
        condition['args'] = [loop(decorate['id']), loop(changes['id'])] if suffix in ['Overlap', 'OverlapIntervals'] else [loop(changes['id'])]
    wrapper = {'id': prefix + 'Wrapper', 'kind': 'ACTION', 'action': 'COMPUTE',
               'target': 'Construct wrapper with original share and completed filtered changes; delegates period/type/percent/sats to original',
               'with': {'andel': loop(decorate['id']), 'changes': step(changes['id'], 'included')},
               'result': {'wrapper': {'type': 'AndelTilkjentYtelseMedEndreteUtbetalinger',
                                      'transform': 'ShareWrapper', 'args': [loop(decorate['id']), step(changes['id'], 'included')]}},
               'evidence': include['evidence']}
    decorate['body'].append(wrapper)
    decorate['collect']['decorated']['value'] = step(wrapper['id'], 'wrapper')
    decorate['result']['decorated']['type'] = 'List<AndelTilkjentYtelseMedEndreteUtbetalinger>'
    decorate['result']['decorated']['collectionBinding'] = decorate['collect']['decorated']
    nodes[prefix + 'InitialTrue']['result'] = {'updated': {'type': 'Boolean', 'literal': True}}
    types = nodes[prefix + 'RateTypes']
    rates = nodes[prefix + 'LatestRate']
    rates['with'] = {'satsType': loop(types['id'])}
    rates['result'] = {'rate': {'type': 'Sats'}}
    candidates = nodes[prefix + 'Candidates']
    candidates['with'] = {'andeler': step(decorate['id'], 'decorated'), 'satsType': loop(types['id']), 'latestRate': step(rates['id'], 'rate')}
    candidate_loop = nodes[prefix + 'RateAndeler']
    any_rate = nodes[prefix + 'AnyLatest']
    any_rate['with'] = {'andel': loop(candidate_loop['id']), 'satsType': loop(types['id'])}
    nodes[prefix + 'RateMatches']['condition'] = {'eq': [step(any_rate['id'], 'matches'), {'literal': True}]}
    false = nodes[prefix + 'FalseAndBreak']
    false['result'] = {'updated': {'type': 'Boolean', 'literal': False}}
    types['collect'] = {'failures': {'value': step(false['id'], 'updated'),
                         'when': {'predicate': 'FalseAndBreak executed in current rate-type iteration, before its explicit BREAK', 'args': []},
                         'onBreak': 'Include this emitted false before unwinding nested all and outer all',
                         'ordering': 'At most one source false; absent on normal exhaustion', 'failure': 'No success Boolean on uncaught exception'}}
    types['result'] = {'failures': {'type': 'List<Boolean>', 'collectionBinding': types['collect']['failures']}}
    result = nodes[prefix + 'Result']
    result['result'] = {'updated': {'type': 'Boolean', 'bindings': [
        {'when': {'predicate': 'NoTreatment selected then normally', 'args': []}, 'from': step(prefix + 'TrueWithoutTreatment', 'updated')},
        {'when': {'predicate': 'NoTreatment selected else and RateTypes exited normally or by source false BREAK', 'args': []},
         'transform': 'NoFalseRateEmission', 'args': [step(types['id'], 'failures')]}]}}
    cases = nodes[case_loop]
    cases['collect']['missing']['value'] = loop(case_loop)
    cases['collect']['missing']['when'] = {'eq': [step(result['id'], 'updated'), {'literal': False}]}
    cases['result']['missing']['type'] = 'List<Long>'
    cases['result']['missing']['collectionBinding'] = cases['collect']['missing']

pages = nodes['pages']
nodes['nextPage']['with'] = {'currentSlice': loop('pages')}
pages['collect'] = {'missingByPage': {'value': step('nextCases', 'missing'), 'ordering': 'Completed page order, preserving each stream encounter order',
                                     'failure': 'Prior completed page lists exist in memory; no full log output on later failure'}}
pages['result'] = {'missingByPage': {'type': 'List<List<Long>>', 'collectionBinding': pages['collect']['missingByPage']}}
nodes['logResult']['with'] = {'missing': {'transform': 'ConcatMissingPages', 'args': [step('cases', 'missing'), step('pages', 'missingByPage')], 'evidence': nodes['logResult']['evidence']}}
nodes['logResult']['result'] = {'missing': {'type': 'List<Long>', 'transform': 'ConcatMissingPages', 'args': [step('cases', 'missing'), step('pages', 'missingByPage')]}}
doc['outputs'][0]['binding'] = step('logResult', 'missing')
doc['transforms'] += [
    {'name': 'SelectedTreatmentId', 'inputs': [{'position': 0, 'type': 'Behandling nonnull under NoTreatment else'}], 'outputType': 'Long', 'semantics': 'Read selected latest treatment.id', 'failure': 'No artificial parse/default'},
    {'name': 'ShareWrapper', 'inputs': [{'position': 0, 'type': 'AndelTilkjentYtelse'}, {'position': 1, 'type': 'List<EndretUtbetalingAndel>'}], 'outputType': 'AndelTilkjentYtelseMedEndreteUtbetalinger', 'semantics': 'Source constructor field references only', 'failure': 'No provider or source validation callback in constructor'},
    {'name': 'NoFalseRateEmission', 'inputs': [{'position': 0, 'type': 'List<Boolean>'}], 'outputType': 'Boolean', 'semantics': 'Empty on successful outer all exhaustion ->true; first false emitted before BREAK ->false; no normal result after exception', 'failure': 'No fallback after failed rate read'},
    {'name': 'ConcatMissingPages', 'inputs': [{'position': 0, 'type': 'List<Long>'}, {'position': 1, 'type': 'List<List<Long>>'}], 'outputType': 'List<Long>', 'semantics': 'First-page missing IDs then flattened completed page missing lists. [] when all loops empty. Duplicates preserved.', 'failure': 'Called only after complete scan; no partial diagnostic result'}]
doc['review']['semanticEvidence'] = 'reviews/stage-2-batch-1.yaml'
new = yaml.dump(doc, Dumper=yaml.CSafeDumper, allow_unicode=True, sort_keys=False, width=120)
yaml.load(new, Loader=yaml.CSafeLoader)
diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm=''))[2:]
print('*** Begin Patch\n*** Update File: ' + str(path))
print('\n'.join('@@' if line.startswith('@@') else line for line in diff))
print('*** End Patch')
