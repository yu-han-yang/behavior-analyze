#!/usr/bin/env python3
"""Read-only Stage 4 verification. No app, engine, database, or transport calls."""
from collections import Counter
from copy import deepcopy
from itertools import product
from functools import lru_cache
import argparse
import hashlib
import json
from pathlib import Path
import re

import yaml


GT = Path(__file__).resolve().parents[1]
PROJECT = GT.parents[2]
CANDIDATE = 'behavior-candidates.yaml'
STAGE2_INVENTORY = 'reviews/stage-2-file-inventory.yaml'
STAGE2_INVENTORY_SHA = 'e73a6356a47b1f1f62116b29e7a12387aaeccad751ff05f3a0ec9371cf595559'
CANDIDATE_SHA = 'd9b4a0627396f375373b3b00c1f0ad4e70ea8fc08b314134a5e55b456240da05'
TAX_TEST = 'op.http.skatteetaten-controller.finn-personer-med-utvidet-barnetrygd-test'
AGE_LETTER = 'task.send-autobrev-6-18'
WAIT_ID = 'behavior.manage-treatment-wait'
FINANCE_ID = 'behavior.finance-reconciliation'
FROZEN_ROOTS = {'task.henlegg-behandling', 'task.publiser-vedtak-v2'}
MODE = {
    'BLOCKED': {'RETAINED_BLOCKED'},
    'SOURCE_OBSERVATION_ONLY': {'SAVE_OR_LAUNCH_OBSERVATION_ONLY'},
    'DIRECT_SERVICE_IN_ORIGINAL_ROOT': {'REUSED_IN_ORIGINAL_ROOT'},
    'CONDITIONAL_WITH_EVIDENCE': {
        'CONDITIONAL_TASK_BOUNDARY', 'CONDITIONAL_IN_MEMORY_BOUNDARY',
        'CONDITIONAL_ENGINE_CALLBACK', 'CONDITIONAL_OBSERVED_STATE_JOIN',
        'CONDITIONAL_ASSOCIATION_BETWEEN_INDEPENDENT_REQUESTS',
    },
}
SCOPES = ('entryAndIO', 'order', 'controlFlow', 'bindings', 'loopsAndConcurrency',
          'transactionsAndEffects', 'failuresAndAccumulation', 'auxiliaryDescriptions', 'unknownsAndUses')
DUPLICATE_EFFECT_ROOT = 'op.http.samhandler-controller.sok-samhandlerinfo-fra-navn'
HTTP_NA = {'status': 'NOT_APPLICABLE', 'bodyPresent': 'NOT_APPLICABLE'}


class StrictLoader(yaml.CSafeLoader):
    allow_merge = False

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            if key_node.tag == 'tag:yaml.org,2002:merge':
                if not self.allow_merge:
                    raise ValueError(f'YAML merge key is prohibited, line {key_node.start_mark.line + 1}')
                key = '<<'
            else:
                key = self.construct_object(key_node, deep=False)
            if key in seen:
                raise ValueError(f'duplicate key {key!r}, line {key_node.start_mark.line + 1}')
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


class HistoricalMergeLoader(StrictLoader):
    # Reviewed definitions can use one merge key per mapping with YAML merge precedence.
    allow_merge = True


def read(path, loader=StrictLoader):
    return yaml.load(path.read_bytes(), Loader=loader)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=None)
def read_gt(path):
    return read(GT / path, HistoricalMergeLoader)


def pointer(doc, parts):
    for item in parts.strip('/').split('/') if parts.strip('/') else []:
        key = item.replace('~1', '/').replace('~0', '~')
        doc = doc[int(key)] if isinstance(doc, list) else doc[key]
    return doc


def resolve(loc):
    path, _, frag = loc.partition('#')
    return pointer(read_gt(path), frag)


@lru_cache(maxsize=None)
def reviewed_inventory():
    assert sha(GT / STAGE2_INVENTORY) == STAGE2_INVENTORY_SHA
    return {Path(row['path']): row['sha256'] for row in read_gt(STAGE2_INVENTORY)['files']}


@lru_cache(maxsize=None)
def stage2_batch_records(path):
    absolute = GT / path
    data = absolute.read_bytes()
    assert hashlib.sha256(data).hexdigest() == reviewed_inventory()[absolute], path
    # Historical Stage 2 used CSafeLoader. Expose only the reviewed records.
    return yaml.load(data, Loader=yaml.CSafeLoader)['records']


def resolve_review_record(loc):
    path, _, frag = loc.partition('#')
    match = re.fullmatch(r'/records/(0|[1-9][0-9]*)', frag)
    if re.fullmatch(r'reviews/stage-2-batch-[0-3]\.yaml', path) and match:
        return stage2_batch_records(path)[int(match[1])]
    return resolve(loc)


@lru_cache(maxsize=None)
def line_count(path):
    return len((PROJECT / path).read_bytes().splitlines())


def evidence(anchors):
    assert anchors
    for a in anchors:
        assert a['path'].startswith('src/') and a['handler'], a
        assert 1 <= a['lines']['start'] <= a['lines']['end'] <= line_count(a['path']), a


def nodes(flow, loops=()):
    for n in flow:
        yield n, loops
        child_loops = loops + (n['id'],) if n['kind'] == 'LOOP' else loops
        for key in ('flow', 'then', 'else', 'body'):
            if isinstance(n.get(key), list):
                yield from nodes(n[key], child_loops)
        for key in ('cases', 'onFailure'):
            for child in n.get(key, []):
                if isinstance(child, dict):
                    yield from nodes(child.get('flow', []), loops)
        for key in ('default', 'onItemFailure', 'onEmpty'):
            child = n.get(key)
            if isinstance(child, dict):
                scope = child_loops if key == 'onItemFailure' else loops
                yield from nodes(child.get('flow', []), scope)


