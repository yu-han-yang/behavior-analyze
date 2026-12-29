#!/usr/bin/env python3
"""Print derived Stage2 artifacts as JSON; never edits files or runs business code.

The caller saves the exact output using native file changes. Batch source review
records and current definition unresolved entries remain the authorities.
"""
import argparse
import collections
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import yaml

GT = Path(__file__).resolve().parents[1]
REVIEWED = {'INTERNAL_REVIEWED', 'INTERNAL_REVIEWED_WITH_LIMITS'}


def load(path):
    return yaml.load(path.read_text(), Loader=yaml.CSafeLoader)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current():
    docs = {}
    for directory in ('definitions', 'continuations'):
        for path in sorted((GT / 'endpoint-facts' / directory).glob('*.yaml')):
            doc = load(path)
            docs[doc['id']] = (path, doc)
    records = {}
    batches = []
    for batch in sorted((GT / 'reviews').glob('stage-2-batch-[0-3].yaml')):
        data = load(batch)
        batches.append({'ref': str(batch.relative_to(GT)), 'status': data['status'],
                        'cursor': data.get('cursor'), 'sha256': sha(batch)})
        for index, record in enumerate(data.get('records', [])):
            if record['id'] in records:
                raise ValueError('Duplicate individual Stage2 record: ' + record['id'])
            records[record['id']] = (record, str(batch.relative_to(GT)) + '#/records/' + str(index))
    observations = GT / 'reviews/stage-2-parent-observations.yaml'
    if observations.is_file():
        data = load(observations)
        rechecks = [(item, 'items/' + str(index))
                    for index, item in enumerate(data.get('items', []))]
        for index, group in enumerate(data.get('sharedRechecks', [])):
            for target in group.get('definitions', []):
                rechecks.append(({**group, 'definition': target['id'],
                                  'status': target.get('status', group.get('status'))},
                                 'sharedRechecks/' + str(index)))
        for item, pointer in rechecks:
            ident = item.get('definition')
            if item.get('status') != 'RECHECK_REQUIRED' or ident not in records:
                continue
            record, ref = records[ident]
            record = dict(record)
            record['sourceReviewClaim'] = record.get('reviewStatus')
            record['reviewStatus'] = 'IN_PROGRESS'
            record['cursor'] = {
                'reason': 'Parent source comparison invalidated completed claim; ordinary errors remain',
                'observationRef': 'reviews/stage-2-parent-observations.yaml#/' + pointer,
                'nextAction': item.get('nextAction')}
            records[ident] = (record, ref)
    helper_spec = importlib.util.spec_from_file_location('stage2_source_helpers',
        GT / 'reviews/stage-2-source-helper-check.py')
    helper = importlib.util.module_from_spec(helper_spec)
    helper_spec.loader.exec_module(helper)
    review_spec = importlib.util.spec_from_file_location('stage2_review_gate',
        GT / 'reviews/stage-2-check.py')
    review_gate = importlib.util.module_from_spec(review_spec)
    review_spec.loader.exec_module(review_gate)
    for ident, (record, ref) in list(records.items()):
        if record.get('reviewStatus') not in REVIEWED or ident not in docs:
            continue
        document = docs[ident][1]
        errors = (helper.helper_errors(document)
                  + review_gate.throw_errors(document)
                  + review_gate.result_schema_errors(document)
                  + review_gate.source_anchor_errors(record)
                  + review_gate.review_scope_errors(record, document))
        if errors:
            record = dict(record)
            record['sourceReviewClaim'] = record['reviewStatus']
            record['reviewStatus'] = 'IN_PROGRESS'
            record['cursor'] = {'reason': 'Known source regression, literal envelope or review evidence gate remains unresolved',
                                'checkerRefs': ['reviews/stage-2-source-helper-check.py',
                                                'reviews/stage-2-check.py'],
                                'errors': errors}
            records[ident] = (record, ref)
    return docs, records, batches


