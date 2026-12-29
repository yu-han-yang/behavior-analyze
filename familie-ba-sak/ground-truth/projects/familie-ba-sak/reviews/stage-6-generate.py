#!/usr/bin/env python3
"""Generate the Stage 6 reading views from the pinned Stage 5 allowlist."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import re
from urllib.parse import quote

GT = Path(__file__).resolve().parents[1]
PROJECT = GT.parents[2]
ACCEPTANCE = 'reviews/stage-5-acceptance.yaml'
ACCEPTANCE_SHA = '0e187f3ff897764a0505aa69119226709493e8c8c815add221e78e6db78a9413'
BEHAVIORS = 'assembled-behaviors/behaviors.yaml'
PROGRESS = 'reconstruction-progress.yaml'
REVIEW = 'reviews/stage-5-external-review-2026-11-16-112344.md'
ENTRY = 'reviews/stage-6-entry-checks.json'
DATA = 'task.konsistensavstem-data'
FINDING = 'S5-FINANCE-DATA-EFFECT-DISPOSITION'
MANIFEST = 'manifest.json'
RELATION_GROUPS = {
    'originalRootRelationshipIds': ('原执行根的同步调用', 'PASSED', 3),
    'conditionalNotesOnlyRelationshipIds': ('条件关联说明', 'LIMITED', 44),
    'blockedRelationshipIds': ('阻塞关系', 'BLOCKED', 19),
    'observationOnlyRelationshipIds': ('仅源码观察', 'OBSERVATION_ONLY', 4),
}
EFFECT_KEYS = ('localEffects', 'externalEffects', 'asyncEffects')

spec = spec_from_file_location('reviewed_stage4', GT / 'reviews/stage-4-check.py')
reviewed = module_from_spec(spec)
spec.loader.exec_module(reviewed)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def file_hash(path):
    return digest(path.read_bytes())


def pointer(ref, *parts):
    return ref + ('' if '#' in ref else '#') + ''.join(
        '/' + str(p).replace('~', '~0').replace('/', '~1') for p in parts)


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(', ', ': '), default=str)


def plain(value):
    return ' '.join(str(value).replace('<', '&lt;').replace('>', '&gt;').split())


def code(value):
    value = str(value) if isinstance(value, str) else json_text(value)
    delimiter = '`' * (1 + max((len(s) for s in re.findall(r'`+', value)), default=0))
    value = ' '.join(value.split())
    pad = ' ' if value.startswith('`') or value.endswith('`') else ''
    return delimiter + pad + value + pad + delimiter


def no_evidence(value):
    if isinstance(value, dict):
        return {k: no_evidence(v) for k, v in value.items()
                if k not in ('evidence', 'handlerEvidence')}
    if isinstance(value, list):
        return [no_evidence(item) for item in value]
    return value


def select(value, keys):
    return {key: value[key] for key in keys if key in value}


def anchor(value):
    require(re.fullmatch('[a-z0-9._-]+', value), value)
    return value.replace('.', '')


def source_ref(evidence):
    return f'{evidence["path"]}#L{evidence["lines"]["start"]}-L{evidence["lines"]["end"]}'


class Baseline:
    def __init__(self):
        self.progress = reviewed.read_gt(PROGRESS)
        review = self.progress['stages']['stage5']['externalReview']
        require(self.progress['stages']['stage5']['status'] == 'COMPLETED'
                and review['status'] == 'PASSED' and review['registration']['status'] == 'REGISTERED'
                and review['reviewer'] and review['reviewedAt'] and review['evidence'] == REVIEW
                and review['stage6GenerationRef'] == ACCEPTANCE + '#/stage6Generation'
                and review['reviewedAcceptanceSha256'] == review['reviewedArtifacts'][ACCEPTANCE] == ACCEPTANCE_SHA,
                'Stage 5 independent review registration')
        self.hashes = {**review['reviewedArtifacts'], REVIEW: review['evidenceSha256']}
        self.verify_hashes(self.hashes)
        self.acceptance = reviewed.read_gt(ACCEPTANCE)
        self.generation = self.acceptance['stage6Generation']
        base = self.acceptance['baseline']
        source = self.progress['sourceBaseline']
        require(base['revision'] == review['sourceRevision'] == source['revision']
                and base['treeSha256'] == review['sourceTreeSha256'] == source['treeSha256']
                and base['contractVersion'] == review['contractVersion'] == self.progress['dslVersion'] == '0.2.8',
                'Stage 5 source and contract baseline')
        require(self.generation['requiredExternalReview'] == {
            'stage': 'stage5', 'status': 'PASSED', 'requireEvidence': True}
            and self.generation['requirePerRecordLimits'] is True
            and self.generation['automaticExecutionAllowed'] is False
            and self.generation['includeSourceCatalogAsAcceptedViews'] is False, 'generation policy')
        self.hashes.update(base['artifactSha256'])
        self.verify_hashes(base['artifactSha256'])
        self.hashes[ENTRY] = file_hash(GT / ENTRY)
        self.hashes['source-manifest.yaml'] = file_hash(GT / 'source-manifest.yaml')
        manifest_source = reviewed.read_gt('source-manifest.yaml')['sourceBaseline']
        require(all(manifest_source[k] == base[k] for k in ('revision', 'treeSha256')),
                'source manifest baseline')
        entry = json.loads((GT / ENTRY).read_bytes())
        require(entry['stage6StatusAtRun'] == 'NOT_STARTED'
                and entry['stage6ExternalReviewAtRun'] == 'NOT_REQUESTED'
                and entry['stage5']['exitCode'] == entry['sourceBaseline']['exitCode'] == 0
                and entry['stage5']['result'] == self.acceptance['coverage']
                and entry['sourceBaseline']['result']['sourceBaseline'] == 'PASS'
                and entry['sourceBaseline']['result']['dependencyMetadataBaseline'] == 'PASS',
                'captured Stage 6 entry checks')
        self.rows = {}
        for group in ('behaviors', 'httpCalls', 'independentContinuationRoots', 'definitions',
                      'definitionUses', 'relationships'):
            self.rows[group] = {
                r['id']: (r, pointer(ACCEPTANCE, group, i))
                for i, r in enumerate(self.acceptance[group])
            }
            require(len(self.rows[group]) == len(self.acceptance[group]), group)
        definitions = {r['definitionRef']: r['definitionSha256']
                       for r in self.acceptance['definitions']}
        self.verify_hashes(definitions)
        self.hashes.update(definitions)
        self.inputs = {
            'revision': base['revision'], 'treeSha256': base['treeSha256'],
            'contractVersion': base['contractVersion'], 'acceptanceSha256': ACCEPTANCE_SHA,
            'externalReviewRef': REVIEW,
        }

    @staticmethod
    def verify_hashes(hashes):
        for path, expected in hashes.items():
            require(file_hash(GT / path) == expected, f'upstream SHA-256 {path}')

    def permitted(self, key, group, status, count):
        ids = self.generation[key]
        table = self.rows[group]
        expected = {k for k, (r, _) in table.items() if r['acceptance'] in status}
        require(len(ids) == count and len(set(ids)) == count and set(ids) == expected, key)
        for i, item_id in enumerate(ids):
            row, ref = table[item_id]
            require(row['allowedUse'], ref)
            yield row, ref, pointer(ACCEPTANCE, 'stage6Generation', key, i)

    def usage(self, view, row, call=False):
        expected = 'PASSED' if call else 'LIMITED'
        did = row['definitionId'] if call else row['id']
        for use_id in row['useIds']:
            item, ref = self.rows['definitionUses'][use_id]
            require(item['acceptance'] == expected and item['definitionId'] == did, ref)
            if call:
                require(item['callId'] == row['callId']
                        and row['id'] == item['behaviorId'] + '#' + item['callId'], ref)
            stage2_ref = item['stage2ReviewRecord']
            checked = reviewed.resolve_review_record(stage2_ref)
            require(checked['id'] == did and checked['definitionRef'] == row['definitionRef'], stage2_ref)
            stage2_path = stage2_ref.split('#')[0]
            if stage2_path not in self.hashes:
                self.hashes[stage2_path] = file_hash(GT / stage2_path)
            view.lines.append(
                f'- {view.ref(ref, "使用记录")} · {view.ref(stage2_ref, "Stage 2 个人复核")} · '
                f'{plain(item["allowedUse"])}')
            view.fields(item, ('allowedPaths', 'inputs', 'outputs', 'unresolvedIds'), '  ')
            limits = checked.get('definitions', {})
            view.fields(limits, ('allowedUses', 'forbiddenDependencies'), '  ')
            if checked.get('useLimits'):
                view.lines.append(f'  - {view.ref(pointer(stage2_ref, "useLimits"), "该路径的补充限制")}')
            view.fields(item, ('restrictionOrNonAdoptionReason',), '  ')
            view.lines.append(f'  - {view.ref(item["availabilityRef"], "输出可用条件")} · '
                              f'{view.ref(item["prohibitedUsesRef"], "禁止依赖记录")}')
            view.source_refs.add(use_id)
            view.permit_refs.add(ref)


class View:
    def __init__(self, path, title):
        self.path = path
        self.lines = [f'# {title}', '', '[返回索引](README.md)', '',
                      '由受审 DSL 和 Stage 5 许可生成。节点链接中的片段按 YAML 路径定位。', '']
        self.source_refs = set()
        self.permit_refs = set()
        self.entries = []
        self.relative_paths = {}

    def url(self, path, frag=''):
        if path not in self.relative_paths:
            target = (PROJECT if path.startswith('src/') else GT) / path
            relative = os.path.relpath(target, GT / 'views' / Path(self.path).parent)
            self.relative_paths[path] = quote(relative, safe='/._-')
        return self.relative_paths[path] + ('#' + quote(frag, safe='/~._-') if frag else '')

    def ref(self, ref, label=None):
        path, _, frag = ref.partition('#')
        return f'[{label or code(ref)}]({self.url(path, frag)})'

    def local(self, file, key, label):
        return f'[{label}]({file}#{anchor(key)})'

    def evidence(self, obj):
        rows = obj.get('evidence', obj.get('handlerEvidence', []))
        if not isinstance(rows, list):
            return ''
        refs = list(dict.fromkeys(source_ref(a) for a in rows
                    if isinstance(a, dict) and str(a.get('path', '')).startswith('src/')
                    and 'lines' in a))
        return ''.join(' · ' + self.ref(r, '源码 ' + r.rsplit('#', 1)[-1])
                       for r in refs[:2])

    def section(self, item_id, summary, source, permit, generation=None):
        anchor(item_id)
        self.lines.extend((f'## {item_id}', '', plain(summary), '',
                           f'{self.ref(source, "源定义")} · {self.ref(permit, "逐项许可")}'
                           + (f' · {self.ref(generation, "生成许可")}' if generation else ''), ''))
        self.source_refs.add(source)
        self.permit_refs.add(permit)
        if generation:
            self.permit_refs.add(generation)
        self.entries.append(item_id)

    def fields(self, obj, keys, indent=''):
        for key in keys:
            if key in obj and obj[key] not in ([], {}):
                self.lines.append(f'{indent}- {code(key)} {code(no_evidence(obj[key]))}')

    def scope(self, row):
        self.lines.append(f'**{row["acceptance"]}** · {plain(row["allowedUse"])}')
        if row.get('restrictionOrNonAdoptionReason'):
            self.lines.append(f'  {plain(row["restrictionOrNonAdoptionReason"])}')
        self.lines.append('')

    def bytes(self):
        return ('\n'.join(self.lines).rstrip() + '\n').encode()


def input_rows(view, root, root_ref, allowed=None):
    selected = set(allowed) if allowed is not None else None
    for i, item in enumerate(root.get('inputs', [])):
        if selected is None or item['id'] in selected:
            fields = select(item, ('type', 'location', 'name', 'pointer', 'required',
                                   'nullable', 'default', 'semantics', 'validation'))
            view.lines.append(f'- 输入 {view.ref(pointer(root_ref, "inputs", i), code(item["id"]))} '
                              f'{code(no_evidence(fields))}')
    for i, item in enumerate(root.get('outputs', [])):
        if selected is None or item['id'] in selected:
            fields = select(item, ('location', 'pointer', 'name', 'availableWhen', 'semantics'))
            view.lines.append(f'- 输出 {view.ref(pointer(root_ref, "outputs", i), code(item["id"]))} '
                              f'{code(no_evidence(fields))}')


def label(step):
    return plain(step.get('description') or step.get('target') or '')


class Flow:
    """Print a structured flow. Only DSL flow lists and explicit controls form edges."""

    def __init__(self, view, root, call_links, inherited_call=None):
        self.view = view
        self.root = root
        self.call_links = call_links
        self.inherited_call = inherited_call
        self.data = root['id'] == DATA
        self.rendered_nodes = {}
        self.effect_references = {}
        self.disposition_summaries = {}
        self.call_ids = []

    def add(self, indent, text):
        self.view.lines.append(f'{indent}- {text}')

    def control(self, obj, indent):
        if obj.get('control'):
            control = obj['control']
            require(control['kind'] in ('NEXT', 'END', 'BREAK', 'CONTINUE', 'PROPAGATE_FAILURE'),
                    f'control {control}')
            self.add(indent, '控制 ' + code(control))

    def envelope(self, result, ref, indent):
        if not isinstance(result, dict) or 'business' not in result:
            return
        sections = select(result, ('http', 'business', 'background'))
        self.add(indent, f'{self.view.ref(ref, "声明结果")} {code(no_evidence(sections))}')
        for key in ('failures', 'failureCollections', 'effectCollections', 'effectDispositionCollections'):
            if result.get(key):
                entries = result[key]
                self.add(indent, f'{self.view.ref(pointer(ref, key), key)} '
                         + code(no_evidence(entries) if self.root['kind'] == 'Behavior'
                                else self.compact_failures(key, entries)))
        dispositions = result.get('effectDisposition', [])
        if not dispositions:
            return
        disposition_link = self.view.ref(pointer(ref, 'effectDisposition'), '条件处置')
        if self.root['kind'] != 'Behavior':
            # Shared DSL envelopes reuse large disposition lists through YAML aliases.
            # The producing steps carry effect identities and each envelope links to its full rules.
            identity = id(dispositions)
            if identity not in self.disposition_summaries:
                states = list(dict.fromkeys(item['state'] for item in dispositions if 'state' in item))
                self.disposition_summaries[identity] = {'规则数': len(dispositions), '可能处置': states}
                for item in dispositions:
                    if 'effectRef' in item:
                        effect = item['effectRef']
                        self.effect_references[id(effect)] = effect
            self.add(indent, f'{disposition_link} {code(self.disposition_summaries[identity])} · 逐实例条件见 DSL 条目。')
            return
        grouped = {}
        for item in dispositions:
            if 'effectRef' not in item:
                self.add(indent, '效果选择或量化 ' + code(no_evidence(item)))
                continue
            effect = item['effectRef']
            self.effect_references[id(effect)] = effect
            identity = json_text(no_evidence(effect))
            grouped.setdefault(identity, []).append(select(item, ('state', 'when', 'quantification')))
        for identity, states in grouped.items():
            self.add(indent, f'{disposition_link} {code(identity)} {code(no_evidence(states))}')

    @staticmethod
    def compact_failures(key, entries):
        if key != 'failures' or not isinstance(entries, list):
            return no_evidence(entries)
        return [select(e, ('kind', 'step', 'reason', 'propagation', 'exception'))
                if isinstance(e, dict) else e for e in entries]

    def branch(self, obj, ref, indent, title, loops):
        if isinstance(obj, list):
            self.add(indent, title + ' · ' + self.view.ref(ref, 'DSL 分支'))
            self.steps(obj, ref, indent + '  ', loops)
            return
        if not isinstance(obj, dict):
            self.add(indent, title + ' · ' + code(obj) + ' · ' + self.view.ref(ref, 'DSL 分支'))
            return
        text = title
        if 'when' in obj:
            text += ' ' + code(no_evidence(obj['when']))
        for key in ('handling', 'description', 'reason', 'meaning', 'remaining'):
            if obj.get(key):
                text += ' · ' + plain(obj[key])
        self.add(indent, text + ' · ' + self.view.ref(ref, 'DSL 分支'))
        self.view.fields(obj, ('parameterBinding', 'binding', 'propagation', 'remaining'),
                         indent + '  ')
        self.steps(obj.get('flow', []), pointer(ref, 'flow'), indent + '  ', loops)
        self.envelope(obj.get('result'), pointer(ref, 'result'), indent + '  ')
        self.control(obj, indent + '  ')

    def steps(self, nodes, ref, indent='', loops=()):
        for i, step in enumerate(nodes):
            loc = pointer(ref, i)
            kind, sid = step['kind'], step['id']
            require(kind in ('ACTION', 'ASYNC_SCHEDULE', 'TRANSACTION', 'END',
                             'DECISION', 'SWITCH', 'LOOP', 'FIXPOINT', 'CALL'), (self.root['id'], sid, kind))
            require(sid not in self.rendered_nodes, (self.root['id'], sid))
            self.rendered_nodes[sid] = (loc, loops, kind)
            marker = f'{i + 1}. '
            self.view.lines.append(f'{indent}{marker}{code(kind)} {self.view.ref(loc, code(sid))}'
                                   + (' · ' + label(step) if label(step) else '') + self.view.evidence(step))
            child = indent + ' ' * len(marker)
            if kind == 'END':
                if self.data:
                    require(sid == 'skip' and step['result']['business']['status'] == 'NO_OP', sid)
                    # Keep just the proved NO_OP status. The original envelope is out of scope.
                    self.add(child, '业务结论 ' + code('NO_OP') + ' · 已标记发送，源码提前返回。')
                else:
                    self.envelope(step['result'], pointer(loc, 'result'), child)
            if kind == 'CALL':
                self.call(step, loc, child, loops)
            if kind in ('ACTION', 'ASYNC_SCHEDULE', 'TRANSACTION'):
                fields = ('action', 'with', 'result', 'schedulePoint', 'mechanism', 'durability',
                          'activation', 'continuationRef', 'manager', 'propagation',
                          'scope', 'begin', 'commit', 'rollback', 'writeGuard')
                if step.get('description') and step.get('target'):
                    fields += ('target',)
                if not self.data:
                    fields += ('collect', 'failureCollectors')
                self.view.fields(step, fields, child)
                if kind != 'ASYNC_SCHEDULE' and step.get('continuationRef'):
                    self.add(child, '后台关联按实际独立入口核对。')
            if kind == 'DECISION':
                self.view.fields(step, ('result', 'merge'), child)
                for key, title in (('then', '条件为真'), ('else', '条件为假')):
                    self.add(child, title + ' · ' + code(no_evidence(step['condition'])))
                    self.steps(step[key], pointer(loc, key), child + '  ', loops)
                    if not step[key]:
                        self.add(child + '  ', '本分支无步骤，正常合流。')
            if kind == 'SWITCH':
                self.view.fields(step, ('select', 'merge', 'result'), child)
                for j, case in enumerate(step['cases']):
                    self.branch(case, pointer(loc, 'cases', j), child, f'首匹配候选 {j + 1}', loops)
                self.branch(step['default'], pointer(loc, 'default'), child, '无匹配时走默认分支', loops)
            if kind == 'LOOP':
                actual = loops + (sid,)
                self.view.fields(step, ('over', 'item', 'index', 'mode', 'exit', 'collect',
                                        'concurrency', 'parallel', 'evaluation', 'result'), child)
                self.add(child, '迭代体 · 以实际索引区分同值项')
                self.steps(step['body'], pointer(loc, 'body'), child + '  ', actual)
                for key, title, branch_loops in (('onEmpty', '空集合', loops),
                                                  ('onItemFailure', '当前项失败', actual)):
                    self.branch(step[key], pointer(loc, key), child, title, branch_loops)
            if kind == 'FIXPOINT':
                self.view.fields(step, ('initialState', 'test', 'condition'), child)
                self.add(child, '每轮测试一次；条件为真执行本体，正常完成后替换状态并开始下一轮。')
                self.steps(step['body'], pointer(loc, 'body'), child + '  ', loops)
                self.view.fields(step, ('nextState', 'result', 'exit', 'failure'), child)
            if kind != 'LOOP':
                for key in ('flow', 'body'):
                    if key in step and (key != 'body' or kind != 'FIXPOINT'):
                        self.steps(step[key], pointer(loc, key), child, loops)
            if not self.data:
                for j, failure in enumerate(step.get('onFailure', [])):
                    self.branch(failure, pointer(loc, 'onFailure', j), child,
                                f'失败分支 {j + 1}', loops)
                self.effects(step, loc, child, loops)
            self.control(step, child)

    def call(self, step, loc, indent, loops):
        call_id = self.root['id'] + '#' + step['id']
        row, record_ref, permit_ref, path = self.call_links[call_id]
        require(step['endpointRef'] == row['definitionId'] and step['with'] == row['bindings']
                and step['method'] == row['method'] and step['route'] == row['route'], call_id)
        self.call_ids.append(call_id)
        self.view.source_refs.add(loc)
        self.view.permit_refs.update((record_ref, permit_ref))
        self.add(indent, f'{code(row["method"] + " " + row["route"])} · CALL {code(step["id"])} · '
                 f'{self.view.local(path, row["definitionId"], "展开共享 Endpoint")} · '
                 f'{self.view.ref(record_ref, "调用许可")} · {self.view.ref(permit_ref, "生成条目")}')
        self.add(indent, plain(row['allowedUse']) + ' ' + plain(row['restrictionOrNonAdoptionReason']))
        if row['acceptance'] == 'LIMITED':
            self.add(indent, '显式 body 许可，包含共享定义允许的 null。缺席 body 的 wire 为 UNKNOWN。')
        self.view.fields(step, ('with', 'constraints'), indent)
        self.add(indent, self.view.ref(row['guardRef'], '独立部署与请求守卫') + ' · CALL 结果处理按首匹配。')
        handling = pointer(loc, 'resultHandling')
        for j, case in enumerate(step['resultHandling']['cases']):
            self.branch(case, pointer(handling, 'cases', j), indent, f'首匹配候选 {j + 1}', loops)
        self.branch(step['resultHandling']['default'], pointer(handling, 'default'), indent,
                    '默认 UNKNOWN，区分信封缺席与有信封但结论未知', loops)

    def effects(self, step, loc, indent, loops):
        for category in EFFECT_KEYS:
            for j, effect in enumerate(step.get(category, [])):
                identity = {'definitionRef': self.root['id'], 'effectId': effect['id'],
                            'iterations': [{'loopId': loop, 'index': f'$loop.{loop}.index'}
                                           for loop in loops]}
                if self.inherited_call:
                    identity['callId'] = self.inherited_call
                if self.root['kind'] == 'Continuation':
                    trigger = self.root['trigger']
                    identity['executionId'] = trigger.get('executionId', 'UNKNOWN')
                    if 'correlation' in trigger:
                        identity['correlation'] = trigger['correlation']
                fields = select(effect, ('target', 'action', 'when', 'phase', 'status', 'durability',
                                         'mechanism', 'continuationRef', 'correlation', 'activation',
                                         'schedulePoint', 'executionId', 'attempt', 'confirmation'))
                self.add(indent, f'{code(category)} {self.view.ref(pointer(loc, category, j), code(effect["id"]))} '
                         f'{code(identity)} {code(no_evidence(fields))}')


def finance_data(flow, root_ref):
    """Positive projection of the accepted finance data paths, grounded in named nodes."""
    root = flow.root
    worker, = root['flow']
    expected = ('taskPayload', 'decode', 'workerArguments', 'entryLog', 'chunk', 'chunkExists',
                'sentFlag', 'alreadySent', 'sendEnabled', 'setSentFlag', 'markSent', 'done')
    require(tuple(s['id'] for s in worker['flow']) == expected and worker['id'] == 'workerExecution', DATA)
    by_id = {s['id']: (i, s) for i, s in enumerate(worker['flow'])}
    base = pointer(root_ref, 'flow', 0, 'flow')
    entry = pointer(root_ref, 'flow', 0)
    flow.rendered_nodes[worker['id']] = (entry, (), worker['kind'])
    flow.add('', f'{flow.view.ref(entry, code(worker["id"]))} · 独立 Task 入口。')
    included = ('taskPayload', 'decode', 'workerArguments', 'chunk', 'chunkExists', 'sentFlag',
                'alreadySent', 'sendEnabled', 'setSentFlag', 'markSent')
    for name in included:
        i, node = by_id[name]
        loc = pointer(base, i)
        flow.rendered_nodes[name] = (loc, (), node['kind'])
        details = flow.view.ref(loc, code(name)) + flow.view.evidence(node)
        if node['kind'] == 'DECISION':
            flow.add('  ', details + ' · ' + code(no_evidence(node['condition'])))
        elif name in ('setSentFlag', 'markSent'):
            flow.add('      ', details + ' · ' +
                     ('本地对象设 erSendt=true。' if name == 'setSentFlag'
                      else '本地 repository.save 调用位置。提交及跨请求可见性为 UNKNOWN。'))
            flow.view.fields(node, ('with',), '        ')
        else:
            flow.add('  ', details + ' · ' + label(node))
            flow.view.fields(node, ('with', 'result'), '    ')
        if name == 'chunkExists':
            flow.add('    ', '无匹配行时在此结束许可路径。')
        elif name == 'alreadySent':
            skip = node['then'][1]
            require(skip['id'] == 'skip' and skip['result']['business']['status'] == 'NO_OP', DATA)
            flow.rendered_nodes['skip'] = (pointer(loc, 'then', 1), (), skip['kind'])
            flow.add('    ', '标记为真时 ' + flow.view.ref(pointer(loc, 'then', 1, 'result', 'business'),
                                                               '已发送 NO_OP') + '，源码提前返回。')
        elif name == 'sendEnabled':
            dry_run, = node['else']
            require(dry_run['id'] == 'dryRunLog', DATA)
            flow.rendered_nodes['dryRunLog'] = (pointer(loc, 'else', 0), (), dry_run['kind'])
            flow.add('    ', '标记为真时止于正式分支许可边界。')
            flow.add('    ', '标记为假时 ' + flow.view.ref(pointer(loc, 'else', 0), code(dry_run['id']))
                     + ' · dry-run 后进入下列本地标记边界。')
    flow.add('', '阶段 5 仍开放 data 共享定义复审。'
             + flow.view.ref(pointer(ACCEPTANCE, 'openFindings', 0), '排除项与复审要求'))


def grouped_pages(prefix, title, items, size, subdivisions=None):
    pages = []
    for offset in range(0, len(items), size):
        number = 1 + offset // size
        group = items[offset:offset + size]
        lengths = (subdivisions or {}).get(number, (len(group),))
        require(sum(lengths) == len(group), ('page subdivision', prefix, number))
        start = 0
        for part, length in enumerate(lengths, 1):
            suffix = f'-part-{part}' if part > 1 else ''
            name = f'{prefix}-{number:02}{suffix}.md'
            pages.append((View(name, title), group[start:start + length]))
            start += length
    return pages


def render_relation(view, row, ref, permit, expanded):
    view.section(row['id'], row['kind'], row['staticEvidenceRef'], ref, permit)
    view.scope(row)
    view.lines.append(f'- 生产方 {code(row["fromDefinition"])} · 关联方 {code(row["toDefinition"])}')
    if row['acceptance'] == 'PASSED':
        original = row['originalRoot']['id']
        view.lines.append(f'- 同步服务调用位于 {view.local(expanded[original], original, "原执行根")}。'
                          f' 目标 HTTP 源码定位 {view.ref(row["httpLocatorOnly"]["definitionRef"])}。')
        view.fields(row, ('sourceNodeIds',))
    elif row['acceptance'] == 'LIMITED':
        require(row['requiredConditions'] and row['parameterDependencies']
                and all(p['availableWhen'] for p in row['parameterDependencies']), row['id'])
        view.lines.append('- 条件关联说明。两端各自以实际入口与观察证据为准。')
        for role in ('fromDefinition', 'toDefinition'):
            target = row[role]
            if target in expanded:
                view.lines.append('- 独立查看 ' + view.local(expanded[target], target, code(target)))
    for condition in row['requiredConditions']:
        view.lines.append('- 守卫 · ' + plain(condition))
    for dependency in row['parameterDependencies']:
        view.lines.append(f'- 同值或参数 · {plain(dependency["producedValue"])} → '
                          f'{plain(dependency["consumedBy"])} · {plain(dependency["type"])}')
        view.lines.append('  - 值来源 · ' + plain(dependency['transform']))
        for when in dependency['availableWhen']:
            view.lines.append('  - 可用条件 · ' + plain(when))
    view.fields(row, ('producerCall', 'consumerCall', 'sourceDefinitionNodes', 'producerSites',
                      'binding', 'observedStateJoin', 'bindingBlock', 'activation', 'completion',
                      'ifOnlySavedOrLaunched', 'unavailable'))
    require(row['autoReplayHttp'] is False and row['autoExpandWorker'] is False, row['id'])
    src = [view.ref(source_ref(e), code(e['handler'])) for e in row['sourceEvidence']]
    view.lines.extend(('- ' + ' · '.join(src), ''))
    view.source_refs.add(row['dispositionRef'])


def render_expansion(base, row, ref, permit, view, call_links, original_relations, relation_ids):
    call = 'definitionId' in row
    did = row['definitionId'] if call else row['id']
    definition, def_ref = base.rows['definitions'][did]
    path = row['definitionRef']
    require(path == definition['definitionRef'] and definition['acceptance'] == 'LIMITED', did)
    # Stage 5 already checked these exact bytes with the historical strict loader.
    # Frozen/locator definitions never reach this parser.
    doc = reviewed.read(GT / path, reviewed.yaml.CSafeLoader)
    require(doc['id'] == did and doc['dslVersion'] == definition['dslVersion']
            and doc['kind'] == ('Endpoint' if call else 'Continuation'), did)
    if call:
        require(doc['dslVersion'] == row['dslVersion'] and doc['method'] == row['method']
                and row['route'] in doc['routes'] and row['sharedSource'] == doc['source'], did)
    else:
        require(doc['trigger'] == row['trigger'] and row['flowRef'] == pointer(path, 'flow'), did)
    view.section(did, '对账 data 的独立 Task 绑定、查块、NO_OP、dry-run 及本地写入边界。'
                 if did == DATA else doc['purpose'], path, ref, permit)
    view.permit_refs.add(def_ref)
    view.lines.append(f'- DSL {code(doc["dslVersion"])} · '
                      f'{view.ref(source_ref(doc["source"]), "源码入口")} · {view.ref(def_ref, "共享定义验收")}')
    if call:
        view.lines.append(f'- HTTP {code(row["method"] + " " + row["route"])} · '
                          f'编排 CALL {code(row["id"])}')
    else:
        view.lines.append('- 独立触发与实际关联 ' + code(no_evidence(doc['trigger'])))
    view.scope(row)
    view.scope(definition)
    view.fields(definition, ('prohibitedConclusions', 'unresolvedIds'))
    base.usage(view, row, call=call)
    uses = [base.rows['definitionUses'][use_id][0] for use_id in row['useIds']]
    input_rows(view, doc, path, {key for u in uses for attr in ('inputs', 'outputs') for key in u[attr]})
    if call:
        view.fields(doc, ('availability',))
    for relation_id in relation_ids:
        view.lines.append('- ' + view.local('relationships.md', relation_id, '查看门槛与关联证据 · ' + relation_id))
    original = original_relations.get(did, ())
    for relation, record_ref, permit_ref in original:
        view.lines.append('- 原根同步调用 · ' + view.ref(record_ref, code(relation['id']))
                          + ' · ' + code(relation['sourceNodeIds']))
        view.permit_refs.update((record_ref, permit_ref))
    view.lines.extend(('', '### 源根流程', ''))
    flow = Flow(view, doc, call_links, row['callId'] if call else None)
    if did == DATA:
        finance_data(flow, path)
    else:
        flow.steps(doc['flow'], pointer(path, 'flow'))
        expected = {node['id']: loops for node, loops in reviewed.nodes(doc['flow'])}
        require({k: v[1] for k, v in flow.rendered_nodes.items()} == expected,
                ('flow node and iteration coverage', did))
    for relation, _, _ in original:
        require(set(relation['sourceNodeIds']) <= flow.rendered_nodes.keys(), relation['id'])
        for node_id in relation['sourceNodeIds']:
            view.lines.append('- 原根定位 ' +
                              view.ref(flow.rendered_nodes[node_id][0], code(node_id)))
    for i, block in enumerate(base.acceptance['automaticWorkerBindingBlocks']):
        if block['definitionRef'] != path:
            continue
        require(block['nodeId'] in flow.rendered_nodes and block['assemblyBinding'] == 'BLOCKED'
                and block['allowedUse'] == 'OBSERVE_TASK_SAVE_ONLY', block['nodeId'])
        record = pointer(ACCEPTANCE, 'automaticWorkerBindingBlocks', i)
        view.lines.append('- ' + view.ref(flow.rendered_nodes[block['nodeId']][0], code(block['nodeId']))
                          + ' · ' + plain(block['guard']) + ' · 保存观察，worker 绑定 BLOCKED。'
                          + view.ref(record, '阻塞许可'))
        view.permit_refs.add(record)
    view.lines.append('')
    return flow


def render_behavior(base, row, ref, permit, view, documents, call_links, behavior_relations):
    doc = reviewed.pointer(documents, row['behaviorRef'].split('#', 1)[1])
    require(doc['id'] == row['id'] and doc['dslVersion'] == '0.2.8', row['id'])
    view.section(doc['id'], doc['goal'], row['behaviorRef'], ref, permit)
    view.scope(row)
    input_rows(view, doc, row['behaviorRef'])
    for key in ('requires', 'constraints'):
        for i, item in enumerate(doc[key]):
            view.lines.append(f'- {view.ref(pointer(row["behaviorRef"], key, i), key)} '
                              f'{code(no_evidence(item))}')
    view.lines.extend(('', '### 编排流程', ''))
    flow = Flow(view, doc, call_links)
    flow.steps(doc['flow'], pointer(row['behaviorRef'], 'flow'))
    require(flow.call_ids == row['callIds'], row['id'])
    view.lines.extend(('', '### 路径判读', ''))
    for i, scenario in enumerate(doc['scenarios']):
        expected = scenario['expected']
        fields = select(scenario, ('pathCondition', 'flowRefs'))
        if any(k in expected for k in ('http', 'business', 'control', 'background')):
            fields['expected'] = select(expected, ('http', 'business', 'control', 'background',
                                                    'preservedCallResult', 'sourceEndIds'))
        elif 'relationRef' not in expected:
            fields['expected'] = expected
        view.lines.append('- ' + view.ref(pointer(row['behaviorRef'], 'scenarios', i), code(scenario['id']))
                          + ' ' + code(no_evidence(fields)))
    for relation_id in behavior_relations.get(doc['id'], []):
        view.lines.append('- ' + view.local('relationships.md', relation_id, '关联说明 · ' + relation_id))
    view.fields(doc, ('unresolved',))
    view.lines.append('')
    return flow


def render_catalog(base, expanded):
    view = View('source-catalog.md', '源码导航与冻结位置')
    view.lines.extend(('此目录用于回查源码。覆盖从未进入展开视图的定义，并列出未采用的历史 outbox 声明。', ''))
    for row, ref in base.rows['definitions'].values():
        if row['id'] in expanded:
            continue
        view.section(row['id'], row['kind'], row['definitionRef'], ref)
        view.scope(row)
        view.lines.append('- ' + view.ref(source_ref(row['source']), '源码位置'))
        for use_id in row['useIds']:
            usage, use_ref = base.rows['definitionUses'][use_id]
            if usage['acceptance'] == 'OBSERVATION_ONLY':
                view.lines.append(f'- {view.ref(use_ref, "片段观察许可")} · {plain(usage["allowedUse"])}')
                view.fields(usage, ('allowedPaths', 'restrictionOrNonAdoptionReason'), '  ')
                view.permit_refs.add(use_ref)
        for i, location in enumerate(base.acceptance['locationOnlyUses']):
            if location['id'] == row['id']:
                record = pointer(ACCEPTANCE, 'locationOnlyUses', i)
                view.lines.append(f'- {view.ref(record, "仅定位许可")} · {plain(location["allowedUse"])}')
                view.permit_refs.add(record)
        view.lines.append('')
    view.lines.extend(('## 历史 outbox 声明', ''))
    for i, row in enumerate(base.acceptance['historicalBareOutboxDeclarations']):
        require(row['disposition'] == 'NOT_ADOPTED' and row['assemblyAllowed'] is False
                and row['fileReferenceAllowed'] is False, row['ref'])
        permit = pointer(ACCEPTANCE, 'historicalBareOutboxDeclarations', i)
        view.lines.append(f'- {view.ref(row["ref"])} · {view.ref(permit, "NOT_ADOPTED")} · {plain(row["reason"])}')
        view.source_refs.add(row['ref'])
        view.permit_refs.add(permit)
    return view


def render_index(base, behavior_pages, http_pages, roots, relation_view, catalog, counts):
    view = View('README.md', 'familie-ba-sak 业务流程视图')
    view.lines = ['# familie-ba-sak 业务流程视图', '',
                  f'契约 v{base.inputs["contractVersion"]} · 源码 revision {code(base.inputs["revision"])}', '',
                  f'{view.ref(REVIEW, "Stage 5 独立外审")} · '
                  f'{view.ref(ACCEPTANCE + "#/stage6Generation", "生成许可")} · '
                  f'{view.ref("dsl-contract.md", "DSL 契约")} · '
                  '[生成清单](manifest.json) · [复审交接](../reviews/stage-6-handoff.md)', '',
                  '## 图例', '',
                  '| 视图记号 | 阅读规则 |',
                  '| --- | --- |',
                  '| 同一缩进的编号步骤 | 同一执行根内按源码顺序执行。子流程正常耗尽才回到下一同级步骤。 |',
                  '| 条件、首匹配候选、默认分支 | 条件按原声明求值，SWITCH 和 CALL 结果取第一个匹配。 |',
                  '| 迭代体、空集合、当前项失败 | 按声明的并行或顺序模式及实际索引读；BREAK / CONTINUE 仅作用于目标循环。 |',
                  '| END、失败控制 | END 结束本执行根。事务内仍经过声明的提交或回滚规则，传播的失败保留原身份与已达效果。后台字段是声明的源路径结果，引擎完成需另证。 |',
                  '| 展开共享 Endpoint | 对应当前 CALL ID 和请求绑定。单独打开的 continuation 有自己的输入、触发和执行身份。 |',
                  '| 条件关联说明 | 虚线语义的文字说明，无执行边。任务保存、独立请求、回调和现态匹配各自需要证据。 |',
                  '| UNKNOWN | 无信封时无效果投影。有信封而结论未知时仍保留原信封及可用的失败与效果。 |', '',
                  '提交、跨请求可见性、主动消费与回调、外部效果与投递、实际 HTTP wire 均需运行时证据。', '',
                  '## 已验收编排与展开', '',
                  f'{counts["behaviors"]} 个 Behavior、{counts["httpCalls"]} 个 HTTP CALL、'
                  f'{counts["boundedContinuationRoots"]} 个受限独立 continuation 根。', '']
    for title, pages in (('Behavior 编排', behavior_pages), ('HTTP CALL 的共享 Endpoint 展开', http_pages),
                         ('受限独立 continuation', roots)):
        view.lines.extend((f'### {title}', ''))
        for page, items in pages:
            for row, _, _ in items:
                key = row.get('definitionId', row['id'])
                view.lines.append('- ' + view.local(page.path, key, code(row['id'])))
        view.lines.append('')
    view.lines.extend(('## 关系与源码导航', '',
                       f'- [关系说明]({relation_view.path}) · 3 条原执行根调用、44 条条件关联、19 条阻塞、4 条观察。',
                       f'- [源码导航]({catalog.path}) · 冻结项、纯定位定义与历史 outbox 声明。', ''))
    view.source_refs.update((REVIEW, 'dsl-contract.md', BEHAVIORS))
    view.permit_refs.add(ACCEPTANCE + '#/stage6Generation')
    view.entries = [row['id'] for pages in (behavior_pages, http_pages, roots)
                    for _, items in pages for row, _, _ in items]
    return view


def generate():
    base = Baseline()
    behaviors = list(base.permitted('behaviorIds', 'behaviors', ('PASSED',), 141))
    calls = list(base.permitted('httpCallIds', 'httpCalls', ('PASSED', 'LIMITED'), 144))
    roots = list(base.permitted('boundedContinuationRootIds', 'independentContinuationRoots', ('LIMITED',), 36))
    require({r['id'] for r, _, _ in calls if r['acceptance'] == 'LIMITED'}
            == set(base.generation['explicitBodyOnlyCallIds']) ==
            {r['behaviorId'] + '#' + r['callId'] for r in base.acceptance['explicitBodyScope']}
            and len(base.acceptance['explicitBodyScope']) == 3, 'explicit body scope')
    require(base.generation['openFindings'] == [FINDING]
            and base.acceptance['openFindings'][0]['definitionId'] == DATA, 'data exclusion')
    behavior_pages = grouped_pages('orchestration', '业务编排', behaviors, 18)
    # Keep the larger reviewed roots in smaller volumes for editing and review.
    endpoint_subdivisions = {2: (2, 2, 8), 4: (5, 2, 5), 5: (3, 1, 4, 4), 8: (6, 1, 5)}
    http_pages = grouped_pages('endpoint', '共享 Endpoint 展开', calls, 12, endpoint_subdivisions)
    root_pages = grouped_pages('continuation', '独立 continuation 展开', roots, 9)
    call_links = {r['id']: (r, ref, permit, page.path)
                  for page, items in http_pages for r, ref, permit in items}
    expanded = {r['definitionId']: call_links[r['id']][3] for r, _, _ in calls}
    require(len(expanded) == len(calls), 'one shared view per Endpoint')
    expanded.update({r['id']: page.path for page, items in root_pages for r, _, _ in items})
    require(len(expanded) == 180, 'distinct execution roots')
    relation_view = View('relationships.md', '关系与执行边界')
    original = defaultdict(list)
    by_root = defaultdict(list)
    by_behavior = defaultdict(list)
    for key, (title, status, count) in RELATION_GROUPS.items():
        relation_view.lines.extend((f'# {title}', ''))
        for row, ref, permit in base.permitted(key, 'relationships', (status,), count):
            render_relation(relation_view, row, ref, permit, expanded)
            if status == 'PASSED':
                original[row['originalRoot']['id']].append((row, ref, permit))
            for did in dict.fromkeys((row['fromDefinition'], row['toDefinition'])):
                by_root[did].append(row['id'])
            for binding in ('producerCall', 'consumerCall'):
                if binding in row:
                    behavior_id = row[binding]['behaviorId']
                    if row['id'] not in by_behavior[behavior_id]:
                        by_behavior[behavior_id].append(row['id'])
    documents = reviewed.read(GT / BEHAVIORS)
    all_calls, counts = [], Counter()
    effects_seen, effect_refs, call_definitions = {}, [], {}
    for pages in (http_pages, root_pages, behavior_pages):
        for view, items in pages:
            for row, ref, permit in items:
                if pages is behavior_pages:
                    flow = render_behavior(base, row, ref, permit, view, documents, call_links, by_behavior)
                    _, tests = reviewed.behavior_check(flow.root, call_definitions)
                    counts['offlineCallChecks'] += tests
                    all_calls.extend(flow.call_ids)
                else:
                    did = row.get('definitionId', row['id'])
                    flow = render_expansion(base, row, ref, permit, view, call_links, original, by_root[did])
                    index = reviewed.definition_index(flow.root)
                    effects_seen[did] = index['effects']
                    if 'definitionId' in row:
                        header = select(flow.root, ('kind', 'id', 'method', 'routes', 'inputs'))
                        terminals = {key: select(value, ('http', 'business'))
                                     for key, value in index['ends'].items()}
                        call_definitions[did] = (header, {'effects': index['effects'], 'ends': terminals})
                counts['flowNodes'] += len(flow.rendered_nodes)
                effect_refs.extend((flow.root['id'], flow.inherited_call, e) for e in flow.effect_references.values())
    require(set(all_calls) == set(call_links) and len(all_calls) == len(call_links), 'CALL coverage')
    check_effects(effects_seen, effect_refs, call_links)
    counts.update(behaviors=len(behaviors), httpCalls=len(calls), boundedContinuationRoots=len(roots),
                  effectReferences=len(effect_refs))
    for key, (_, _, count) in RELATION_GROUPS.items():
        counts[key] = count
    catalog = render_catalog(base, expanded)
    index = render_index(base, behavior_pages, http_pages, root_pages, relation_view, catalog, counts)
    views = [index, relation_view, catalog]
    views += [view for pages in (behavior_pages, http_pages, root_pages) for view, _ in pages]
    content = {v.path: v.bytes() for v in views}
    manifest = {
        'artifactKind': 'STAGE_6_GENERATED_VIEWS', 'schemaVersion': '1.0',
        'baseline': base.inputs, 'upstreamSha256': dict(sorted(base.hashes.items())),
        'coverage': dict(counts), 'files': {
            v.path: {'sha256': digest(content[v.path]), 'entries': v.entries,
                     'sourceRefs': sorted(v.source_refs), 'permissionRefs': sorted(v.permit_refs)}
            for v in views
        },
    }
    content[MANIFEST] = (json.dumps(manifest, indent=2, ensure_ascii=False) + '\n').encode()
    return content, manifest


def check_effects(indexes, references, calls):
    for root, inherited_call, effect in references:
        if not isinstance(effect, dict) or 'definitionRef' not in effect:
            continue  # Collection/quantifier envelope forms remain linked to their DSL declaration.
        did = effect['definitionRef']
        effect_id = effect['effectId']
        if 'callId' in effect:
            call = calls[root + '#' + effect['callId']][0]
            require(call['definitionId'] == did, (root, effect))
        else:
            require(did == root, (root, effect, inherited_call))
        _, loops, _ = indexes[did][effect_id]
        require([s['loopId'] for s in effect['iterations']] == list(loops), (root, effect, loops))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=GT / 'views')
    args = parser.parse_args()
    content, manifest = generate()
    target = args.output_dir.resolve()
    target.mkdir(parents=True, exist_ok=True)
    require({p.name for p in target.iterdir()} <= content.keys(),
            'output directory contains files outside the Stage 6 manifest')
    for name, data in content.items():
        (target / name).write_bytes(data)
    print(json.dumps(manifest['coverage'], indent=2))


if __name__ == '__main__':
    main()