def definition_index(doc):
    steps, effects, ends, ambiguous = {}, {}, {}, set()
    for n, loops in nodes(doc['flow']):
        assert n['id'] not in steps, (doc['id'], n['id'])
        steps[n['id']] = n
        if n['kind'] == 'END':
            ends[n['id']] = n['result']
        for category in ('localEffects', 'externalEffects', 'asyncEffects'):
            for effect in n.get(category, []):
                if effect['id'] in effects:
                    assert (doc['id'], effect['id']) == (DUPLICATE_EFFECT_ROOT, 'pageRead')
                    ambiguous.add(effect['id'])
                effects[effect['id']] = (n['id'], loops, category)
    if doc['id'] == DUPLICATE_EFFECT_ROOT:
        assert ambiguous == {'pageRead'}
    return {'steps': steps, 'effects': {k:v for k,v in effects.items() if k not in ambiguous},
            'ends': ends, 'ambiguous': ambiguous}


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def binding_refs(value):
    return [x['ref'] for x in walk(value) if 'ref' in x]


def source_required(a):
    return a['required'] is True or (a['location'] == 'BODY' and a['required'] == 'UNKNOWN'
                                     and a['nullable'] is False and a['default']['kind'] == 'NONE')


def check_call(call, d, inputs, guaranteed):
    assert d['kind'] == 'Endpoint'
    assert call['method'] == d['method'] and call['route'] in d['routes'], (d['id'], call['route'])
    w = call['with']
    assert set(w) <= {'path', 'query', 'headers', 'body'}
    assert set(re.findall(r'\{([^}:]+)(?::[^}]+)?\}', call['route'])) == set(w['path'])
    body = w.get('body', {})
    fields = {a['pointer']: a['value'] for a in body.get('fields', [])}
    assert len(fields) == len(body.get('fields', []))
    assert not fields or set(body) == {'fields'}
    provided = {k: set() for k in ('path', 'query', 'headers', 'fields')}
    for a in d['inputs']:
        location, name = a['location'], a.get('name')
        if location == 'BODY':
            if 'ref' in body and a.get('pointer') != '':
                continue
            v = fields.get(a.get('pointer')) if fields else body or None
            if fields and v:
                provided['fields'].add(a['pointer'])
        else:
            key = {'PATH': 'path', 'QUERY': 'query', 'HEADER': 'headers'}[location]
            v = w[key].get(name)
            if v:
                provided[key].add(name)
        assert v is not None or not source_required(a), (d['id'], a['id'])
        if v:
            prefix = '$behavior.inputs.'
            assert set(v) == {'ref'} and v['ref'].startswith(prefix)
            bid = v['ref'][len(prefix):]
            assert inputs[bid]['type'] == a['type'] and inputs[bid]['nullable'] == a['nullable'], (d['id'], a['id'])
            if source_required(a):
                assert bid in guaranteed, (d['id'], bid, guaranteed)
    for key in ('path', 'query', 'headers'):
        assert provided[key] == set(w[key])
    assert provided['fields'] == set(fields)
    if 'ref' in body:
        bid = body['ref'].removeprefix('$behavior.inputs.')
        assert bid in guaranteed
        if not any(a.get('pointer') == '' and a['location'] == 'BODY' for a in d['inputs']):
            assert inputs[bid]['type']['kind'] == 'EndpointRequestBody'
            assert inputs[bid]['type']['fields'] == [
                {k: a[k] for k in ('id', 'pointer', 'type', 'required', 'nullable', 'default')}
                for a in d['inputs'] if a['location'] == 'BODY']


INPUT = '$behavior.inputs.'


def evaluate(expr, environment, predicate):
    if 'literal' in expr:
        return expr['literal']
    if 'ref' in expr:
        key = expr['ref']
        assert key in environment, ('missing reference', key)
        return environment[key]
    if 'exists' in expr:
        assert set(expr['exists']) == {'ref'}, expr
        return expr['exists']['ref'] in environment
    if 'all' in expr:
        return all(evaluate(x, environment, predicate) for x in expr['all'])
    if 'any' in expr:
        return any(evaluate(x, environment, predicate) for x in expr['any'])
    if 'not' in expr:
        return not evaluate(expr['not'], environment, predicate)
    if 'eq' in expr:
        values = [evaluate(x, environment, predicate) for x in expr['eq']]
        return values[0] == values[1]
    args = [evaluate(x, environment, predicate) for x in expr['args']]
    return predicate(expr['predicate'], args)


def outcome(call, environment, predicate):
    handling = call['resultHandling']
    for case in handling['cases']:
        if evaluate(case['when'], environment, predicate):
            return case
    return handling['default']


def result_scenarios(call, scenarios):
    return [s for s in scenarios if call['id'] in s['flowRefs'] and
            ('business' in s['expected'] or 'control' in s['expected'])]


def dereference_assertion(value, environment, predicate):
    if isinstance(value, dict):
        if set(value) == {'ref'}:
            return evaluate(value, environment, predicate)
        return {k: dereference_assertion(v, environment, predicate) for k, v in value.items()}
    if isinstance(value, list):
        return [dereference_assertion(v, environment, predicate) for v in value]
    return value


def evaluate_effects(result, environment, reached, predicate):
    instances = []
    for item in result['effectDisposition']:
        selectors = item.get('quantification', {}).get('forEach', [])
        domains = [reached.get(q['loopId'], ()) for q in selectors]
        for indices in product(*domains):
            bindings = {**environment, **{
                '$quantifiers.' + q['variable']: index for q, index in zip(selectors, indices)}}
            if evaluate(item['when'], bindings, predicate):
                identity = dereference_assertion(item['effectRef'], bindings, predicate)
                instances.append((identity, item['state']))
    return instances