def validation(docs, records, batches, partition, partition_count):
    result = []
    for index, (ident, (path, doc)) in enumerate(sorted(docs.items())):
        if partition is not None and index % partition_count != partition:
            continue
        record, ref = records.get(ident, ({'reviewStatus': 'IN_PROGRESS'}, None))
        checks = record.get('checks', {})
        result.append({'id': ident, 'kind': doc['kind'],
            'definitionRef': str(path.relative_to(GT)), 'definitionSha256': sha(path),
            'reviewStatus': record['reviewStatus'], 'sourceReviewRecordRef': ref,
            'sourceEvidence': record.get('sourceEvidence', []),
            'checkScopes': {k: {'scope': v.get('scope'), 'result': v.get('result'),
                               'inapplicability': v.get('inapplicability'),
                               'findingsRef': ref + '/checks/' + k if ref else None}
                           for k, v in checks.items()},
            'useLimits': record.get('definitions', {}),
            'authoritativeUnresolvedIds': [u['id'] for u in doc.get('unresolved', [])],
            'notReviewedReason': None if record['reviewStatus'] in REVIEWED else
                record.get('cursor', 'No complete individual Stage2 source record yet')})
    complete = sum(r.get('reviewStatus') in REVIEWED for r, _ in records.values())
    return {'artifactKind': 'STAGE_2_VALIDATION', 'date': datetime.date.today().isoformat(),
        'status': 'COMPLETED' if complete == len(docs) else 'IN_PROGRESS',
        'sourceBaselineRef': 'source-manifest.yaml',
        'authorizationRef': 'reviews/stage-2-authorization.md',
        'recordAuthority': 'Detailed individual source findings and applicable/not-applicable evidence are referenced by exact YAML pointer into batch records; no Endpoint flow is copied here.',
        'summary': {'endpoints': sum(d['kind'] == 'Endpoint' for _, d in docs.values()),
            'continuations': sum(d['kind'] == 'Continuation' for _, d in docs.values()),
            'individuallySourceReviewed': complete, 'notCompleted': len(docs) - complete,
            'fullyClearedWithoutUnresolved': sum(ident in records and records[ident][0]['reviewStatus'] in REVIEWED and not d.get('unresolved') for ident, (_, d) in docs.items())},
        'batchEvidence': batches, 'records': result,
        'runtimeVerification': 'NOT_RUN; no external business HTTP, DB, messaging or notifications',
        'externalReview': {'status': 'NOT_REQUESTED', 'evidence': None}}


def unresolved(docs, records, partition, partition_count):
    items = []
    for index, (ident, (path, doc)) in enumerate(sorted(docs.items())):
        if partition is not None and index % partition_count != partition:
            continue
        record, ref = records.get(ident, ({}, None))
        for i, item in enumerate(doc.get('unresolved', [])):
            items.append({'definition': ident,
                'authorityRef': str(path.relative_to(GT)) + '#/unresolved/' + str(i),
                'definitionSha256': sha(path), 'unresolved': item,
                'stage2UseAssessmentRef': ref + '/definitions' if ref else None,
                'stage2ReviewCompleted': record.get('reviewStatus') in REVIEWED})
    return {'artifactKind': 'STAGE_2_DERIVED_UNRESOLVED', 'date': datetime.date.today().isoformat(),
        'authority': 'Current Endpoint and continuation unresolved arrays; this registry is a derived snapshot, not an independent editable source.',
        'usePolicy': 'Unreviewed source chains are pending execution work, not runtime UNKNOWN. blocking is per declared use; source-flow use never establishes wire bindings, commits, deployed cache values or task-engine outcomes.',
        'items': items}


def corrections(records, partition=None, partition_count=1):
    entries = []
    for ident, (record, ref) in sorted(records.items()):
        for i, correction in enumerate(record.get('corrections', [])):
            entries.append({'definition': ident, 'recordRef': ref + '/corrections/' + str(i),
                            'correction': correction,
                            'individualReviewStatus': record['reviewStatus']})
    supplement = GT / 'reviews/stage-2-parent-corrections.yaml'
    if supplement.is_file():
        for index, entry in enumerate(load(supplement).get('entries', [])):
            effective = records.get(entry.get('definition'), ({}, None))[0]
            entries.append({**entry,
                            'individualReviewStatus': effective.get('reviewStatus', 'IN_PROGRESS'),
                            'recordRef': 'reviews/stage-2-parent-corrections.yaml#/entries/' + str(index)})
    if partition is not None:
        entries = [entry for index, entry in enumerate(entries)
                   if index % partition_count == partition]
    return {'artifactKind': 'STAGE_2_CORRECTIONS', 'date': datetime.date.today().isoformat(),
        'status': 'IN_PROGRESS', 'ordinaryErrorsAreNotRuntimeUnknowns': True,
        'scope': 'Direct corrections from individual source reviews. No business source or legacy Behavior edits.',
        'entries': entries}


