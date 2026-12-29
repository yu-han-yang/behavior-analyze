#!/usr/bin/env python3
"""Read-only Stage 6 validation of the published, regenerable business process views."""
import argparse
from collections import defaultdict
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
from urllib.parse import unquote
import subprocess

HERE = Path(__file__).resolve().parent


def module(name, file):
    spec = spec_from_file_location(name, HERE / file)
    result = module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


g = module('stage6_generator', 'stage-6-generate.py')
require = g.require
LINK = re.compile(r'\]\(([-a-zA-Z0-9.%_~/#]+)\)')
HEADING = re.compile(r'^## ([a-z0-9._-]+)$', re.M)


def sections(data):
    matches = list(HEADING.finditer(data))
    return {m[1]: data[m.end():matches[i + 1].start() if i + 1 < len(matches) else len(data)]
            for i, m in enumerate(matches)}


def registry(manifest, contents):
    surfaces = {}
    for filename, row in manifest['files'].items():
        require(g.digest(contents[filename]) == row['sha256'], filename)
        if filename == 'README.md':
            continue
        found = sections(contents[filename].decode())
        require(list(found) == row['entries'], filename)
        for identity, text in found.items():
            require(identity not in surfaces, identity)
            surfaces[identity] = (filename, text)
    return surfaces


@lru_cache(maxsize=4)
def shared_definition(path):
    return g.reviewed.read(path, g.reviewed.yaml.CSafeLoader)


@lru_cache(maxsize=None)
def review_document(path):
    return g.reviewed.read(path, g.reviewed.HistoricalMergeLoader)


def yaml_document(path):
    if path.parent.name in ('definitions', 'continuations'):
        return shared_definition(path)
    return review_document(path)


@lru_cache(maxsize=256)
def source_line_count(path):
    return len(path.read_bytes().splitlines())


def verify_links(content, root):
    paths = {name: (root / name).resolve() for name in content}
    generated_paths = set(paths.values())
    headings = {}
    for name, path in paths.items():
        if path.suffix != '.md':
            continue
        ids = HEADING.findall(content[name].decode())
        anchors = {g.anchor(value) for value in ids}
        require(len(anchors) == len(ids), 'duplicate heading anchor ' + name)
        headings[path.resolve()] = anchors
    checked = 0
    inventories = set()
    addresses = {}
    yaml_links = defaultdict(set)
    # Each view checks actual links as rendered, including links below every flow node.
    for filename, data in content.items():
        if not filename.endswith('.md'):
            continue
        for link in dict.fromkeys(LINK.findall(data.decode())):
            address, _, frag = unquote(link).partition('#')
            if address not in addresses:
                addresses[address] = (root / address).resolve()
            path = addresses[address]
            if path in generated_paths:
                require(not frag or frag in headings.get(path, ()), (filename, link))
            else:
                require(path.is_file(), (filename, link))
                if frag.startswith('/'):
                    yaml_links[path].add(frag)
                elif frag:
                    linenos = re.fullmatch(r'L(\d+)-L(\d+)', frag)
                    require(linenos and 1 <= int(linenos[1]) <= int(linenos[2]) <= source_line_count(path),
                            (filename, link))
            checked += 1
        inventories.add(filename)
    for path, fragments in yaml_links.items():
        try:
            if re.fullmatch(r'stage-2-batch-[0-3]\.yaml', path.name):
                records = g.reviewed.stage2_batch_records(path.relative_to(g.GT).as_posix())
                document = {'records': records}
            else:
                document = yaml_document(path)
            for fragment in sorted(fragments):
                g.reviewed.pointer(document, fragment)
        except Exception as error:
            raise ValueError(f'Cannot resolve view links in {path}: {error}') from error
    return checked, len(inventories)