def case_counterexamples(call, definition, index, scenarios, request):
    root = f"$calls.{call['id']}.result"
    handling = call['resultHandling']
    failure = handling['cases'][0]
    default = handling['default']
    assert len(result_scenarios(call, scenarios)) == len(handling['cases']) + 2
    result_cases = [s for s in scenarios if 'business' in s['expected'] or 'control' in s['expected']]
    assert failure['control']['kind'] == 'PROPAGATE_FAILURE'
    tested = 0

    def fixture(expected_case, status=None, end_id=None, business=None, terminal_failure=False,
                envelope=True, local_failure=False, with_effects=True):
        nonlocal tested
        effects = []
        reached = {}
        if expected_case['flow']:
            result = expected_case['flow'][0]['result']
            for item in result['effectDisposition']:
                key = item['effectRef']
                assert key['callId'] == call['id'] and key['definitionRef'] == definition['id']
                loops = [v['loopId'] for v in key['iterations']]
                reached.update({loop:(0, 1) for loop in loops})
                if envelope and with_effects:
                    effects.append((key['effectId'], tuple(1 for _ in loops), 'UNKNOWN'))
        if envelope and (terminal_failure or local_failure):
            effects.append(('retainedFixtureEffect', (), 'RETAINED'))
        failures = [('TECHNICAL', call['id'], 'terminal' if terminal_failure else 'handled')] if terminal_failure or local_failure else []
        record = dict(end=end_id, failed=terminal_failure, failures=tuple(failures))
        env = dict(request)
        if envelope:
            env[root] = record
            if status is not None:
                env[root + '.http.status'] = status
            if business is not None:
                env[root + '.business.status'] = business
            if with_effects:
                record['effectDisposition'] = tuple(effects)
                env[root + '.effectDisposition'] = record['effectDisposition']

        def observe(name, args):
            if '需要传播' in name:
                return args[0]['failed']
            if '所列终点' in name:
                return args[0]['end'] in args[2]
            if '最终处置仍为 UNKNOWN' in name:
                return (args[1], tuple(args[2:]), 'UNKNOWN') in args[0]['effectDisposition']
            raise AssertionError(name)

        selected = outcome(call, env, observe)
        assert selected is expected_case, (call['id'], 'wrong first-match result')
        selected_scenarios = [row for row in result_cases if evaluate(row['pathCondition'], env, observe)]
        assert len(selected_scenarios) == 1, (call['id'], 'result scene overlap or gap',
                                              [row['id'] for row in selected_scenarios])
        scene = selected_scenarios[0]
        assert call['id'] in scene['flowRefs'], (call['id'], scene['id'])
        assertions = dereference_assertion(scene['expected'], env, observe)
        if envelope:
            kept = assertions['preservedCallResult']
            assert kept is record and kept['failures'] == tuple(failures)
            if with_effects:
                assert kept['effectDisposition'] == tuple(effects)
        else:
            assert 'preservedCallResult' not in assertions
        if not selected['flow']:
            assert assertions['control'] == selected['control']['kind'] == 'PROPAGATE_FAILURE'
            assert scene['flowRefs'][-1] == call['id']
        else:
            terminal = selected['flow'][0]
            result = terminal['result']
            assert scene['flowRefs'][-1] == terminal['id']
            assert assertions['business'] == result['business']['status']
            if 'background' in assertions:
                assert assertions['background'] == result['background']['status']
            if 'sourceEndIds' in assertions:
                assert end_id in assertions['sourceEndIds']
            actual = evaluate_effects(result, env, reached, observe)
            expected = [({'definitionRef': definition['id'], 'effectId': eid, 'callId': call['id'],
                          'iterations': [{'loopId': it['loopId'], 'index': i}
                                         for it, i in zip(item['effectRef']['iterations'], indices)]}, state)
                        for item in result['effectDisposition']
                        for eid, indices, state in effects
                        if item['effectRef']['effectId'] == eid and state == 'UNKNOWN']
            assert actual == expected, (call['id'], 'effect-instance mismatch', actual, expected)
        tested += 1

    fixture(default, envelope=False)
    fixture(default, with_effects=False)
    fixture(default, 200, business='UNKNOWN', local_failure=True)
    fixture(default, business='SUCCESS')
    fixture(default, 200)
    fixture(failure, 'NOT_RETURNED', business='UNKNOWN', terminal_failure=True)
    fixture(failure, 200, business='BUSINESS_FAILURE', terminal_failure=True)
    for case in handling['cases'][1:]:
        discriminator = case['when']['all'][-1]
        assert discriminator['args'][1]['literal'] == definition['id']
        expected = case['flow'][0]['result']
        for end_id in discriminator['args'][2]['literal']:
            source_end = index['ends'][end_id]
            status, business = source_end['http']['status'], source_end['business']['status']
            assert business in ('SUCCESS', 'NO_OP')
            fixture(case, status, end_id, business)
            fixture(case, status, end_id, business, local_failure=True)
            fixture(default, status, business=business)
            fixture(failure, status, end_id, business, terminal_failure=True)
            fixture(default, 'NOT_RETURNED', end_id, business)
            assert expected['business']['status'] == business or end_id == 'disabledSuccess'
            assert expected['background']['status'] != 'COMPLETED'
    return tested