def counterexamples(records, partition=None, partition_count=1):
    entries = []
    for ident, (record, ref) in sorted(records.items()):
        for i, example in enumerate(record.get('counterexamples', [])):
            entries.append({'definition': ident, 'recordRef': ref + '/counterexamples/' + str(i),
                            'method': 'SOURCE_AND_DSL_PATH_COMPARISON', 'case': example})
    supplement = GT / 'reviews/stage-2-parent-counterexamples.yaml'
    if supplement.is_file():
        for index, entry in enumerate(load(supplement).get('entries', [])):
            entries.append({**entry, 'recordRef': 'reviews/stage-2-parent-counterexamples.yaml#/entries/' + str(index)})
    if partition is not None:
        entries = [entry for index, entry in enumerate(entries)
                   if index % partition_count == partition]
    return {'artifactKind': 'STAGE_2_COUNTEREXAMPLES', 'date': datetime.date.today().isoformat(),
        'status': 'IN_PROGRESS',
        'sourcePaths': entries,
        'memoryMutantCheckRef': 'reviews/stage-2-counterexample-check.py',
        'scopeLimit': 'Finite meaningful boundary classes; no exhaustive inputs, infinite loops or concurrent interleavings claim. No erroneous variant is saved as an authoritative GT definition.'}


def inventory(partition=None, partition_count=1):
    previous = load(GT / 'reviews/stage-2-start-snapshot.yaml')['files']
    files = []
    own = GT / 'reviews/stage-2-file-inventory.yaml'
    for path in sorted(GT.rglob('*')):
        if not path.is_file() or path == own:
            continue
        digest = sha(path)
        old = previous.get(str(path))
        if old == digest:
            continue
        relative = str(path.relative_to(GT))
        if relative.startswith('endpoint-facts/'):
            purpose = 'Authoritative shared definition corrected after source review'
        elif path.suffix == '.pyc':
            purpose = 'Generated Python import cache; not semantic evidence'
        elif path.suffix == '.py':
            purpose = 'Read-only Stage2 inspection, derivation or regression utility'
        elif path.name == 'reconstruction-progress.yaml':
            purpose = 'Stage2 authorization, true execution progress and evidence; historical stage facts retained'
        elif path.name == 'dsl-contract.md':
            purpose = 'Necessary additive Stage2 contract supplement; old definition versions retain their meanings'
        else:
            purpose = 'Stage2 source review, correction, counterexample, unknown or handoff evidence'
        files.append({'path': str(path), 'purpose': purpose,
                      'change': 'ADDED' if old is None else 'MODIFIED',
                      'beforeSha256': old, 'sha256': digest})
    removed = [path for path in previous if not Path(path).is_file()]
    if partition is not None:
        files = [entry for index, entry in enumerate(files)
                 if index % partition_count == partition]
    return {'artifactKind': 'STAGE_2_FILE_INVENTORY', 'date': datetime.date.today().isoformat(),
        'status': 'IN_PROGRESS',
        'preChangeSnapshotRef': 'reviews/stage-2-start-snapshot.yaml',
        'selfHashPolicy': 'This inventory is excluded from files to avoid a circular own-file hash. Every other actual changed/new GT regular file is hashed; no source/legacy baseline is rewritten.',
        'selfExcludedPath': str(own), 'files': files, 'removedPaths': removed}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--artifact', required=True,
                        choices=['validation', 'unresolved', 'corrections', 'counterexamples', 'inventory'])
    parser.add_argument('--partition', type=int)
    parser.add_argument('--partition-count', type=int, default=4)
    args = parser.parse_args()
    docs, records, batches = current()
    if args.artifact == 'validation':
        result = validation(docs, records, batches, args.partition, args.partition_count)
    elif args.artifact == 'unresolved':
        result = unresolved(docs, records, args.partition, args.partition_count)
    elif args.artifact == 'corrections':
        result = corrections(records, args.partition, args.partition_count)
    elif args.artifact == 'counterexamples':
        result = counterexamples(records, args.partition, args.partition_count)
    else:
        result = inventory(args.partition, args.partition_count)
    print(json.dumps(result, ensure_ascii=False, indent=2))
