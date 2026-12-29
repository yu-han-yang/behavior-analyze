#!/usr/bin/env python3
"""Read-only proposal for inspected doTask input/deadline fields, not completion."""
import difflib
from pathlib import Path
import re
import yaml

GT = Path(__file__).resolve().parents[1]
path = GT / 'endpoint-facts/continuations/task.henlegg-behandling.yaml'
old = path.read_text()
lines = old.splitlines(keepends=True)
root = yaml.compose(old, Loader=yaml.CSafeLoader)
steps = {}


def walk(node):
    if isinstance(node, yaml.MappingNode):
        fields = {k.value: (k, v) for k, v in node.value}
        if 'kind' in fields and 'id' in fields:
            steps[fields['id'][1].value] = node
        for key, value in node.value:
            if key.value not in ('evidence', 'handlerEvidence', 'effectDisposition', 'failures'):
                walk(value)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            walk(item)


walk(root)
changes = []


class NoAlias(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


def change(step_id, key, value):
    node = steps[step_id]
    pairs = node.value
    matches = [i for i, (k, _) in enumerate(pairs) if k.value == key]
    if matches:
        i = matches[0]
        a = pairs[i][0].start_mark.line
        z = pairs[i + 1][0].start_mark.line if i + 1 < len(pairs) else node.end_mark.line
    else:
        a = z = node.end_mark.line
    previous = ''.join(lines[a:z])
    if re.search(r'&[A-Za-z0-9_]+', previous):
        raise ValueError('Field declares shared anchor; preserve before editing: ' + step_id + '.' + key)
    text = yaml.dump({key: value}, Dumper=NoAlias, sort_keys=False, allow_unicode=True, width=120)
    text = ''.join(' ' * node.start_mark.column + row + '\n' for row in text.rstrip('\n').splitlines())
    changes.append((a, z, text))


def ref(value):
    return {'ref': value}


change('decode', 'with', {'task': ref('$continuation.inputs.task')})
change('decode', 'result', {'payload': {'type': 'HenleggBehandlingTaskDTO', 'availableWhen': 'Task payload JSON decoded normally'}})
change('lookup', 'with', {'behandlingId': ref('$steps.decode.result.payload.behandlingId')})
change('treatmentCreated', 'with', {'behandling': ref('$steps.lookup.result.behandling')})
change('treatmentCreated', 'result', {'treatment': {'type': 'Behandling', 'from': ref('$steps.lookup.result.behandling')}})
change('alreadyClosed', 'condition', {'eq': [ref('$steps.lookup.result.behandling.status'), {'literal': 'AVSLUTTET'}]})
change('deadlineEnabled', 'condition', {'ne': [ref('$steps.decode.result.payload.validerOppgavefristErEtterDato'), {'literal': None}]})
change('unfinishedTask', 'with', {'oppgavetype': {'literal': 'BehandleSak'}, 'behandling': ref('$steps.lookup.result.behandling')})
change('unfinishedTask', 'result', {'tasks': {'type': 'List<DbOppgave>', 'semantics': 'Repository erFerdigstilt=false plus exact type/parent; no distinct or first selection'}})
change('badTaskCardinality', 'condition', {'predicate': 'tasks.singleOrNull()==null: zero or more than one source row', 'args': [ref('$steps.unfinishedTask.result.tasks')]})
change('remoteTask', 'with', {'gsakId': {'transform': 'SingleTaskGsakIdToLong', 'args': [ref('$steps.unfinishedTask.result.tasks')], 'semantics': 'Exactly-one guard dominates; gsakId.toLong can fail before GET'}})
change('remoteTask', 'result', {'oppgave': {'type': 'Oppgave', 'availableWhen': 'ID conversion, remote GET and getDataOrThrow completed'}})
change('missingDeadline', 'condition', {'eq': [ref('$steps.remoteTask.result.oppgave.fristFerdigstillelse'), {'literal': None}]})
change('parseDeadline', 'with', {'frist': ref('$steps.remoteTask.result.oppgave.fristFerdigstillelse')})
change('parseDeadline', 'result', {'deadline': {'type': 'LocalDate', 'availableWhen': 'Non-null remote deadline and LocalDate.parse completed'}})
change('notAfter', 'condition', {'predicate': 'Parsed deadline is not strictly after validation date (equal or earlier)',
                               'args': [ref('$steps.parseDeadline.result.deadline'), ref('$steps.decode.result.payload.validerOppgavefristErEtterDato')]})
new_lines = list(lines)
for a, z, replacement in sorted(changes, reverse=True):
    new_lines[a:z] = [replacement]
new = ''.join(new_lines)
yaml.load(new, Loader=yaml.CSafeLoader)
diff = list(difflib.unified_diff(old.splitlines(), new.splitlines(), n=25, lineterm=''))[2:]
print('*** Begin Patch\n*** Update File: ' + str(path))
print('\n'.join('@@' if row.startswith('@@') else row for row in diff))
print('*** End Patch')