def behavior_check(b, defs):
    assert b['dslVersion'] == '0.2.8' and b['kind'] == 'Behavior' and b['goal'] and b['name']
    inputs = {i['id']: i for i in b['inputs']}
    assert len(inputs) == len(b['inputs'])
    assert b['review']['external']['status'] == 'NOT_REQUESTED'
    assert b['review']['structure'] == 'PASS'
    assert b['requires'] and b['scenarios'] and b['unresolved'] and isinstance(b['constraints'], list)
    initial = {key for key, value in inputs.items() if value['required'] is True}
    by_id, calls = {}, {}
    tests = 0

    def step(n):
        assert n['id'] not in by_id and re.fullmatch('[A-Za-z][A-Za-z0-9_]*', n['id']), n['id']
        by_id[n['id']] = n

    def terminal(n, caller=None):
        step(n)
        result = n['result']
        assert n['kind'] == 'END' and result['http'] == HTTP_NA and result['failures'] == []
        for effect in result['effectDisposition']:
            key = effect['effectRef']
            assert caller and key['callId'] == caller['id'] and key['definitionRef'] == caller['endpointRef']
            _, loops, category = defs[key['definitionRef']][1]['effects'][key['effectId']]
            assert category != 'asyncEffects'
            assert [x['loopId'] for x in key['iterations']] == list(loops)
            if loops:
                quantified = effect['quantification']['forEach']
                assert [x['loopId'] for x in quantified] == list(loops)
                assert all(x['domain'] == 'REACHED_ITERATIONS' for x in quantified)
                assert [x['index']['ref'] for x in key['iterations']] == ['$quantifiers.' + x['variable'] for x in quantified]
            assert effect['state'] == 'UNKNOWN'
            evidence(effect['evidence'])

    def flow_check(flow, guaranteed, request):
        nonlocal tests
        assert len(flow) == 1, (b['id'], flow)
        n = flow[0]
        kind = n['kind']
        if kind == 'END':
            terminal(n)
            return
        step(n)
        if kind == 'SWITCH':
            assert n['select']['ref'] == '$behavior.inputs.operation'
            assert {c['when']['eq'][1]['literal'] for c in n['cases']} == set(inputs['operation']['type']['enum'])
            for case in n['cases']:
                value = case['when']['eq'][1]['literal']
                flow_check(case['flow'], guaranteed, {**request, INPUT + 'operation': value})
            flow_check(n['default']['flow'], guaranteed, request)
        elif kind == 'DECISION':
            condition = n['condition']
            required = {x['exists']['ref'].removeprefix(INPUT) for x in condition['all']}
            assert required <= set(inputs)
            assert evaluate(condition, {INPUT + k: 1 for k in required}, None)
            for absent in required:
                assert not evaluate(condition, {INPUT + k: 1 for k in required - {absent}}, None)
                tests += 1
            flow_check(n['then'], guaranteed | required, {**request, **{INPUT+k: 1 for k in required}})
            flow_check(n['else'], guaranteed, request)
        else:
            assert kind == 'CALL'
            calls[n['id']] = n
            d, idx = defs[n['endpointRef']]
            check_call(n, d, inputs, guaranteed)
            evidence(n['evidence'])
            assert not any(x.startswith('$calls.') for x in binding_refs(n['with']))
            handling = n['resultHandling']
            for case in handling['cases'] + [handling['default']]:
                if case['control']['kind'] == 'PROPAGATE_FAILURE':
                    assert not case['flow']
                else:
                    assert case['control']['kind'] == 'END' and len(case['flow']) == 1
                    terminal(case['flow'][0], n)
            tests += case_counterexamples(n, d, idx, b['scenarios'], request)

    flow_check(b['flow'], initial, {INPUT+k: 1 for k in initial})
    assert len({s['id'] for s in b['scenarios']}) == len(b['scenarios'])
    for scenario in b['scenarios']:
        refs = scenario['flowRefs']
        assert refs and set(refs) <= by_id.keys()
        assert len([x for x in refs if x in calls]) <= 1
        for r in binding_refs(scenario):
            if r.startswith('$calls.'):
                assert r.split('.')[1] in refs, (scenario['id'], r)
        evidence(scenario['evidence'])
    for r in binding_refs(b):
        if r.startswith(INPUT):
            assert r.removeprefix(INPUT) in inputs, (b['id'], r)
    return calls, tests


def validate_gate(entry, raw, d, record):
    assessed = entry['section7Assessment']
    assert sha(GT / entry['definition']['definitionRef']) == assessed['reviewedDefinitionSha256']
    assert record['id'] == d['id'] and record['definitionRef'] == entry['definition']['definitionRef']
    assert record['reviewStatus'] in ('INTERNAL_REVIEWED', 'INTERNAL_REVIEWED_WITH_LIMITS')
    assert all(record['checks'][key]['scope'] and record['checks'][key]['result'] for key in SCOPES)
    assert all(record['definitions'].get(key) for key in raw['section7']['allowedUsesFields'])
    assert all(record['definitions'].get(key) for key in raw['section7']['forbiddenUseFields'])
    assert d['dslVersion'] == raw['definition']['dslVersion'] == entry['definition']['dslVersion']
    assert d['review']['extraction'] == 'SOURCE_TRACED' and d['review']['structure'] == 'PASS'
    assert raw['section7']['sourcePathGate'] == 'PASS_WITH_LIMITS'
    assert d['review']['semantics'] in ('INTERNAL_REVIEWED', 'INTERNAL_REVIEWED_WITH_LIMITS', 'NEEDS_REVIEW')
    assert raw['permittedSourceInputIds'] == [x['id'] for x in d['inputs']]
    assert raw['permittedSourceOutputIds'] == [x['id'] for x in d['outputs']]
    assert set(record['definitions']['existingUnresolvedIds']) == {x['id'] for x in d['unresolved']}


