#!/usr/bin/env python3
"""Read-only Stage2 checks. No business execution and no semantic certification.

--screen finds explicit throw envelopes and opaque helpers for source adjudication.
--require-complete additionally requires individual review records and source anchors.
--verify-file-inventory checks the declared final hashes without writing anything.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import yaml

GT = Path(__file__).resolve().parents[1]
PROJECT = GT.parents[2]
REVIEWED = {'INTERNAL_REVIEWED', 'INTERNAL_REVIEWED_WITH_LIMITS'}
CHECK_SCOPES = ('entryAndIO', 'order', 'controlFlow', 'bindings',
                'loopsAndConcurrency', 'transactionsAndEffects',
                'failuresAndAccumulation', 'auxiliaryDescriptions', 'unknownsAndUses')


def load(path):
    return yaml.load(path.read_text(), Loader=yaml.CSafeLoader)


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def _unique_objects(value, seen=None):
    """Unique-container content traversal; never steps or invocation identities.

    Public walk() retains its occurrence traversal for external callers.
    """
    if seen is None:
        seen = set()
    if not isinstance(value, (dict, list)) or id(value) in seen:
        return
    seen.add(id(value))
    if isinstance(value, dict):
        yield value
        children = value.values()
    else:
        children = value
    for child in children:
        yield from _unique_objects(child, seen)


def steps(flow):
    for step in flow:
        if not isinstance(step, dict):
            continue
        yield step
        for key in ('flow', 'body', 'then', 'else'):
            if isinstance(step.get(key), list):
                yield from steps(step[key])
        for case in step.get('cases', []):
            yield from steps(case.get('flow', []))
        for key in ('default', 'onEmpty', 'onItemFailure', 'onFailure'):
            value = step.get(key)
            if isinstance(value, dict):
                yield from steps(value.get('flow', []))
            elif isinstance(value, list):
                for handler in value:
                    if isinstance(handler, dict):
                        yield from steps(handler.get('flow', []))


def throw_errors(doc):
    errors = []
    for step in steps(doc.get('flow', [])):
        if step.get('kind') != 'END' or not step.get('raise'):
            continue
        result = step.get('result', {})
        failures = result.get('failures', [])
        # A source throw can be attributed to the underlying action, rather
        # than its END id. Presence is a bounded check; attribution/conditions
        # and retention of prior failures are reviewed against source paths.
        if not failures:
            errors.append({'definition': doc['id'], 'step': step['id'],
                           'code': 'EMPTY_FAILURES_ON_EXPLICIT_THROW',
                           'raise': step['raise']})
        if result.get('business', {}).get('status') == 'NO_OP':
            errors.append({'definition': doc['id'], 'step': step['id'],
                           'code': 'THROW_RECORDED_AS_NORMAL_NO_OP'})
    return errors



def parallel_failure_errors(doc):
    """Run the new profile only for the opt-in version or misplaced new syntax."""
    version = doc.get('dslVersion')
    if version != '0.2.7':
        return [{'definition': doc['id'], 'step': node.get('id'), 'code': 'PARALLEL_EXIT_VERSION'}
                for node in steps(doc.get('flow', []))
                if any(isinstance(d, dict) and d.get('type') == 'FailureCollection'
                       and (d.get('availability') == 'PARALLEL_EXIT' or 'parallelLoop' in d)
                       for d in node.get('collect', {}).values())]
    # Register for dataclass annotation resolution without changing CLI behavior.
    module_name = '_stage2_parallel_failure_profile'
    if module_name not in sys.modules:
        spec = importlib.util.spec_from_file_location(module_name, GT / 'reviews/stage-2-failure-collection-check.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    module = sys.modules[module_name]
    return [{'definition': doc['id'], **finding} for finding in module.Check(doc, PROJECT).run()['errors']]


def result_schema_errors(doc):
    """Bounded literal envelope checks; no failure-category source inference."""
    errors, seen = parallel_failure_errors(doc), set()
    business_statuses = {'SUCCESS', 'BUSINESS_FAILURE', 'NO_OP', 'UNKNOWN', 'NOT_EVALUATED'}
    for value in _unique_objects(doc.get('flow', [])):
        if not isinstance(value, dict) or id(value) in seen:
            continue
        seen.add(id(value))
        if not {'http', 'business', 'failures'}.issubset(value):
            continue
        if value['business'].get('status') not in business_statuses:
            errors.append({'definition': doc['id'], 'code': 'INVALID_BUSINESS_STATUS',
                           'status': value['business'].get('status')})
        for failure in value.get('failures', []):
            valid_kinds = ('BUSINESS', 'TECHNICAL', 'UNKNOWN')
            if not isinstance(failure, dict) or failure.get('kind') not in valid_kinds:
                errors.append({'definition': doc['id'], 'code': 'INVALID_FAILURE_KIND',
                               'failure': failure})
            elif failure.get('kind') == 'UNKNOWN' and doc.get('dslVersion') not in ('0.2.4', '0.2.5', '0.2.6', '0.2.7'):
                errors.append({'definition': doc['id'], 'code': 'UNKNOWN_FAILURE_KIND_NEEDS_0_2_4',
                               'failure': failure})
            elif not failure.get('step') or not failure.get('reason'):
                errors.append({'definition': doc['id'], 'code': 'MISSING_FAILURE_ORIGIN_OR_REASON',
                               'failure': failure})
            elif failure.get('kind') == 'UNKNOWN' and not failure.get('exception'):
                errors.append({'definition': doc['id'], 'code': 'UNKNOWN_FAILURE_NEEDS_EXCEPTION_BOUNDARY',
                               'failure': failure})
    return errors


def source_anchor_errors(record):
    errors = []
    anchors = record.get('sourceEvidence', [])
    if not anchors:
        return [record['id'] + ': no Stage2 source evidence']
    for anchor in anchors:
        path = PROJECT / anchor.get('path', '')
        bounds = anchor.get('lines', {})
        a, b = bounds.get('start'), bounds.get('end')
        if not path.is_file() or not isinstance(a, int) or not isinstance(b, int):
            errors.append(record['id'] + ': invalid source anchor')
        elif not 1 <= a <= b <= len(path.read_text().splitlines()):
            errors.append(record['id'] + ': source anchor out of range')
    return errors


def review_scope_errors(record, doc):
    """Require evidence fields, not just a completed label; no semantic proof."""
    errors = []
    primary = doc.get('source', {})
    bounds = primary.get('lines', {})
    primary_anchors = [a for a in record.get('sourceEvidence', [])
                       if a.get('path') == primary.get('path')]
    if not any(isinstance(a.get('lines'), dict) and
               a['lines'].get('start', float('inf')) <= bounds.get('end', -1) and
               a['lines'].get('end', -1) >= bounds.get('start', float('inf'))
               for a in primary_anchors):
        errors.append(record['id'] + ': no individual source anchor covering the primary entry range')
    checks = record.get('checks', {})
    accepted = {'REVIEWED', 'REVIEWED_WITH_LIMITS', 'SOURCE_REVIEWED',
                'SOURCE_REVIEWED_WITH_LIMITS', 'CORRECTED_AND_RECHECKED',
                'SOURCE_CHECKED', 'SOURCE_CHECKED_WITH_LIMITS',
                'SOURCE_RECHECKED_WITH_LIMITS',
                'SOURCE_RECHECKED_WITH_BOUNDED_DEPENDENCIES',
                'INTERNAL_REVIEWED', 'INTERNAL_REVIEWED_WITH_LIMITS', 'NOT_APPLICABLE'}
    for name in CHECK_SCOPES:
        check = checks.get(name, {})
        if not check.get('scope') or check.get('result') not in accepted:
            errors.append(record['id'] + ': incomplete review scope ' + name)
        if not check.get('findings') and not check.get('inapplicability'):
            errors.append(record['id'] + ': no findings or inapplicability evidence for ' + name)
        if check.get('result') == 'NOT_APPLICABLE' and not check.get('inapplicability'):
            errors.append(record['id'] + ': unsupported not-applicable scope ' + name)
    limits = record.get('definitions', {})
    actual_ids = {u['id'] for u in doc.get('unresolved', [])}
    if set(limits.get('existingUnresolvedIds', [])) != actual_ids:
        errors.append(record['id'] + ': review unresolved IDs differ from authoritative definition')
    if actual_ids and not any(limits.get(k) for k in
                             ('applicable', 'applicableUses', 'allowedUses')):
        errors.append(record['id'] + ': no allowed-use assessment for unresolved definition')
    if actual_ids and not any(limits.get(k) for k in
                             ('forbiddenDependencies', 'prohibitedDependencies')):
        errors.append(record['id'] + ': no prohibited-dependency assessment')
    return errors


def manual_task_boundary_errors(doc):
    """Source-specific post-ack failure regression, not generic effect reasoning.

    OppgaveService.kt 149-163 returns only after counter update; worker .kt
    24-31 assigns metadata only after that service returns. No compensation.
    """
    errors = []
    indexed = {s['id']: s for s in steps(doc.get('flow', []))}
    for step_id in ('createRemote', 'metadata'):
        step = indexed.get(step_id, {})
        handlers = step.get('onFailure', [])
        if not handlers:
            errors.append(step_id + ': missing post-ack failure boundary')
        for handler in handlers:
            disposition = handler.get('result', {}).get('effectDisposition', [])
            remote = [d for d in disposition
                      if d.get('effectRef', {}).get('effectId') == 'manualTaskCreated']
            if not any(d.get('state') == 'RETAINED' for d in remote):
                errors.append(step_id + ': confirmed remote task not retained on later failure')
            if any(d.get('state') in ('ROLLED_BACK', 'ROLLBACK_PENDING') for d in remote):
                errors.append(step_id + ': local failure cannot roll back confirmed remote task')
    return errors


def reconciliation_schedule_errors(doc):
    """Controller.kt 39-66 saves Task and returns text; no worker invocation."""
    indexed = {s['id']: s for s in steps(doc.get('flow', []))}
    errors = []
    if indexed.get('startTask', {}).get('kind') != 'ASYNC_SCHEDULE':
        errors.append('startTask: persisted scheduling must remain separate from worker execution')
    background = indexed.get('success', {}).get('result', {}).get('background', {})
    if background.get('status') != 'SCHEDULED':
        errors.append('HTTP success cannot assert reconciliation worker completion')
    if background.get('continuationRefs') != ['task.konsistensavstem-start']:
        errors.append('Successful scheduling must retain its declared worker continuation')
    return errors


def autobrev_nested_errors(doc):
    """AutobrevTask.kt 35-46 and OpprettTaskService.kt 83-100 nest saves.

    The fixed two ages are outer iterations; each selected Fagsak is inner.
    This checks selector declarations only, not reached-instance cardinality.
    """
    errors = []
    seen = set()
    for value in _unique_objects(doc.get('flow', [])):
        if not isinstance(value, dict) or id(value) in seen:
            continue
        seen.add(id(value))
        effect = value.get('effectRef', {})
        if effect.get('effectId') not in ('saveAgeRow', 'saveAgeJob'):
            continue
        if [s.get('loopId') for s in effect.get('iterations', [])] != ['ages', 'ageCases']:
            errors.append('Age task effect must include outer age and inner case iteration selectors')
    return errors


def derivation_module():
    spec = importlib.util.spec_from_file_location('stage2_derivation', GT / 'reviews/stage-2-materialize.py')
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def derived_snapshot_errors():
    material = derivation_module()
    docs, records, batches = material.current()
    expected = {
        'stage-2-validation.yaml': material.validation(docs, records, batches, None, 1),
        'stage-2-unresolved.yaml': material.unresolved(docs, records, None, 1),
    }
    errors = []
    for name, value in expected.items():
        path = GT / 'reviews' / name
        if not path.is_file():
            errors.append('Missing derived Stage2 artifact: ' + name)
            continue
        saved = load(path)
        for key, current in value.items():
            if saved.get(key) != current:
                errors.append('Stale or inconsistent derived snapshot: ' + name + ':' + key)
    return errors


def global_role_rejection_errors(doc):
    """Bounded check for endpoints whose denial is the interceptor's sendError, not a thrown role helper."""
    byid = {step['id']: step for step in steps(doc.get('flow', []))}
    errors = []
    denial = byid.get('boundary_reject', {})
    send = byid.get('boundary_denialLogSendError', {})
    if denial.get('kind') != 'END' or denial.get('result', {}).get('http', {}).get('status') != 403:
        errors.append('global interceptor rejection must terminate as source403')
    if send.get('kind') != 'ACTION' or send.get('action') != 'SYNC_CALL':
        errors.append('global interceptor rejection must retain the sendError source operation')
    if send.get('with', {}).get('status') != {'literal': 403}:
        errors.append('global interceptor sendError must use status403')
    if send.get('result', {}).get('sent403') != {'type': 'Boolean', 'literal': True}:
        errors.append('global interceptor sendError result must be bound')
    evidence = send.get('evidence', [])
    if not any(e.get('path', '').endswith('/RolletilgangInterceptor.kt')
               and e.get('lines') == {'start': 21, 'end': 25} for e in evidence):
        errors.append('global interceptor sendError must retain exact source evidence')
    return errors



