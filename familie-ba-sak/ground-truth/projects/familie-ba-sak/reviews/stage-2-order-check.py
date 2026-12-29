#!/usr/bin/env python3
"""Read-only exact future-sibling checks; not complete conditional dominance."""
import json
from pathlib import Path
import re
import sys
import yaml

GT = Path(__file__).resolve().parents[1]


def refs(value):
    if isinstance(value, dict):
        if 'exists' in value:
            return  # existence probes do not require a value to have been produced
        if isinstance(value.get('ref'), str):
            yield value['ref']
        for child in value.values():
            yield from refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from refs(child)


def order_errors(doc):
    errors = []

    def visit(seq, unavailable):
        ids = [s['id'] for s in seq if isinstance(s, dict) and 'id' in s]
        for position, step in enumerate(seq):
            if not isinstance(step, dict):
                continue
            blocked = unavailable | set(ids[position:])
            for field in ('with', 'condition', 'select', 'over', 'initialState', 'test', 'nextState'):
                for ref in refs(step.get(field)):
                    match = re.match(r'\$steps\.([A-Za-z][A-Za-z0-9_]*)\.result', ref)
                    if match and match[1] in blocked:
                        errors.append({'definition': doc['id'], 'consumer': step['id'],
                                       'field': field, 'ref': ref,
                                       'reason': 'Producer is current or later in the current/enclosing executable sequence'})
            for field in ('flow', 'body', 'then', 'else'):
                if isinstance(step.get(field), list):
                    visit(step[field], blocked)
            for case in step.get('cases', []):
                visit(case.get('flow', []), blocked)
            for field in ('default', 'onEmpty', 'onItemFailure', 'onFailure'):
                handlers = step.get(field)
                if isinstance(handlers, dict):
                    visit(handlers.get('flow', []), blocked)
                elif isinstance(handlers, list):
                    for handler in handlers:
                        if isinstance(handler, dict):
                            visit(handler.get('flow', []), blocked)

    visit(doc.get('flow', []), set())
    return errors


if __name__ == '__main__':
    errors, total = [], 0
    for directory in ('definitions', 'continuations'):
        for path in sorted((GT / 'endpoint-facts' / directory).glob('*.yaml')):
            doc = yaml.load(path.read_text(), Loader=yaml.CSafeLoader)
            total += 1
            errors.extend(order_errors(doc))
    print(json.dumps({'status': 'PASS' if not errors else 'FAIL',
        'definitionsAndContinuations': total,
        'scope': 'Direct value refs in with/condition/select/over to current or future producers, including enclosing sequences. Existence probes exempt. Does not prove type/conditional merges, failure-result availability, branch dominance or all LOOP collect semantics.',
        'errors': errors}, ensure_ascii=False, indent=2))
    sys.exit(bool(errors))