def validate_relation(c, actual, defs, calls):
    r = resolve(actual['candidateRelationRef'])
    mode = r['stage4Use']['mode']
    assert r in c['relationships'] and actual['id'] == r['id'] and actual['stage4Mode'] == mode
    assert actual['disposition'] in MODE[mode]
    assert actual['requiredConditions'] == r['requiredConditions']
    assert actual['parameterDependencies'] == r['parameterDependencies']
    assert actual['ifConditionFalseOrValueUnavailable'] == r['ifConditionFalseOrValueUnavailable']
    assert not r['stage4Use']['autoReplayHttp'] and not r['stage4Use']['autoExpandWorker']
    assert r['stage4Use']['requiresStage3ExternalPassed']
    assert r['stage4Use']['requiresSatisfiedConditions'] and r['stage4Use']['requiresAvailableParameters']
    evidence(r['sourceEvidence'])
    producer, consumer = r['fromDefinition']['id'], r['toDefinition']['id']
    for role, did in (('from', producer), ('to', consumer)):
        use = resolve(actual[role + 'UseRef'])
        assert use['definition']['id'] == did and use in c['definitionUses']
    if mode in ('BLOCKED', 'SOURCE_OBSERVATION_ONLY'):
        assert 'consumerCall' not in actual and 'consumerRoot' not in actual
        return 0
    for role in ('producer', 'consumer'):
        assert actual[role + 'Use']['sourcePathGate'] == 'PASS_WITH_LIMITS'
    if 'producerCall' in actual:
        location = actual['producerCall']
        assert calls[(location['behaviorId'], location['callId'])]['endpointRef'] == producer
    if mode == 'DIRECT_SERVICE_IN_ORIGINAL_ROOT':
        assert actual['originalRoot']['id'] == producer and actual['httpLocatorOnly']['id'] == consumer
        assert 'consumerCall' not in actual
        assert set(actual['sourceNodeIds']) <= defs[producer][1]['steps'].keys()
        for block in actual['inheritedWorkerBindingBlocks']:
            assert block['nodeId'] in defs[producer][1]['steps'] and block['assemblyBinding'] == 'BLOCKED'
        return 0

    producer_doc, producer_index = defs[producer]
    consumer_doc, _ = defs[consumer]
    if actual['kind'] in ('EXPLICIT_TASK_SCHEDULE', 'IN_MEMORY_DISPATCH'):
        assert actual['consumerRoot'] == r['toDefinition']
        for node in actual['sourceDefinitionNodes']:
            if node['ref'].startswith(r['fromDefinition']['definitionRef'] + '#'):
                assert pointer(producer_doc, node['ref'].partition('#')[2])['id'] == node['id']
        for site in actual['producerSites']:
            source_node = producer_index['steps'][site['sourceNodeId']]
            assert source_node['kind'] in ('ASYNC_SCHEDULE', 'ACTION')
            if source_node['kind'] == 'ASYNC_SCHEDULE':
                assert source_node['continuationRef'] == consumer and source_node['with'] == site['sourceBindings']
            else:
                assert any(x.get('id') == consumer and x.get('with') == site['sourceBindings'] for x in producer_doc['continuations'])
            assert set(site['sourceBindings']) == {x['id'] for x in consumer_doc['inputs']}
            for effect in site['sourceEffects']:
                e_step, loops, category = producer_index['effects'][effect['effectId']]
                assert e_step == site['sourceNodeId'] and category == effect['category']
                assert [x['loopId'] for x in effect['iterations']] == list(loops)
                if 'producerCall' in actual:
                    assert effect['callId'] == actual['producerCall']['callId']
                else:
                    assert effect['executionIdentity']
    if actual['kind'] == 'FRAMEWORK_COMPLETION_HOOK':
        assert set(actual['with']) == {x['id'] for x in consumer_doc['inputs']} == {'task'}
        assert actual['with']['task']['type'] == consumer_doc['inputs'][0]['type']
    if 'consumerCall' in actual:
        location = actual['consumerCall']
        call = calls[(location['behaviorId'], location['callId'])]
        assert call['endpointRef'] == consumer
        assert call['with']['path']['behandlingId'] == {'ref': INPUT + 'behandlingId'}
    return 1


def check_source_cases(behaviors, relations):
    assertions = 0
    wait = behaviors[WAIT_ID]
    long_input = next(x for x in wait['inputs'] if x['id'] == 'behandlingId')
    assert long_input['type']['kotlin'] == 'Long'
    for op in ('update', 'resume'):
        match = next(s for s in wait['scenarios'] if s['id'] == op + 'AssociationObserved')['pathCondition']
        sample = dict(treatmentId=37, sameSelectedTreatment=True, consumerGuardPassed=True, priorPlaceConfirmed=True)
        env = {INPUT + 'operation': op, INPUT + 'behandlingId': 37, INPUT + 'observedActiveWait': sample,
               INPUT + 'frist': 'declared LocalDate', INPUT + 'aarsak': 'AVVENTER_DOKUMENTASJON'}
        def match_wait(_, args):
            row, expected_id, _ = args
            return row['treatmentId'] == expected_id and all(
                row[k] for k in ('sameSelectedTreatment', 'consumerGuardPassed', 'priorPlaceConfirmed'))
        assert evaluate(match, env, match_wait)
        for key in ('behandlingId', 'observedActiveWait'):
            assert not evaluate(match, {k: v for k, v in env.items() if k != INPUT + key}, match_wait)
            assertions += 1
        for change in (dict(treatmentId=38), dict(sameSelectedTreatment=False),
                       dict(consumerGuardPassed=False), dict(priorPlaceConfirmed=False)):
            assert not evaluate(match, {**env, INPUT + 'observedActiveWait': {**sample, **change}}, match_wait)
            assertions += 1

    state = relations['relation.finance-data-to-close-state']['observedStateJoin']
    assert state['key'] == ['transaksjonsId', 'chunkNr']
    def finance_match(rows, *, same_data_attempt=True, batch_finished=False):
        key = ('a', 2)
        return (same_data_attempt and not batch_finished and
                any(tuple(row[x] for x in state['key']) == key and row['erSendt'] is True for row in rows)
                and all(row['erSendt'] is True for row in rows))
    sent = dict(transaksjonsId='a', chunkNr=2, erSendt=True)
    assert finance_match([sent])
    for rows in ([], [{**sent, 'transaksjonsId': 'b'}], [{**sent, 'chunkNr': 3}],
                 [{**sent, 'erSendt': False}], [sent, {**sent, 'chunkNr': 3, 'erSendt': False}]):
        assert not finance_match(rows)
        assertions += 1
    assert not finance_match([sent], batch_finished=True)
    assert not finance_match([sent], same_data_attempt=False)
    return assertions + 2


