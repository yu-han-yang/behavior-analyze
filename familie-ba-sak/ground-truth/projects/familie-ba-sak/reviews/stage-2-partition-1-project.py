#!/usr/bin/env python3
"""Lossless read-only projection; repeats use explicit bank references, never certify semantics."""
import argparse
import json
from pathlib import Path
import yaml


def project(doc):
    bank = {}
    lookup = {}

    def visit(value, key=None):
        if key in ('effectDisposition', 'failures', 'evidence', 'handlerEvidence') and value:
            signature = json.dumps(value, ensure_ascii=False, sort_keys=True)
            if signature not in lookup:
                label = 'b' + str(len(bank))
                lookup[signature] = label
                bank[label] = None
                bank[label] = visit(value)
            return {'projectionBankRef': lookup[signature]}
        if isinstance(value, dict):
            return {k: visit(v, k) for k, v in value.items()}
        if isinstance(value, list):
            return [visit(v) for v in value]
        return value

    tree = visit(doc)
    return {'definition': tree, 'projectionBank': bank,
            'meaning': 'Lossless duplicate projection only; no PASS/semantic assertion.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('definition')
    parser.add_argument('--section', choices=('definition', 'projectionBank'))
    parser.add_argument('--flat', action='store_true', help='Lossless executable node bank plus separate metadata bank')
    parser.add_argument('--range', help='Half-open executable bank index range start:end')
    args = parser.parse_args()
    doc = yaml.load(Path(args.definition).read_text(), Loader=yaml.CSafeLoader)
    result = project(doc)
    if args.flat:
        executable = []
        def flatten(value):
            if isinstance(value, dict):
                if 'id' in value and value.get('kind') in ('ACTION', 'DECISION', 'SWITCH', 'LOOP', 'TRANSACTION', 'ASYNC_SCHEDULE', 'END'):
                    index = len(executable)
                    executable.append(None)
                    executable[index] = {k: flatten(v) for k, v in value.items()}
                    return {'executableNodeRef': index}
                return {k: flatten(v) for k, v in value.items()}
            if isinstance(value, list):
                return [flatten(v) for v in value]
            return value
        root = flatten(result['definition'])
        if args.range:
            start, end = map(int, args.range.split(':'))
            print(json.dumps({'nodes': {i: executable[i] for i in range(start, min(end, len(executable)))}, 'total': len(executable)}, ensure_ascii=False))
        else:
            print(json.dumps({'definition': root, 'executableNodeBank': executable, 'projectionBank': result['projectionBank']}, ensure_ascii=False))
        raise SystemExit(0)
    print(json.dumps(result[args.section] if args.section else result, ensure_ascii=False, indent=2))
