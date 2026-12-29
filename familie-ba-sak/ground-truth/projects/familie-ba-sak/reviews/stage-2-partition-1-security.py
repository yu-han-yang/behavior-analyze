#!/usr/bin/env python3
"""Read-only patch proposal for the source-traced context/fold boundary.

This does not write files, authorize review completion, or certify a definition.
The owner reads source and applies each proposed patch explicitly.
"""
import argparse
import copy
import difflib
import json
import re
from pathlib import Path
import yaml

SOURCE = 'src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/SikkerhetContext.kt'


def evidence(handler, start, end):
    return [{'path': SOURCE, 'handler': handler, 'lines': {'start': start, 'end': end}}]


def context(prefix, groups=False, name=False):
    """Exact acquisition catch; fold projection is a later uncaught action."""
    start, end = (83, 92) if groups else ((41, 47) if name else (25, 31))
    ev = evidence('hentGrupper' if groups else ('hentSaksbehandlerNavn' if name else 'hentSaksbehandler'), start, end)
    fallback = [] if groups else ('System' if name else 'VL')
    typ = 'List<String>' if groups else 'String'
    def ref(step, field):
        return {'ref': '$steps.' + step + '.result.' + field}
    def action(suffix, target, result, **extra):
        return dict(id=prefix + suffix, kind='ACTION', action='COMPUTE',
                    target=target, with_={}, result=result, evidence=ev, **extra)
    def fix(x):
        if isinstance(x, dict):
            return {('with' if k == 'with_' else k): fix(v) for k, v in x.items()}
        if isinstance(x, list):
            return [fix(v) for v in x]
        return x
    acquired = prefix + 'Acquire'
    read = prefix + 'Read'
    caught = prefix + 'Caught'
    project = prefix + 'Project'
    choose = prefix + 'Projected'
    result = {'http': {'status': 'UNKNOWN', 'bodyPresent': 'UNKNOWN'},
              'business': {'status': 'UNKNOWN', 'code': None,
                           'meaning': 'Acquisition Throwable caught only here; diagnostic retained, helper fallback continues'},
              'background': {'status': 'NOT_APPLICABLE', 'continuationRefs': []},
              'failures': [{'kind': 'TECHNICAL', 'reason': 'Context acquisition failed',
                            'step': read, 'exception': 'Throwable',
                            'mapping': 'runCatching acquisition then fold.onFailure', 'evidence': ev}],
              'effectDisposition': []}
    acquire = action('Acquire', 'Result.runCatching ONLY holder construction and tokenValidationContext access', {
        'succeeded': {'type': 'Boolean', 'bindings': [
            {'when': {'predicate': 'Acquisition body completed normally', 'args': []}, 'literal': True},
            {'when': {'predicate': 'Acquisition catch completed', 'args': []}, 'from': ref(caught, 'succeeded')}]},
        'context': {'type': 'TokenValidationContext', 'availableWhen': 'Acquisition succeeded only',
                    'from': ref(read, 'context')}
    }, flow=[dict(id=read, kind='ACTION', action='READ', target='Construct SpringTokenValidationContextHolder and access tokenValidationContext',
                  with_={}, result={'context': {'type': 'TokenValidationContext'}}, evidence=ev)],
        onFailure=[{'when': {'predicate': 'Throwable escapes acquisition block only', 'args': [], 'evidence': ev},
                    'handling': 'SOURCE_CATCH', 'handlerEvidence': ev, 'result': result,
                    'flow': [action('Caught', 'fold.onFailure fallback state; no claim projection',
                                    {'succeeded': {'type': 'Boolean', 'literal': False}})],
                    'control': {'kind': 'NEXT'}}])
    projection = action('Project', 'fold.onSuccess getClaims azuread then get groups; unsafe nullable List<String> cast' if groups else
                        ('fold.onSuccess getClaims azuread then get name then nullable toString; preserve blank/non-null values' if name else
                         'fold.onSuccess getClaims azuread then get NAVident then nullable toString; preserve blank/non-null values'),
                        {'nullable': {'type': typ + '?'}}, withBinding={'context': ref(acquired, 'context')})
    projection['with_'] = {'context': ref(acquired, 'context')}
    projection.pop('withBinding')
    projection['onFailure'] = [{'when': {'predicate': 'Claim lookup/toString/cast throws outside runCatching', 'args': [], 'evidence': ev},
                               'handling': 'PROPAGATE', 'handlerEvidence': ev,
                               'result': dict(result, business={'status': 'UNKNOWN', 'code': None,
                                                               'meaning': 'Projection failure propagates; no acquisition fallback and no helper result'},
                                              failures=[{'kind': 'TECHNICAL', 'reason': 'fold.onSuccess projection failed',
                                                         'step': project, 'exception': 'Throwable', 'mapping': 'Propagate; actual SDK/advice mapping UNKNOWN', 'evidence': ev}]),
                               'control': {'kind': 'PROPAGATE_FAILURE'}}]
    null_choice = {'id': prefix + 'Null', 'kind': 'DECISION',
                   'condition': {'eq': [ref(project, 'nullable'), {'literal': None}]},
                   'then': [action('NullValue', 'Normal-null Elvis fallback', {'value': {'type': typ, 'literal': fallback}})],
                   'else': [action('Value', 'Non-null projected value', {'value': {'type': typ, 'from': ref(project, 'nullable')}})], 'evidence': ev}
    choose_node = {'id': choose, 'kind': 'DECISION', 'condition': {'eq': [ref(acquired, 'succeeded'), {'literal': True}]},
                   'then': [projection, null_choice],
                   'else': [action('Fallback', 'Acquisition failure fold.onFailure literal', {'value': {'type': typ, 'literal': fallback}})], 'evidence': ev}
    return fix(action('', 'Source context helper; acquisition catch precedes uncaught fold.onSuccess projection', {
        'value': {'type': typ, 'bindings': [
            {'when': {'predicate': 'Acquisition failure branch completed', 'args': []}, 'from': ref(prefix + 'Fallback', 'value')},
            {'when': {'predicate': 'Acquisition success and projected null', 'args': []}, 'from': ref(prefix + 'NullValue', 'value')},
            {'when': {'predicate': 'Acquisition success and projected non-null', 'args': []}, 'from': ref(prefix + 'Value', 'value')}]}
    }, flow=[acquire, choose_node]))