def evidence_preserved(registry):
    current = read_gt('reconstruction-progress.yaml')
    stage3 = current['stages']['stage3']['externalReview']
    assert stage3['status'] == 'PASSED' and stage3['reviewer'] and stage3['reviewedAt']
    assert sha(GT / CANDIDATE) == stage3['reviewedCandidateSha256'] == CANDIDATE_SHA
    assert sha(GT / stage3['evidence']) == stage3['evidenceSha256'] == registry['baseline']['stage3ReviewSha256']
    assert stage3['contractVersion'] == '0.2.8' and stage3['sourceRevision'] == registry['baseline']['revision']
    inventory = reviewed_inventory()
    exceptions = {'dsl-contract.md', 'reconstruction-progress.yaml'}
    for path, digest in inventory.items():
        if path.name not in exceptions:
            assert sha(path) == digest, path
    manifest = read_gt('source-manifest.yaml')
    originals = {Path(x['path']).name: x['sha256'] for x in manifest['migrationBoundary']['preservedArtifactHashes']
                 if '/assembled-behaviors/' in x['path']}
    for name, digest in originals.items():
        assert sha(GT / 'assembled-behaviors/legacy' / name) == digest
    assert len(read_gt('assembled-behaviors/legacy/behaviors.yaml')['behaviors']) == 46
    assert all(current['stages'][s]['status'] == 'NOT_STARTED' for s in ('stage5', 'stage6'))
    return sum(path.name not in exceptions for path in inventory)


