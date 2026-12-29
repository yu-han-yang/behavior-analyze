#!/usr/bin/env python3
"""Read-only partition integrity/projection check, never source semantic certification."""
import importlib.util
import json
from pathlib import Path
import yaml

GT = Path(__file__).resolve().parents[1]
PROJECT = GT.parents[2]
load = lambda p: yaml.load(p.read_text(), Loader=yaml.CSafeLoader)
manifest = load(GT / 'source-manifest.yaml')
batch = load(GT / 'reviews/stage-2-batch-1.yaml')
controllers = sorted({e['source']['path'] for e in manifest['endpoints']}, key=lambda p: Path(p).stem)
endpoints = [e for e in manifest['endpoints'] if controllers.index(e['source']['path']) % 4 == 1]
paths = [GT / 'endpoint-facts/definitions' / (e['id'] + '.yaml') for e in endpoints]
paths += [p for i, p in enumerate(sorted((GT / 'endpoint-facts/continuations').glob('*.yaml'))) if i % 4 == 1]
docs = {load(p)['id']: load(p) for p in paths}
errors = []
records = batch['records']
all_records = records + batch['pending']
expected_aspects = {'entryAndIO', 'order', 'controlFlow', 'bindings', 'loopsAndConcurrency',
                    'transactionsAndEffects', 'failuresAndAccumulation', 'auxiliaryDescriptions', 'unknownsAndUses'}
if {r['id'] for r in all_records} != set(docs) or len(all_records) != len(docs):
    errors.append('Partition coverage/duplicate mismatch')
if batch['status'] == 'COMPLETED' and any(r['reviewStatus'] == 'IN_PROGRESS' for r in all_records):
    errors.append('Completed batch contains unfinished definition')


def evidence(value):
    if isinstance(value, dict):
        if isinstance(value.get('path'), str) and isinstance(value.get('lines'), dict):
            p = PROJECT / value['path']
            n = len(p.read_text().splitlines()) if p.is_file() else 0
            a, b = value['lines'].get('start'), value['lines'].get('end')
            if not (isinstance(a, int) and isinstance(b, int) and 1 <= a <= b <= n):
                errors.append('Evidence range: ' + value['path'] + ' ' + str(a) + '-' + str(b))
        for v in value.values():
            evidence(v)
    elif isinstance(value, list):
        for v in value:
            evidence(v)


for r in all_records:
    if r['id'] not in docs:
        continue
    d = docs[r['id']]
    ids = [u['id'] for u in d['unresolved']]
    recorded = r.get('definitions', r).get('existingUnresolvedIds')
    if recorded != ids:
        errors.append(r['id'] + ': original unresolved identities changed')
    if r['reviewStatus'] != 'IN_PROGRESS':
        if set(r.get('checks', {})) != expected_aspects:
            errors.append(r['id'] + ': completed review missing aspect')
        for k, check in r.get('checks', {}).items():
            if not check.get('scope') or not check.get('findings') or check.get('result') == 'IN_PROGRESS':
                errors.append(r['id'] + ': unfinished completed aspect ' + k)
    if d['review']['extraction'] != 'SOURCE_TRACED':
        errors.append(r['id'] + ': extraction changed')
    if d['review']['external']['status'] == 'PASSED':
        errors.append(r['id'] + ': self-granted external pass')
    evidence(d)
evidence(batch)
for e in endpoints:
    d = docs[e['id']]
    if d['method'] != e['method'] or d['routes'] != e['routes'] or d['source']['path'] != e['source']['path']:
        errors.append(e['id'] + ': stable entry identity mismatch')

spec = importlib.util.spec_from_file_location('partition_projection', GT / 'reviews/stage-2-partition-1-project.py')
projection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(projection)


def restore(value, bank):
    if isinstance(value, dict):
        if set(value) == {'projectionBankRef'}:
            return restore(bank[value['projectionBankRef']], bank)
        return {k: restore(v, bank) for k, v in value.items()}
    if isinstance(value, list):
        return [restore(v, bank) for v in value]
    return value


for ident, d in docs.items():
    p = projection.project(d)
    if restore(p['definition'], p['projectionBank']) != d:
        errors.append(ident + ': non-lossless executable projection')
completed = [r for r in records if r['reviewStatus'] != 'IN_PROGRESS']
counts = {'completedEndpoints': sum(docs[r['id']]['kind'] == 'Endpoint' for r in completed),
          'completedContinuations': sum(docs[r['id']]['kind'] == 'Continuation' for r in completed),
          'inProgressStartedDefinitions': len(records) - len(completed),
          'notStartedDefinitions': len(batch['pending'])}
for k, v in counts.items():
    if batch['counts'][k] != v:
        errors.append('Review count mismatch ' + k)
print(json.dumps({'status': 'FAIL' if errors else 'PASS', 'partition': 1,
                  'scope': 'Partition identity, evidence bounds, unresolved preservation, review bookkeeping and lossless projection only; no semantic certification.',
                  'definitions': len(docs), 'reviewed': counts, 'errors': errors}, ensure_ascii=False, indent=2))
raise SystemExit(bool(errors))
