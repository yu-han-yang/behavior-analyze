#!/usr/bin/env python3
"""Source-specific Logg catch argument and callback boundary checks.

LoggController 30-35 passes the actual caught Throwable to badRequest.
RessursUtils 16-17/50-66 performs logs, telemetry and wrapping outside the
completed runCatching. These checks are deliberately limited to declarations;
they do not prove catch-local scope, event identity or full path coverage.
"""
import importlib.util
import json
from pathlib import Path
import sys
import yaml

GT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('stage2_base', GT / 'reviews/stage-2-check.py')
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


def log_boundary_errors(doc):
    indexed = {step['id']: step for step in base.steps(doc.get('flow', []))}
    errors = []
    helper = indexed.get('badRequestResponse', {})
    argument = helper.get('with', {}).get('throwable')
    if not isinstance(argument, dict) or not isinstance(argument.get('ref'), str):
        errors.append({'code': 'LOG_BAD_REQUEST_THROWABLE_UNBOUND', 'step': 'badRequestResponse'})
    else:
        # Declaration check only. The dedicated sourceLocal/scope validator
        # must establish that this result is the actual caught Throwable.
        import re
        match = re.fullmatch(r'\$steps\.([A-Za-z][A-Za-z0-9_]*)\.result\.([A-Za-z][A-Za-z0-9_]*)', argument['ref'])
        result = indexed.get(match[1], {}).get('result', {}).get(match[2], {}) if match else {}
        if result.get('type') not in ('Throwable', 'kotlin.Throwable', 'java.lang.Throwable'):
            errors.append({'code': 'LOG_THROWABLE_RESULT_NOT_DECLARED', 'step': 'badRequestResponse'})
    handlers = helper.get('onFailure', [])
    if not handlers:
        errors.append({'code': 'LOG_HELPER_PROPAGATION_ENVELOPE_MISSING', 'step': 'badRequestResponse'})
    for handler in handlers:
        if handler.get('handling') != 'PROPAGATE':
            errors.append({'code': 'LOG_CALLBACK_FAILURE_INVENTED_RECAPTURE', 'step': 'badRequestResponse'})
        result = handler.get('result', {})
        if not result.get('failureCollections') and not any(
                failure.get('step') == 'queryLogs' for failure in result.get('failures', [])):
            errors.append({'code': 'LOG_HELPER_FAILURE_ERASES_CAUGHT_QUERY', 'step': 'badRequestResponse'})
    return errors


if __name__ == '__main__':
    path = GT / 'endpoint-facts/definitions/op.http.logg-controller.hent-logg-for-behandling.yaml'
    doc = yaml.load(path.read_text(), Loader=yaml.CSafeLoader)
    errors = log_boundary_errors(doc)
    print(json.dumps({'status': 'PASS' if not errors else 'FAIL',
                      'definition': doc['id'],
                      'sourceEvidence': [
                          {'path': 'src/main/kotlin/no/nav/familie/ba/sak/kjerne/logg/LoggController.kt', 'lines': {'start': 30, 'end': 35}},
                          {'path': 'src/main/kotlin/no/nav/familie/ba/sak/common/RessursUtils.kt', 'lines': {'start': 50, 'end': 66}}],
                      'scope': 'Required Throwable result declaration and separate helper propagation retaining the query failure; not callback scope, type assignability, event coverage or SDK behavior proof.',
                      'errors': errors}, ensure_ascii=False, indent=2))
    sys.exit(bool(errors))