def continuation_registry_errors(doc, registry):
    declared = [entry.get('id') for entry in doc.get('continuations', [])
                if isinstance(entry, dict) and entry.get('id') is not None]
    errors = []
    if len(declared) != len(set(declared)):
        errors.append(doc['id'] + ': duplicate continuation registry local id')
    for entry in doc.get('continuations', []):
        if not isinstance(entry, dict):
            errors.append(doc['id'] + ': continuation registry entry must be a mapping')
            continue
        target = entry.get('definitionRef', entry.get('continuationRef'))
        if not isinstance(target, str):
            errors.append(doc['id'] + ': missing continuation registry target reference ' + str(target))
            continue
        if target in registry:
            target_doc = registry[target][1]
        elif (GT / target).is_file():
            target_doc = load(GT / target)
        else:
            errors.append(doc['id'] + ': unresolved continuation registry target ' + target)
            continue
        if target_doc.get('kind') != 'Continuation':
            errors.append(doc['id'] + ': registry target is not a Continuation ' + target)
    return errors

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--screen', action='store_true')
    parser.add_argument('--require-complete', action='store_true')
    parser.add_argument('--verify-file-inventory', action='store_true')
    parser.add_argument('--verify-derived', action='store_true')
    args = parser.parse_args()
    paths = sorted((GT / 'endpoint-facts/definitions').glob('*.yaml'))
    paths += sorted((GT / 'endpoint-facts/continuations').glob('*.yaml'))
    docs = {load(p)['id']: (p, load(p)) for p in paths}
    errors, opaque = [], []
    helper_spec = importlib.util.spec_from_file_location('stage2_source_helpers',
        GT / 'reviews/stage-2-source-helper-check.py')
    helper = importlib.util.module_from_spec(helper_spec)
    helper_spec.loader.exec_module(helper)
    for ident, (path, doc) in docs.items():
        errors.extend(throw_errors(doc))
        errors.extend(result_schema_errors(doc))
        errors.extend(helper.helper_errors(doc))
        errors.extend(continuation_registry_errors(doc, docs))
        for step in steps(doc.get('flow', [])):
            if step.get('kind') == 'ACTION' and 'branches' in step:
                opaque.append({'definition': ident, 'step': step['id'],
                               'target': step.get('target'),
                               'hasExecutableFlow': bool(step.get('flow'))})
    # Reuse only confirmed-finding routines. The historical Stage1 metadata
    # assertion that Stage2 has NOT_STARTED is deliberately not a Stage2 rule.
    spec = importlib.util.spec_from_file_location('stage1_regressions', GT / 'reviews/stage-1-remediation-check.py')
    regressions = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(regressions)
    regression_errors = []
    for ident, (_, doc) in docs.items():
        e, _ = regressions.guards(doc)
        regression_errors += [ident + ': ' + x for x in e + regressions.defaults(doc)]
    # The historical Stage1 guard expects role_raiseDenied (a thrown endpoint
    # guard). These three endpoints instead use RolletilgangInterceptor's
    # source sendError(403) and never enter the handler on denial.
    global_role_ids = {
        'op.http.oppgave-controller.ferdigstill-oppgave',
        'op.http.oppgave-controller.fordel-oppgave',
        'op.http.oppgave-controller.tilbakestill-fordeling-pa-oppgave',
    }
    for ident in global_role_ids:
        errors.extend(ident + ': ' + finding for finding in global_role_rejection_errors(docs[ident][1]))
        rejection_error = ident + ': rejection must propagate as source403'
        regression_errors = [finding for finding in regression_errors if finding != rejection_error]
    for ident, function in [
        ('op.http.sett-pa-vent-controller.gjenoppta-behandling', regressions.deadline),
        ('task.henlegg-behandling', regressions.worker),
        ('task.opprett-vurder-fodselshendelse', manual_task_boundary_errors),
        ('op.http.konsistensavstemming-controller.kjor-konsistensavstemming', reconciliation_schedule_errors),
    ]:
        regression_errors += [ident + ': ' + x for x in function(docs[ident][1])]
    errors.extend(regression_errors)
    progress = load(GT / 'reconstruction-progress.yaml')
    for number in range(3, 7):
        stage = progress['stages']['stage' + str(number)]
        if stage['status'] != 'NOT_STARTED' or stage['externalReview']['status'] != 'NOT_REQUESTED':
            errors.append('Unauthorized later stage state: ' + str(number))
    if progress['stages']['stage1']['externalReview']['status'] != 'CHANGES_REQUESTED':
        errors.append('Stage1 historical external status changed during waived Stage2')
    records = []
    for batch in sorted((GT / 'reviews').glob('stage-2-batch-[0-3].yaml')):
        records += load(batch).get('records', [])
    record_ids = [record['id'] for record in records]
    if len(record_ids) != len(set(record_ids)):
        errors.append('Duplicate Stage2 individual review record')
    observations = GT / 'reviews/stage-2-parent-observations.yaml'
    if observations.is_file():
        data = load(observations)
        for item in data.get('items', []):
            if item.get('status') == 'RECHECK_REQUIRED':
                errors.append({'definition': item['definition'],
                               'code': 'PARENT_SOURCE_RECHECK_REQUIRED',
                               'findings': item.get('findings', [])})
        for group in data.get('sharedRechecks', []):
            if group.get('status') == 'RECHECK_REQUIRED':
                active = [target for target in group['definitions']
                          if target.get('status', group['status']) == 'RECHECK_REQUIRED']
                if active:
                    errors.append({'code': 'PARENT_SHARED_SOURCE_RECHECK_REQUIRED',
                                   'group': group['id'], 'definitions': active,
                                   'findings': group.get('findings', [])})
    if args.require_complete:
        if set(record_ids) != set(docs):
            errors.append({'missingReviews': sorted(set(docs) - set(record_ids)),
                           'unexpectedReviews': sorted(set(record_ids) - set(docs))})
        for record in records:
            if record.get('reviewStatus') not in REVIEWED:
                errors.append(record['id'] + ': individual semantics incomplete')
                continue  # One explicit pending flag; no repeated nine-scope certification errors for unfinished work.
            errors.extend(source_anchor_errors(record))
            if record['id'] in docs:
                errors.extend(review_scope_errors(record, docs[record['id']][1]))
    if args.verify_derived:
        errors.extend(derived_snapshot_errors())
    if args.verify_file_inventory:
        inventory = load(GT / 'reviews/stage-2-file-inventory.yaml')
        for item in inventory['files']:
            path = Path(item['path'])
            if not path.is_absolute():
                path = GT / path
            actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
            if actual != item['sha256']:
                errors.append('Final hash mismatch: ' + str(path))
        expected = derivation_module().inventory()
        declared_paths = {item['path'] for item in inventory['files']}
        actual_paths = {item['path'] for item in expected['files']}
        if declared_paths != actual_paths:
            errors.append({'inventoryMissingPaths': sorted(actual_paths - declared_paths),
                           'inventoryUnexpectedPaths': sorted(declared_paths - actual_paths)})
        if inventory.get('removedPaths', []) != expected['removedPaths']:
            errors.append('Removed paths differ from actual pre-change snapshot comparison')
    print(json.dumps({'status': 'PASS' if not errors else 'FAIL',
        'scope': 'Explicit current throw envelopes, confirmed Stage1 regressions, Stage3-6 isolation; optional nine-scope review evidence, census/anchors, authority-derived snapshots and complete changed-file hash inventory. Evidence fields do not prove general path dominance, source semantics, runtime or concurrent interleavings.',
        'definitionsAndContinuations': len(docs), 'individualReviewRecords': len(records),
        'opaqueHelpersForSourceAdjudication': opaque, 'errors': errors}, ensure_ascii=False, indent=2))
    return bool(errors)


if __name__ == '__main__':
    sys.exit(main())
