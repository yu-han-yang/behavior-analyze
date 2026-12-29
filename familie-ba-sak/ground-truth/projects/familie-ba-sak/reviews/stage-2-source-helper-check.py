#!/usr/bin/env python3
"""Reject a source-confirmed legacy role-helper template, not all prose.

SikkerhetContext 49-69/83-92 separates SYSTEM skip, context capture and
claim/cast propagation. The exact old template has no executable flow and no
bound inputs producing its rejected result. It cannot certify those branches.
Equivalent pure projections remain possible after real state/failure branches
are traversable; this checker does not expand arbitrary helper semantics.
"""
import json
from pathlib import Path
import sys
import yaml

GT = Path(__file__).resolve().parents[1]
LEGACY_ROLE = 'SikkerhetContext: principal VL -> SYSTEM; otherwise group priority '


def mappings(value, seen=None):
    seen = set() if seen is None else seen
    if isinstance(value, (dict, list)):
        if id(value) in seen:
            return
        seen.add(id(value))
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from mappings(child, seen)
    elif isinstance(value, list):
        for child in value:
            yield from mappings(child, seen)


def helper_errors(doc):
    errors = []
    for node in mappings(doc.get('flow', [])):
        if (node.get('kind') == 'ACTION'
                and str(node.get('target', '')).startswith(LEGACY_ROLE)
                and not node.get('flow') and not node.get('with')
                and node.get('result', {}).get('rejected', {}).get('type') == 'Boolean'):
            errors.append({'definition': doc['id'], 'step': node['id'],
                           'code': 'OPAQUE_SOURCE_ROLE_TEMPLATE',
                           'sourceEvidence': [
                               {'path': 'src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/SikkerhetContext.kt', 'lines': {'start': 49, 'end': 69}},
                               {'path': 'src/main/kotlin/no/nav/familie/ba/sak/sikkerhet/SikkerhetContext.kt', 'lines': {'start': 83, 'end': 92}}]})
    return errors


if __name__ == '__main__':
    errors = []
    total = 0
    for directory in ('definitions', 'continuations'):
        for path in sorted((GT / 'endpoint-facts' / directory).glob('*.yaml')):
            doc = yaml.load(path.read_text(), Loader=yaml.CSafeLoader)
            total += 1
            errors.extend(helper_errors(doc))
    print(json.dumps({'status': 'FAIL' if errors else 'PASS',
                      'definitionsAndContinuations': total,
                      'scope': 'One exact source-confirmed legacy role template; no complete helper/source semantic proof.',
                      'errors': errors}, ensure_ascii=False, indent=2))
    sys.exit(bool(errors))
