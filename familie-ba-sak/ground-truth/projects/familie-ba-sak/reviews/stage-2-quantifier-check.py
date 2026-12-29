#!/usr/bin/env python3
"""Read-only structural check for quantification/effectRef selector agreement.

Checks only the DSL 0.2.2 quantifier binding contract across current shared
Endpoint and continuation definitions. It does not prove source reachability,
path dominance, effect disposition correctness, transaction behavior or runtime.
Malformed variants used by --self-test are held in memory only.
"""
import argparse
import copy
import json
import re
from pathlib import Path
import yaml

GT = Path(__file__).resolve().parents[1]
ROOT = GT / 'endpoint-facts'


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def errors_for(doc):
    errors = []
    for node in walk(doc.get('flow', [])):
        if not isinstance(node, dict):
            continue
        dispositions = node.get('effectDisposition', [])
        if not isinstance(dispositions, list):
            continue
        for ordinal, disposition in enumerate(dispositions):
            if not isinstance(disposition, dict):
                continue
            quantifiers = disposition.get('quantification', {}).get('forEach', [])
            if not quantifiers:
                continue
            ref = disposition.get('effectRef', {})
            iterations = ref.get('iterations', []) if isinstance(ref, dict) else []
            label = f"{doc.get('id')}:{node.get('id', '<nested>')}:{ref.get('effectId', '<unknown>')}#{ordinal}"
            if doc.get('dslVersion') not in ('0.2.2', '0.2.3', '0.2.4', '0.2.5'):
                errors.append(label + ': quantification requires DSL 0.2.2+')
            if not isinstance(quantifiers, list) or not isinstance(iterations, list):
                errors.append(label + ': quantifiers and iterations must be lists')
                continue
            if len(quantifiers) != len(iterations):
                errors.append(label + f': selector length differs ({len(quantifiers)} != {len(iterations)})')
                continue
            variables = set()
            for index, (quantifier, selector) in enumerate(zip(quantifiers, iterations)):
                if not isinstance(quantifier, dict) or not isinstance(selector, dict):
                    errors.append(label + f': selector {index} must be an object')
                    continue
                variable = quantifier.get('variable')
                loop_id = quantifier.get('loopId')
                if not isinstance(variable, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', variable):
                    errors.append(label + f': invalid quantifier variable at {index}')
                    continue
                if variable in variables:
                    errors.append(label + f': duplicate quantifier variable {variable}')
                variables.add(variable)
                if quantifier.get('domain') not in ('REACHED_ITERATIONS', 'COMPLETED_ITERATIONS'):
                    errors.append(label + f': invalid quantifier domain at {index}')
                if selector.get('loopId') != loop_id:
                    errors.append(label + f': loop selector mismatch at {index}')
                expected = {'ref': '$quantifiers.' + variable}
                if selector.get('index') != expected:
                    errors.append(label + f': effectRef index must bind declared {expected["ref"]} at {index}')
    return errors


def first_quantified(doc):
    for node in walk(doc.get('flow', [])):
        if not isinstance(node, dict):
            continue
        for disposition in node.get('effectDisposition', []) if isinstance(node.get('effectDisposition'), list) else []:
            if disposition.get('quantification', {}).get('forEach'):
                return disposition
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--self-test', action='store_true', help='reject two in-memory malformed selector variants')
    args = parser.parse_args()
    docs = []
    for directory in ('definitions', 'continuations'):
        for path in sorted((ROOT / directory).glob('*.yaml')):
            docs.append(yaml.load(path.read_text(), Loader=yaml.CSafeLoader))
    errors = []
    quantified = 0
    for doc in docs:
        errors.extend(errors_for(doc))
        quantified += sum(bool(v.get('quantification', {}).get('forEach'))
                          for n in walk(doc.get('flow', [])) if isinstance(n, dict)
                          for v in (n.get('effectDisposition', []) if isinstance(n.get('effectDisposition'), list) else [])
                          if isinstance(v, dict))
    mutants = []
    if args.self_test:
        sample = next((doc for doc in docs if first_quantified(doc)), None)
        if sample is None:
            mutants = ['no quantified disposition available for mutation']
        else:
            baseline = copy.deepcopy(sample)
            target = first_quantified(baseline)
            target['effectRef']['iterations'][0]['index'] = {'ref': '$loop.' + target['effectRef']['iterations'][0]['loopId'] + '.index'}
            if not errors_for(baseline):
                mutants.append('raw-loop-index mutant was not rejected')
            baseline = copy.deepcopy(sample)
            target = first_quantified(baseline)
            target['effectRef']['iterations'].pop()
            if not errors_for(baseline):
                mutants.append('missing-selector mutant was not rejected')
    result = {'status': 'PASS' if not errors and not mutants else 'FAIL',
              'definitionsAndContinuations': len(docs),
              'quantifiedDispositions': quantified,
              'contract': 'Equal selector lengths and loop IDs in declared order; effectRef.iterations.index binds the corresponding declared $quantifiers variable.',
              'scope': 'Structural contract check only; no source reachability, dominance, transaction, runtime, concurrency, or effect-state semantic proof.',
              'inMemoryMutants': 2 if args.self_test else 0,
              'mutantErrors': mutants,
              'errors': errors}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(bool(errors or mutants))


if __name__ == '__main__':
    main()