def expand(boundary):
    node = copy.deepcopy(boundary)
    prefix = node['id'] + '_'
    if not node.get('flow'):
        raise ValueError('Expected previously expanded source role graph')
    system = node['flow'][0]
    if system.get('kind') != 'DECISION':
        raise ValueError('Expected SYSTEM decision first')
    principal = context(prefix + 'principal')
    system['condition'] = {'eq': [{'ref': '$steps.' + principal['id'] + '.result.value'}, {'literal': 'VL'}]}
    groups = system['else'][0]
    if not groups['id'].endswith('_groups'):
        raise ValueError('Expected groups reader')
    expanded_groups = context(groups['id'], groups=True)
    expanded_groups['result']['groups'] = expanded_groups['result'].pop('value')
    system['else'][0] = expanded_groups
    selected = next(s for s in node['flow'] if s['id'].endswith('_selected'))
    # These first-flow boundaries call the interceptor's minimum VEILEDER
    # helper, which returns the requested minimum on non-system success.
    for binding in selected['result']['role']['bindings']:
        origin = binding.get('from', {}).get('ref', '')
        if any(origin.endswith('_' + role + '.result.role') for role in ('BESLUTTER', 'SAKSBEHANDLER', 'VEILEDER')):
            binding.pop('from')
            binding['literal'] = 'VEILEDER'
    selected['target'] = 'Source minimum-role merge: SYSTEM on principal VL; non-system highest level >= VEILEDER returns requested VEILEDER, otherwise UKJENT; branch-specific origins guarded'
    node['flow'].insert(0, principal)
    denied = next(s for s in node['flow'] if s['id'].endswith('_denied'))
    if denied['then'] and denied['then'][0].get('kind') == 'END':
        denial_principal = context(prefix + 'denialPrincipal')
        denied['then'].insert(0, denial_principal)
        denied['then'].insert(1, {'id': prefix + 'denialLog', 'kind': 'ACTION', 'action': 'SYNC_CALL',
                                  'target': 'logger.info with separately read principal, then response.sendError403; each can throw before END',
                                  'with': {'principal': {'ref': '$steps.' + denial_principal['id'] + '.result.value'}},
                                  'result': {'sent403': {'type': 'Boolean', 'literal': True}},
                                  'evidence': [{'path': 'src/main/kotlin/no/nav/familie/ba/sak/common/http/interceptor/RolletilgangInterceptor.kt',
                                                'handler': 'preHandle denial', 'lines': {'start': 21, 'end': 25}}]})
        denied['else'] = [{'id': prefix + 'superPreHandle', 'kind': 'ACTION', 'action': 'SYNC_CALL',
                            'target': 'HandlerInterceptor.super.preHandle actual source call; default implementation/SDK behavior UNKNOWN',
                            'with': {}, 'result': {'allowed': {'type': 'Boolean'}},
                            'evidence': [{'path': 'src/main/kotlin/no/nav/familie/ba/sak/common/http/interceptor/RolletilgangInterceptor.kt',
                                          'handler': 'preHandle super', 'lines': {'start': 17, 'end': 20}}]}]
        node['result']['allowed'] = {'type': 'Boolean', 'from': {'ref': '$steps.' + prefix + 'superPreHandle.result.allowed'},
                                      'availableWhen': 'Non-denied branch completed; false framework gate behavior requires runtime evidence'}
    return node


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('definition')
    parser.add_argument('--fresh-global', action='store_true')
    parser.add_argument('--local-role', help='Replace a top-level action role guard with a source-traversable graph')
    parser.add_argument('--minimum', default='SAKSBEHANDLER')
    args = parser.parse_args()
    path = Path(args.definition)
    old = path.read_text()
    doc = yaml.load(old, Loader=yaml.CSafeLoader)
    original = next(s for s in doc['flow'] if s['id'] == args.local_role) if args.local_role else doc['flow'][0]
    gt = Path(__file__).resolve().parents[1]
    if args.local_role:
        template = yaml.load((gt / 'endpoint-facts/definitions/op.http.tilbakekreving-controller.hent-forhandsvisning-varselbrev.yaml').read_text(), Loader=yaml.CSafeLoader)['flow'][2]
        updated = json.loads(json.dumps(template, ensure_ascii=False).replace('previewRole', args.local_role))
        updated['target'] = 'TilgangService.verifiserHarTilgangTilHandling; highest role then source minimum comparison, name evaluation before denial throw'
        handling = {'role': 'journalføre', 'birthRole': 'opprette behandling fra hendelse',
                    'previewRole': 'hent forhåndsvisning av varselbrev for tilbakekreving'}.get(args.local_role)
        if handling is None:
            raise ValueError('Caller handling must be explicitly source-bound')
        updated['with'] = dict(minimumBehandlerRolle={'literal': args.minimum}, handling={'literal': handling})
        system = updated['flow'][0]
        principal = context(args.local_role + '_principal')
        system['condition'] = {'eq': [{'ref': '$steps.' + principal['id'] + '.result.value'}, {'literal': 'VL'}]}
        group_node = context(system['else'][0]['id'], groups=True)
        group_node['result']['groups'] = group_node['result'].pop('value')
        system['else'][0] = group_node
        updated['flow'].insert(0, principal)
        denied = updated['flow'][-1]
        denied['condition']['args'][0] = {'literal': args.minimum}
        name_node = context(args.local_role + '_denialName', name=True)
        denied['then'].insert(0, name_node)
        denied['then'][-1]['with'] = {'name': {'ref': '$steps.' + name_node['id'] + '.result.value'},
                                     'minimum': {'literal': args.minimum}, 'handling': updated['with']['handling']}
        updated['evidence'] = [{'path': 'src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/TilgangService.kt', 'handler': 'verifiserHarTilgangTilHandling', 'lines': {'start': 33, 'end': 42}}]
    elif args.fresh_global:
        template = yaml.load((gt / 'endpoint-facts/definitions/op.http.journalforing-controller.hent-dokument.yaml').read_text(), Loader=yaml.CSafeLoader)['flow'][0]
        updated = json.loads(json.dumps(template, ensure_ascii=False).replace('boundary', original['id']))
        updated['evidence'] = [{'path': doc['source']['path'], 'handler': doc['source']['handler'], 'lines': doc['source']['lines']}]
    else:
        updated = expand(original)
    if not args.local_role:
        denied = next(s for s in updated['flow'] if s['id'].endswith('_denied'))
        prefix = updated['id'] + '_'
        if len(denied['else']) == 1 and denied['else'][0]['id'].endswith('_superPreHandle'):
            ev = denied['else'][0]['evidence']
            denied['else'].append({'id': prefix + 'superGate', 'kind': 'DECISION',
                'condition': {'eq': [{'ref': '$steps.' + prefix + 'superPreHandle.result.allowed'}, {'literal': False}]},
                'then': [{'id': prefix + 'superStopped', 'kind': 'END',
                    'result': {'http': {'status': 'UNKNOWN', 'bodyPresent': 'UNKNOWN'},
                        'business': {'status': 'UNKNOWN', 'code': None, 'meaning': 'Superclass returned false; source handler gate stops, no source-defined 403 sendError in this branch'},
                        'background': {'status': 'NOT_APPLICABLE', 'continuationRefs': []},
                        'failures': [], 'effectDisposition': []}, 'evidence': ev}],
                'else': [], 'evidence': ev})
            updated['result']['allowed'] = {'type': 'Boolean', 'literal': True,
                'availableWhen': 'Source non-denied branch and superclass true completed; false branch ended root'}
    # Existing owned repaired definitions are JSON-compatible YAML; preserve all
    # bytes outside the one first-flow subtree rather than expand all aliases.
    needle = '\n'.join('    ' + s for s in json.dumps(original, ensure_ascii=False, indent=2).splitlines())
    replacement = '\n'.join('    ' + s for s in json.dumps(updated, ensure_ascii=False, indent=2).splitlines())
    if old.count(needle) == 1:
        new = old.replace(needle, replacement, 1)
    elif not old.lstrip().startswith('{'):
        root = yaml.compose(old, Loader=yaml.CSafeLoader)
        flow = next(v for k, v in root.value if k.value == 'flow')
        index = next(i for i, s in enumerate(doc['flow']) if s['id'] == original['id'])
        node = flow.value[index]
        lines = old.splitlines(keepends=True)
        start = sum(map(len, lines[:node.start_mark.line]))
        end = sum(map(len, lines[:node.end_mark.line]))
        previous = old[start:end]
        anchors = re.findall(r'(?m)^  with: (&[A-Za-z0-9_]+) \{\}$', previous)
        other_anchors = re.findall(r'&[A-Za-z0-9_]+', previous)
        if other_anchors != anchors:
            raise ValueError('Subtree defines nonempty shared anchors; owner must preserve them explicitly')
        class NoAlias(yaml.SafeDumper):
            def ignore_aliases(self, data):
                return True
        replacement = yaml.dump([updated], Dumper=NoAlias, allow_unicode=True, sort_keys=False, width=120)
        if anchors:
            replacement = replacement.replace('  with: {}\n', '  with: ' + anchors[0] + ' {}\n', 1)
        new = old[:start] + replacement + old[end:]
        yaml.load(new, Loader=yaml.CSafeLoader)
    else:
        raise ValueError('Exact unique owned subtree not found; no patch emitted')
    if doc['dslVersion'] == '0.2.0':
        new = new.replace('dslVersion: 0.2.0', 'dslVersion: 0.2.1', 1).replace('"dslVersion": "0.2.0"', '"dslVersion": "0.2.1"', 1)
    diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), n=25, lineterm=''))[2:]
    print('*** Begin Patch\n*** Update File: ' + str(path.resolve()))
    print('\n'.join('@@' if line.startswith('@@') else line for line in diff))
    print('*** End Patch')