def assert_scope(acceptance, surfaces):
    generation = acceptance['stage6Generation']
    indexed = lambda group: {r['id']: r for r in acceptance[group]}
    http = indexed('httpCalls')
    expanded = {key for key, (file, _) in surfaces.items()
                if file.startswith(('endpoint-', 'continuation-'))}
    allowed = {http[c]['definitionId'] for c in generation['httpCallIds']}
    allowed.update(generation['boundedContinuationRootIds'])
    require(expanded == allowed, f'expansion outside accepted scope: {sorted(expanded ^ allowed)}')
    for r in acceptance['definitions']:
        if r['acceptance'] in ('BLOCKED', 'OBSERVATION_ONLY'):
            require(surfaces[r['id']][0] == 'source-catalog.md'
                    and '### 源根流程' not in surfaces[r['id']][1], 'frozen/navigation only: ' + r['id'])
    for key in generation['conditionalNotesOnlyRelationshipIds']:
        _, text = surfaces[key]
        require('条件关联说明。' in text
                and '- 守卫 · ' in text and '可用条件 · ' in text
                and not re.search(r'(?im)^\s*(?:- )?\d+\. |--> |==>|^\s*`{3}mermaid|执行边|执行步骤', text),
                'conditional relation rendered as execution: ' + key)
    for key in generation['originalRootRelationshipIds']:
        row = indexed('relationships')[key]
        require('原根同步调用' in surfaces[row['originalRoot']['id']][1]
                and all(f'`{node}`' in surfaces[row['originalRoot']['id']][1]
                        for node in row['sourceNodeIds']), key)
    data = surfaces[g.DATA][1].split('### 源根流程', 1)[1]
    require(not re.search(r'sendDataExternal|\bsendData\b|onFailure|failureCollections|effectDisposition|'
                          r'externalEffects|RETAINED|COMMITTED|\bSUCCESS\b|chunkSent', data)
            and all(s in data for s in ('taskPayload', 'decode', 'workerArguments', 'chunkExists',
                                        'sentFlag', 'NO_OP', 'dry-run', 'markSent', 'UNKNOWN')),
            g.DATA + ' finance data exclusion')
    require(data.index('chunkExists') < data.index('sentFlag') < data.index('alreadySent')
            < data.index('sendEnabled') < data.index('markSent'), 'finance data sequence')
    require(re.search(r'(?m)^    - 标记为真时[^\n]*\n    - 标记为假时[^\n]*\n'
                      r'      - [^\n]*setSentFlag', data), 'finance data dry-run branch')
    close = surfaces['relation.finance-data-to-close-state'][1]
    finder = surfaces['relation.finance-finder-to-data'][1]
    require(all(s in close for s in ('requireMatchingRow', 'requireNoUnsentRows', 'requireBatchNotFinished',
                                     'chunkNr', '禁止将目标行状态归因'))
            and all(s in finder for s in ('同一 Task', '成功读取', 'Task.payload', 'UUID/chunkNr')),
            'finance state and independent activation')
    for bid in generation['behaviorIds']:
        body = surfaces[bid][1]
        defaults = body.split('默认 UNKNOWN，区分信封缺席与有信封但结论未知')[1:]
        require(len(defaults) == len(indexed('behaviors')[bid]['callIds']), 'CALL default count ' + bid)
        for excerpt in defaults:
            result = re.search(r'声明结果[^\n]*?"business": \{"status": "([A-Z_]+)"', excerpt)
            require(result and result[1] == 'UNKNOWN', 'CALL default result ' + bid)
    for call_id in generation['explicitBodyOnlyCallIds']:
        bid, sid = call_id.split('#')
        require('显式 body 许可' in surfaces[bid][1] and '缺席 body 的 wire 为 UNKNOWN' in surfaces[bid][1]
                and f'CALL `{sid}`' in surfaces[bid][1], call_id)
    decision = surfaces['op.http.behandling-steg-controller.send-til-beslutter'][1]
    for block in acceptance['automaticWorkerBindingBlocks']:
        require(re.search(rf'\x60{block["nodeId"]}\x60[^\n]+保存观察，worker 绑定 BLOCKED', decision),
                block['nodeId'])


def regressions(acceptance, surfaces):
    examples = [
        ('CONDITIONAL_AS_EXECUTION', 'relation.finance-finder-to-data', lambda p, t: (p, t + '\n- 执行步骤 --> data\n')),
        ('FROZEN_EXPANSION', 'op.http.samhandler-controller.sok-samhandlerinfo-fra-navn',
         lambda p, t: ('endpoint-01.md', t + '\n### 源根流程\n')),
        ('FORMAL_FINANCE_EFFECT', g.DATA,
         lambda p, t: (p, t + '\n- externalEffects sendDataExternal RETAINED\n')),
        ('UNKNOWN_AS_SUCCESS', 'behavior.manage-treatment-wait',
         lambda p, t: (p, re.sub(r'(默认 UNKNOWN[^\n]*\n[\s\S]*?"business": \{"status": )"UNKNOWN"',
                                 r'\1"SUCCESS"', t, count=1))),
    ]
    for name, key, change in examples:
        mutated = dict(surfaces)
        mutated[key] = change(*surfaces[key])
        require(mutated[key] != surfaces[key], f'ineffective mutation {name}')
        try:
            assert_scope(acceptance, mutated)
        except ValueError as error:
            require(key in str(error), (name, str(error)))
        else:
            raise ValueError('undetected mutation ' + name)
    return [name for name, _, _ in examples]