def check_frozen_consumers(bdoc, registry, frozen):
    frozen_tokens = (DUPLICATE_EFFECT_ROOT, frozen['auditOnly']['originalBehaviorId'], 'pageRead')
    def strings(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for key, item in value.items():
                yield from strings(key)
                yield from strings(item)
        elif isinstance(value, list):
            for item in value:
                yield from strings(item)

    for live in (bdoc, [row for c in registry['candidates']
                       for row in c['definitionUses'] if row is not frozen],
                 [row for c in registry['candidates'] for row in c['relationshipDispositions']],
                 [c['behaviorIds'] for c in registry['candidates']]):
        for value in strings(live):
            assert not any(token in value for token in frozen_tokens), (
                'frozen effect has a Stage 4 consumer', value)


def check_frozen_page_paths(definition):
    doc, index = definition
    steps = index['steps']
    page = steps['page']
    attempt = steps['pageHttpRequest']
    pages = steps['pages']
    assert pages['mode'] == 'SEQUENTIAL' and pages['body'][0] is page
    assert [s['id'] for s in page['flow']] == ['pageUri', 'pagePreCallLog', 'pageTryBody']
    assert [s['id'] for s in steps['pageTryBody']['flow']] == [
        'pageHttpRequest', 'pageDataOrThrow', 'pageSuccessLog']
    assert 'postForEntity' in attempt['target']
    assert attempt['with']['request']['args']['side'] == {'ref':'$loop.pages.item'}
    assert page['externalEffects'][0]['id'] == attempt['externalEffects'][0]['id'] == 'pageRead'
    dispositions = [item for m in walk(doc) for item in m.get('effectDisposition', [])
                    if item.get('effectRef', {}).get('effectId') == 'pageRead']
    assert len(dispositions) == 17 and len({id(m) for m in dispositions}) == 14
    for item in dispositions:
        assert item['sourceStep'] == 'pageHttpRequest'
        assert [it['loopId'] for it in item['effectRef']['iterations']] == ['pages']
    assert any('producing step page' in item['when']['predicate']
               for item in dispositions if isinstance(item['when'], dict))

    criteria = steps['noCriteria']['condition']
    empty = {key: None for key in binding_refs(criteria)}
    assert evaluate(criteria, empty, None)
    assert steps['noCriteria']['then'][0]['id'] == 'badCriteria'
    assert not evaluate(criteria, {**empty, '$endpoint.inputs.navn':'NAV'}, None)

    # Finite source-order comparison. These are observations for the frozen root,
    # never decoded Stage 4 effects from the ambiguous source result.
    before_post = [s['id'] for s in page['flow'][:2]]
    after_entry = [s['id'] for s in steps['pageTryBody']['flow']]
    order = [*before_post, *after_entry]
    reached_cases = [
        (False, [], (), False),
        (True, ['pageUri'], (), False),
        (True, ['pagePreCallLog'], (), False),
        (True, ['pageHttpRequest'], ((0, 'REQUEST_OUTCOME_UNKNOWN'),), False),
        (True, ['pageDataOrThrow'], ((0, 'RESPONSE_OBSERVED'),), False),
        (True, ['pageSuccessLog'], ((0, 'RESPONSE_OBSERVED'),), False),
        (True, [None, 'pageHttpRequest'], ((0, 'RESPONSE_OBSERVED'), (1, 'REQUEST_OUTCOME_UNKNOWN')), False),
        (True, [None, 'pagePreCallLog'], ((0, 'RESPONSE_OBSERVED'),), False),
        (True, [None, None], ((0, 'RESPONSE_OBSERVED'), (1, 'RESPONSE_OBSERVED')), True),
    ]
    for has_criteria, stops, wanted, expected_return in reached_cases:
        observations = []
        completed = has_criteria
        for iteration, stop in enumerate(stops if has_criteria else []):
            for step in order:
                if step == 'pageHttpRequest':
                    state = 'REQUEST_OUTCOME_UNKNOWN' if stop == step else 'RESPONSE_OBSERVED'
                    observations.append((iteration, state))
                if step == stop:
                    completed = False
                    break
            if stop is not None:
                break
        assert tuple(observations) == wanted and completed == expected_return
    return len(reached_cases)


def reject(action, detail, error=AssertionError):
    try:
        action()
    except error as exc:
        assert detail in str(exc), exc
    else:
        raise AssertionError(('mutation accepted', detail))


def check_mutations(behaviors, defs, bdoc, registry, frozen):
    behavior = behaviors[WAIT_ID]
    call, = [n for n, _ in nodes(behavior['flow']) if n['id'] == 'place']
    d, index = defs[call['endpointRef']]
    request = {INPUT+key:1 for key in ('behandlingId','frist','aarsak')}
    request[INPUT+'operation'] = 'place'
    missing_guard = deepcopy(call)
    when = missing_guard['resultHandling']['default']['flow'][0]['result']['effectDisposition'][0]['when']
    assert 'exists' in when['all'][0]
    # Remove the existence gate and leave the original unguarded predicate.
    when.clear()
    when.update(deepcopy(call['resultHandling']['default']['flow'][0]['result']['effectDisposition'][0]['when']['all'][-1]))
    reject(lambda: case_counterexamples(missing_guard,d,index,behavior['scenarios'],request), 'missing reference')

    conflicting = deepcopy(behavior['scenarios'])
    normal, = [s for s in conflicting if s['id']=='placeOutcome1']
    parts = normal['pathCondition']['all']
    earlier = {'not':call['resultHandling']['cases'][0]['when']}
    parts.remove(earlier)
    reject(lambda: case_counterexamples(call,d,index,conflicting,request), 'result scene overlap or gap')

    consuming = deepcopy(bdoc)
    consuming['behaviors'][0]['scenarios'][0]['expected']['effectRef'] = {
        'definitionRef':DUPLICATE_EFFECT_ROOT, 'effectId':'pageRead', 'callId':'invoke',
        'iterations':[{'loopId':'pages','index':0}]}
    reject(lambda: check_frozen_consumers(consuming, registry, frozen), 'frozen effect has a Stage 4 consumer')
    return ('missingEnvelopeGuard', 'conflictingSuccessScenario', 'ambiguousPageReadConsumer')


def check_yaml_loader():
    for sample, diagnostic in (
        ('a: 1\na: 2\n', 'duplicate key'),
        ('a: &a {x: 1}\nb: {<<: *a}\n', 'YAML merge key is prohibited'),
        ('a: &a {x: 1}\nb: {<<: *a, <<: *a}\n', 'YAML merge key is prohibited'),
    ):
        reject(lambda: yaml.load(sample, Loader=StrictLoader), diagnostic, ValueError)
    frozen_history = 'a: &a {x: 1}\nb: {<<: *a, <<: *a}\n'
    reject(lambda: yaml.load(frozen_history, Loader=HistoricalMergeLoader), 'duplicate key', ValueError)
    assert yaml.load('a: &a {x: 1}\nb: {<<: *a, x: 2}\n',
                     Loader=HistoricalMergeLoader)['b'] == {'x':2}
    return 4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--behaviors', type=Path, default=GT / 'assembled-behaviors/behaviors.yaml')
    parser.add_argument('--disposition', type=Path, default=GT / 'reviews/stage-4-disposition.yaml')
    args = parser.parse_args()
    bdoc, registry = read(args.behaviors), read(args.disposition)
    previous = read_gt(CANDIDATE)
    preserved_count = evidence_preserved(registry)
    candidates = {c['id']: c for c in previous['candidates']}
    inventory = {a['definition']['id']: a for a in previous['inventory']}
    used = {x['id'] for c in candidates.values() for x in c['participants']}
    defs = {}
    for did, entry in inventory.items():
        definition_ref = entry['definition']['definitionRef']
        assert sha(GT / definition_ref) == entry['section7Assessment']['reviewedDefinitionSha256']
        if did == TAX_TEST:
            try:
                read_gt(definition_ref)
            except ValueError as error:
                assert "duplicate key 'evidence'" in str(error)
            else:
                raise AssertionError('Expected frozen tax test duplicate evidence')
        elif did in used:
            d = read(GT / definition_ref, HistoricalMergeLoader)
            assert d['id'] == did and d['source']['treeSha256'] == previous['baseline']['treeSha256']
            defs[did] = (d, definition_index(d))
    assert defs[AGE_LETTER][0]['review']['extraction'] == 'IN_PROGRESS'

    behaviors = {x['id']: x for x in bdoc['behaviors']}
    assert len(behaviors) == len(bdoc['behaviors']) == registry['counts']['behaviors']
    calls, fixtures = {}, 0
    for bid, b in behaviors.items():
        checked, examples = behavior_check(b, defs)
        calls.update({(bid, call_id): call for call_id, call in checked.items()})
        fixtures += examples

    frozen_uses = []
    rels, actual_candidates, covered_calls, reviewed_uses = {}, set(), set(), 0
    for entry in registry['candidates']:
        cid = entry['candidateId']
        c = candidates[cid]
        assert cid not in actual_candidates and c == resolve(entry['candidateRef'])
        actual_candidates.add(cid)
        scope = c['stage4Scope']
        assert [x['definition']['id'] for x in entry['locationOnly']] == scope['locationOnlyDefinitionIds']
        assert [x['definition']['id'] for x in entry['definitionUses']] == scope['independentSourceUseDefinitionIds']
        covered_behaviors = set()
        for use in entry['definitionUses']:
            did = use['definition']['id']
            d, index = defs[did]
            raw = resolve(use['candidateRef'])
            assert raw in c['definitionUses'] and use['definition'] == raw['definition']
            assert use['stage2ReviewRecord'] == raw['section7']['stage2ReviewRecord']
            validate_gate(inventory[did], raw, d, resolve_review_record(use['stage2ReviewRecord']))
            assert use['inputIds'] == raw['permittedSourceInputIds'] and use['outputIds'] == raw['permittedSourceOutputIds']
            reviewed_uses += 1
            if use['disposition'] == 'ASSEMBLED_HTTP':
                key = (use['behaviorId'], use['callId'])
                assert calls[key]['endpointRef'] == did and use['routes'] == d['routes']
                assert use['candidateRef'] in {u['candidateRef'] for u in behaviors[use['behaviorId']]['review']['sourceUses']}
                covered_calls.add(key)
                covered_behaviors.add(use['behaviorId'])
            elif use['disposition'] == 'FROZEN_HTTP_ASSEMBLY':
                assert did == DUPLICATE_EFFECT_ROOT and index['ambiguous'] == {'pageRead'}
                assert use['auditOnly']['declarationSteps'] == ['page', 'pageHttpRequest']
                assert use['auditOnly']['iterationLoop'] == 'pages' and use['auditOnly']['effectId'] == 'pageRead'
                assert use['reason'] and use['reopenWhen']
                assert not ({'behaviorId', 'callId', 'excludedEffectIds'} & use.keys())
                frozen_uses.append(use)
            elif use['disposition'] == 'BOUNDED_SOURCE_FRAGMENT':
                assert did in FROZEN_ROOTS and use['reason']
            else:
                assert d['kind'] == 'Continuation' and did not in FROZEN_ROOTS
                assert use['trigger'] == d['trigger'] and use['flowRef'].endswith('#/flow')
        assert set(entry['behaviorIds']) == covered_behaviors
        assert [x['id'] for x in entry['relationshipDispositions']] == [x['id'] for x in c['relationships']]
        for relation in entry['relationshipDispositions']:
            assert relation['id'] not in rels
            rels[relation['id']] = relation
            validate_relation(c, relation, defs, calls)
        relationship_ids = {}
        for mode in MODE:
            relationship_ids[mode] = [
                r['id'] for r in entry['relationshipDispositions'] if r['stage4Mode'] == mode]
        conditional_modes = {'CONDITIONAL_WITH_EVIDENCE', 'DIRECT_SERVICE_IN_ORIGINAL_ROOT'}
        assert [r['id'] for r in entry['relationshipDispositions']
                if r['stage4Mode'] in conditional_modes] == scope['conditionalRelationshipIds']
        assert relationship_ids['BLOCKED'] == scope['blockedRelationshipIds']
        assert relationship_ids['SOURCE_OBSERVATION_ONLY'] == scope['observationOnlyRelationshipIds']
        assert sum(len(r.get('inheritedWorkerBindingBlocks', [])) for r in entry['relationshipDispositions']) == len(scope['inheritedWorkerBindingBlocks'])

    assert actual_candidates == candidates.keys() and covered_calls == calls.keys()
    assert len(calls) == registry['counts']['httpCalls']
    modes = Counter(x['stage4Mode'] for x in rels.values())
    assert modes == registry['counts']['relationshipModes'] == {
        'CONDITIONAL_WITH_EVIDENCE': 44, 'DIRECT_SERVICE_IN_ORIGINAL_ROOT': 3,
        'BLOCKED': 19, 'SOURCE_OBSERVATION_ONLY': 4,
    }
    assert {x['definition']['id'] for x in registry['standalone']} == {
        i['definition']['id'] for i in inventory.values() if i['disposition'] == 'STANDALONE'}
    assert [x['definition']['id'] for x in registry['standalone'] if x['status'] == 'FROZEN'] == [TAX_TEST]
    assert len(registry['historicalBareOutboxDeclarations']) == 9
    assert all(x['disposition'] == 'NOT_ADOPTED' and x['fileReferenceAllowed'] is False and x['assemblyAllowed'] is False
               for x in registry['historicalBareOutboxDeclarations'])
    frozen, = frozen_uses
    check_frozen_consumers(bdoc, registry, frozen)
    page_examples = check_frozen_page_paths(defs[DUPLICATE_EFFECT_ROOT])
    regressions = check_mutations(behaviors, defs, bdoc, registry, frozen)
    yaml_examples = check_yaml_loader()
    source_examples = check_source_cases(behaviors, rels)
    conditional = [x for x in rels.values() if x['stage4Mode'] == 'CONDITIONAL_WITH_EVIDENCE']
    gate_cases = 0
    for relation in conditional:
        guards = tuple(True for _ in relation['requiredConditions'])
        available = tuple(True for _ in relation['parameterDependencies'])
        def permits(conditions, inputs, stage3_passed=True, uses_passed=True):
            return stage3_passed and uses_passed and all(conditions) and all(inputs)
        assert permits(guards, available)
        assert not permits(guards, available, stage3_passed=False)
        assert not permits(guards, available, uses_passed=False)
        gate_cases += 2
        for i in range(len(guards)):
            assert not permits(guards[:i] + (False,) + guards[i + 1:], available)
            gate_cases += 1
        for i in range(len(available)):
            assert not permits(guards, available[:i] + (False,) + available[i + 1:])
            gate_cases += 1
        if relation['kind'] == 'EXPLICIT_TASK_SCHEDULE':
            assert relation['ifOnlySavedOrLaunched'].endswith('UNKNOWN。') and '同一 Task' in relation['activation']
    print(json.dumps(dict(status='PASS', candidates=len(actual_candidates), behaviors=len(behaviors),
                          httpCalls=len(calls), definitionUses=reviewed_uses, relationshipModes=modes,
                          frozenHttpAssemblyUses=len(frozen_uses), frozenPagePathCounterexamples=page_examples,
                          detectedMutations=regressions, strictYamlCounterexamples=yaml_examples,
                          preservedStage2InventoryFiles=preserved_count, callAndInputCounterexamples=fixtures,
                          waitAndFinanceCounterexamples=source_examples, relationGateCounterexamples=gate_cases,
                          taskSaveOnlyBoundaries=sum(r['kind'] == 'EXPLICIT_TASK_SCHEDULE' for r in conditional)),
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