def targeted(acceptance):
    stage5 = module('stage5_for_targeted_recheck', 'stage-5-check.py')
    selected = ('wait', 'decision', 'finance', 'tasksAndThreads')
    comparisons = stage5.source_checks()
    require(all(comparisons[key] == acceptance['sourceComparisons'][key] for key in selected),
            'ordered source recheck')
    behaviors = g.reviewed.read_gt(g.BEHAVIORS)['behaviors']
    relationships = {r['id']: r for r in acceptance['relationships']}
    nested = 'op.http.satsendring-controller.utfor-satsendring-pa-liste-identer'
    definitions = {nested: yaml_document(g.GT / f'endpoint-facts/definitions/{nested}.yaml')}
    cases = stage5.finite_cases(behaviors, definitions, relationships)
    require(cases == acceptance['offlineCounterexamples'], 'bounded offline replay')
    return {key: len(comparisons[key]) for key in selected}, sum(len(r['cases']) for r in cases)


def check_ledger(progress, coverage):
    stage = progress['stages']['stage6']
    require(stage['status'] == 'COMPLETED' and stage['structure'] == 'PASS'
            and stage['semanticSelfReview'] == 'COMPLETED_WITH_EXPLICIT_LIMITS', 'Stage 6 ledger')
    execution = stage['execution']
    require(execution['status'] == 'READY_FOR_INDEPENDENT_REVIEW' and execution['coverage'] == coverage
            and execution['entryChecksRef'] == g.ENTRY, 'Stage 6 execution')
    views = {'views/' + file.name for file in (g.GT / 'views').iterdir()}
    existing_reviews = {g.ENTRY, 'reviews/stage-6-generate.py', 'reviews/stage-6-check.py',
                        'reviews/stage-6-handoff.md'}
    published = execution['recordedEdits']
    recovered = execution['reusedWithoutConfirmedReceipt']
    require(views <= published.keys() and published.keys().isdisjoint(recovered)
            and published.keys() | recovered.keys() == views | existing_reviews,
            'recorded file coverage')
    for path, row in published.items():
        require(g.file_hash(g.GT / path) == row['sha256']
                and row['receipt'].startswith('Recorded diff for ')
                and row['receipt'].endswith('/' + path), path)
    for path, row in recovered.items():
        require(g.file_hash(g.GT / path) == row['sha256']
                and row['historicalReceipt'] == 'UNCONFIRMED', path)
    require(execution['historicalReceiptStatus'] == 'UNCONFIRMED'
            and execution['beforeRegistration']['result'] == 'PASS'
            and execution['beforeRegistration']['coverage'] == coverage,
            'Stage 6 recovery and pre-registration result')
    review = stage['externalReview']
    require(review['status'] in ('NOT_REQUESTED', 'PENDING', 'CHANGES_REQUESTED', 'PASSED')
            and (review['status'] != 'PASSED' or (
                review['reviewer'] and review['reviewedAt'] and review['evidence']
                and g.file_hash(g.GT / review['evidence']) == review['evidenceSha256'])),
            'Stage 6 independent review')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before-registration', action='store_true',
                        help='Validate generated files while Stage 6 still has its entry status.')
    args = parser.parse_args()
    root = g.GT / 'views'
    expected, recomputed = g.generate()
    actual = {file.name: file.read_bytes() for file in root.iterdir()}
    require(actual.keys() == expected.keys(), 'published view inventory')
    for name, data in actual.items():
        require(data == expected[name], f'published bytes differ from regeneration: {name}')
    manifest = json.loads(actual[g.MANIFEST])
    require(manifest == recomputed, 'generation manifest')
    surfaces = registry(manifest, actual)
    acceptance = g.reviewed.read_gt(g.ACCEPTANCE)
    assert_scope(acceptance, surfaces)
    mutations = regressions(acceptance, surfaces)
    links, markdown = verify_links(actual, root)
    traces, fixtures = targeted(acceptance)
    progress = g.reviewed.read_gt(g.PROGRESS)
    if args.before_registration:
        stage = progress['stages']['stage6']
        require(stage['status'] == 'NOT_STARTED'
                and stage['externalReview']['status'] == 'NOT_REQUESTED', 'historical entry state')
    else:
        check_ledger(progress, manifest['coverage'])
    audit = subprocess.run(
        ['python3', '-B', str(HERE / 'stage-0-audit.py'), '--verify-source'], cwd=g.PROJECT,
        check=True, text=True, capture_output=True)
    print(json.dumps({
        'result': 'PASS', 'coverage': manifest['coverage'], 'regeneratedByteIdentical': len(actual),
        'checkedLinks': links, 'markdownFiles': markdown, 'targetedSourceTraces': traces,
        'offlineReplayCases': fixtures, 'detectedMutations': mutations,
        'sourceBaseline': json.loads(audit.stdout),
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
