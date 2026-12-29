#!/usr/bin/env python3
"""Read-only, source-specific remediation planner; stdout contains apply_patch input.

Never writes files. Existing YAML outside selected fields (including anchors) stays intact.
Execution/recording is owned by the caller. Not a source-to-Behavior generator.
"""
import argparse
import copy
import difflib
import json
from pathlib import Path
import re
import yaml

GT = Path(__file__).resolve().parents[1]
SRC = 'src/main/kotlin/no/nav/familie/ba/sak/'

class Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True

def ev(path, handler, start, end):
    return [{'path': SRC + path, 'handler': handler, 'lines': {'start': start, 'end': end}}]

ACCESS = ev('sikkerhet/TilgangService.kt', 'validerTilgangTilBehandling / harSaksbehandlerTilgang', 64, 85) + ev('sikkerhet/TilgangService.kt', 'harSaksbehandlerTilgang', 141, 148)
ROLE = ev('sikkerhet/TilgangService.kt', 'verifiserHarTilgangTilHandling', 33, 42)
CTX = ev('sikkerhet/SikkerhetContext.kt', 'hentHøyesteRolletilgangForInnloggetBruker / hentGrupper', 71, 91)
IDENT = ev('kjerne/personident/PersonidentService.kt', 'hentOgLagreAktør / opprettPersonIdent', 88, 195)
LINKS = ev('kjerne/beregning/domene/AndelerTilkjentYtelseOgEndreteUtbetalingerService.kt', 'finnEndreteUtbetalingerMedAndelerTilkjentYtelse', 27, 52)
CATCH = ev('kjerne/beregning/domene/AndelerTilkjentYtelseOgEndreteUtbetalingerService.kt', 'utenAndelerVedValideringsfeil', 161, 169)

def ref(s): return {'ref': s}
def lit(s): return {'literal': s}
def pred(s, args, evidence): return {'predicate': s, 'args': args, 'evidence': evidence}
def action(i, target, evidence, inputs=None, result=None, kind='COMPUTE'):
    x = {'id': i, 'kind': 'ACTION', 'action': kind, 'target': target, 'with': inputs or {}, 'evidence': evidence}
    if result is not None: x['result'] = result
    return x
def decision(i, condition, yes, no):
    return {'id': i, 'kind': 'DECISION', 'condition': condition, 'then': yes, 'else': no,
            'merge': 'Normal selected branch returns to next sibling; propagated exception skips remaining siblings.'}
def loop(i, over, item, body, evidence):
    return {'id': i, 'kind': 'LOOP', 'over': over, 'item': item, 'index': 'index', 'mode': 'SEQUENTIAL', 'body': body,
            'onEmpty': {'flow': [], 'meaning': 'No items; continue without executing body.'},
            'exit': {'normal': 'Collection exhausted; continue to next sibling.', 'early': 'No implicit retry.'},
            'onItemFailure': {'handling': 'PROPAGATE', 'remaining': 'Not processed', 'completed': 'Earlier observed effects retained subject to actual transaction; no remote compensation.'},
            'evidence': evidence}

def pairs(node):
    return {k.value: v for k, v in node.value} if isinstance(node, yaml.MappingNode) else {}

def key_column(node, name='id'):
    return next(k.start_mark.column for k, _ in node.value if k.value == name)

def flow_nodes(seq):
    if not isinstance(seq, yaml.SequenceNode): return
    for n in seq.value:
        yield n
        m = pairs(n)
        for k in ('flow', 'body', 'then', 'else'):
            yield from flow_nodes(m.get(k))
        for c in getattr(m.get('cases'), 'value', []):
            yield from flow_nodes(pairs(c).get('flow'))
        for k in ('default', 'onEmpty', 'onFailure', 'onItemFailure'):
            v = m.get(k)
            if isinstance(v, yaml.MappingNode): yield from flow_nodes(pairs(v).get('flow'))
            elif isinstance(v, yaml.SequenceNode):
                for h in v.value: yield from flow_nodes(pairs(h).get('flow'))

VALUES = {}

def data_flow(xs):
    for n in xs:
        yield n
        for k in ('flow', 'body', 'then', 'else'):
            if isinstance(n.get(k), list): yield from data_flow(n[k])
        for c in n.get('cases', []): yield from data_flow(c.get('flow', []))
        for k in ('default', 'onEmpty', 'onFailure', 'onItemFailure'):
            v=n.get(k)
            if isinstance(v,dict): yield from data_flow(v.get('flow',[]))
            elif isinstance(v,list):
                for h in v: yield from data_flow(h.get('flow',[]))

def value(n):
    ident = pairs(n).get('id')
    if isinstance(ident, yaml.ScalarNode) and ident.value in VALUES:
        return VALUES[ident.value]
    # Isolated nodes can refer to earlier anchors; serialize the composed graph first.
    return yaml.load(yaml.serialize(n, Dumper=yaml.CSafeDumper), Loader=yaml.CSafeLoader)

class Editor:
    def __init__(self, text):
        self.text = text
        self.lines = text.splitlines(keepends=True)
        self.offsets = [0]
        for line in self.lines: self.offsets.append(self.offsets[-1] + len(line))
        self.edits = []
    def fields(self, node, key, replacement):
        entries = node.value
        pos = next(i for i, (k, _) in enumerate(entries) if k.value == key)
        k, v = entries[pos]
        start = self.offsets[k.start_mark.line]
        if pos + 1 < len(entries): end = self.offsets[entries[pos+1][0].start_mark.line]
        elif isinstance(v, yaml.ScalarNode): end = self.offsets[v.end_mark.line + 1]
        else: end = self.offsets[v.end_mark.line]
        indent = k.start_mark.column
        rendered = yaml.dump(replacement, Dumper=Dumper, allow_unicode=True, sort_keys=False, width=110)
        rendered = ''.join(' ' * indent + s + '\n' for s in rendered.rstrip('\n').splitlines()) if replacement else ''
        self.edits.append((start, end, rendered))
    def insert(self, index, replacement): self.edits.append((index, index, replacement))
    def render(self):
        out = self.text
        for a, b, s in sorted(self.edits, reverse=True): out = out[:a] + s + out[b:]
        return out

def prior_effects(nodes, current):
    out = []
    for n in nodes:
        data = value(n)
        for family in ('localEffects', 'externalEffects', 'asyncEffects'):
            for e in data.get(family, []): out.append((family, data['id'], e))
        if n is current: break
    return out

def failed_result(doc, step, exception, evidence, effects, business=False):
    dispositions = []
    for family, producer, e in effects:
        # These new guards are outside newly introduced pure/audit loops. Existing source-loop
        # selectors are preserved; no completed/future execution is fabricated.
        selector = {'definitionRef': doc['id'], 'effectId': e['id'], 'iterations': copy.deepcopy(e.get('iterations', []))}
        if selector['iterations']:
            # Original endpoint loop references are current dynamic ancestors at this failure.
            pass
        for state, condition in [('NOT_EXECUTED', 'effect-producing operation was not reached'),
                                 ('UNKNOWN', 'operation was reached but actual persistence or remote acknowledgement is unconfirmed')]:
            dispositions.append({'effectRef': copy.deepcopy(selector), 'state': state,
                'when': pred(producer + ': original producing condition applies; ' + condition, [], e['evidence']),
                'reason': 'Current failure does not erase earlier effects or imply rollback/compensation.', 'evidence': e['evidence']})
        if family == 'externalEffects':
            dispositions.append({'effectRef': copy.deepcopy(selector), 'state': 'RETAINED',
                'when': pred(producer + ': described remote operation was acknowledged by the actual source client', [], e['evidence']),
                'reason': 'Local failure does not undo acknowledged remote effects.', 'evidence': e['evidence']})
    endpoint = doc['kind'] == 'Endpoint'
    return {'http': {'status': 403 if endpoint and business else ('UNKNOWN' if endpoint else 'NOT_APPLICABLE'),
                     'bodyPresent': True if endpoint and business else ('UNKNOWN' if endpoint else 'NOT_APPLICABLE')},
            'business': {'status': 'BUSINESS_FAILURE' if business else 'NOT_EVALUATED', 'code': None,
                         'meaning': 'Source exception aborts this synchronous execution; no normal no-op return.'},
            'background': {'status': 'NOT_APPLICABLE' if endpoint else 'FAILED', 'continuationRefs': []},
            'failures': [{'kind': 'BUSINESS' if business else 'TECHNICAL', 'reason': exception,
                          'step': step, 'exception': exception, 'propagation': 'PROPAGATE through actual enclosing catches/transactions; preserve earlier failures and effects.', 'evidence': evidence}],
            'effectDisposition': dispositions}

def throw_step(doc, i, exception, evidence, effects, business=False):
    x = action(i, 'throw ' + exception + '; remaining synchronous steps are not executed', evidence)
    x['onFailure'] = [{'when': pred('This source throw is reached', [], evidence), 'handling': 'PROPAGATE',
                      'handlerEvidence': [], 'result': failed_result(doc, i, exception, evidence, effects, business),
                      'control': {'kind': 'PROPAGATE_FAILURE'}}]
    return x

def role_flow(doc, n, effects):
    p = n['id'] + '_'
    roles = [action(p+'systemRole', 'Use BehandlerRolle.SYSTEM', CTX, result={'role': lit('SYSTEM')})]
    cases = []
    for role in ('BESLUTTER', 'SAKSBEHANDLER', 'VEILEDER'):
        cases.append({'when': pred('groups contains configured ' + role + '_ROLLE', [ref('$steps.'+p+'groups.result.groups')], CTX),
                      'flow': [action(p+role, 'Select highest matching source role', CTX, result={'role': lit(role)})]})
    choose = {'id': p+'highestUserRole', 'kind': 'SWITCH', 'select': ref('$steps.'+p+'groups.result.groups'),
              'cases': cases, 'default': {'flow': [action(p+'unknownRole', 'No configured group matched', CTX, result={'role': lit('UKJENT')})]}, 'evidence': CTX}
    bind = action(p+'selectedRole', 'Merge the selected system/user role only; do not evaluate unselected branch values', CTX,
                  result={'role': {'type': 'BehandlerRolle', 'bindings': [
                      {'when': pred('system branch was selected', [], CTX), 'from': ref('$steps.'+p+'systemRole.result.role')},
                      *[{'when': pred('highestUserRole selected '+r, [], CTX), 'from': ref('$steps.'+p+r+'.result.role')} for r in ('BESLUTTER','SAKSBEHANDLER','VEILEDER')],
                      {'when': pred('highestUserRole default selected', [], CTX), 'from': ref('$steps.'+p+'unknownRole.result.role')} ]}})
    return [decision(p+'system', pred('SikkerhetContext.erSystemKontekst()', [], CTX), roles,
                     [action(p+'groups', 'SikkerhetContext.hentGrupper(); missing/failure -> emptyList', CTX, result={'groups': {'type': 'List<String>'}}), choose]), bind,
            decision(p+'denied', pred('minimumBehandlerRolle.nivå > selectedRole.nivå', [n['with']['minimumBehandlerRolle'], ref('$steps.'+p+'selectedRole.result.role')], ROLE),
                     [throw_step(doc, p+'raiseDenied', 'RolleTilgangskontrollFeil', ROLE, effects, True)], [])]

def access_flow(doc, n, effects):
    p=n['id']+'_'
    def sr(x, field): return ref('$steps.'+p+x+'.result.'+field)
    cacheev=ev('config/CacheConfig.kt', 'hentCacheForSaksbehandler', 70, 96)
    perdev=ev('integrasjoner/familieintegrasjoner/FamilieIntegrasjonerTilgangskontrollService.kt', 'sjekkTilgangTilPersoner', 37, 41)
    queryev=ev('integrasjoner/familieintegrasjoner/FamilieIntegrasjonerTilgangskontrollClient.kt', 'sjekkTilgangTilPersoner', 24, 46)
    source=ev('kjerne/grunnlag/personopplysninger/PersongrunnlagService.kt', 'hentSøkerOgBarnPåBehandling', 77, 79)
    fallback=ev('kjerne/behandling/BehandlingHentOgPersisterService.kt','hent',39,42)
    identity=ev('kjerne/personident/Aktør.kt','aktivFødselsnummer',62,64)
    audit=ev('sikkerhet/AuditLogger.kt','log',34,61)
    loader=[action(p+'projection','Query active applicant/children projection; empty projection returns null',source,n['with'],{'people':{'type':'List<Person>?'}},'READ'),
            decision(p+'projectionMissing',{'eq':[sr('projection','people'),lit(None)]},
              [action(p+'fallback','Fetch treatment or throw Feil; select its fagsak actor active identity',fallback+identity,{'behandlingId':n['with']['behandlingId']},{'idents':{'type':'List<String>','semantics':'one fallback active FNR'}},'READ')],
              [action(p+'projectedIdents','Map every projected actor through aktivFødselsnummer().single; zero/multiple active identities throw',identity,{'people':sr('projection','people')},{'idents':{'type':'List<String>'}})]),
            action(p+'idents','Merge only selected projection/fallback identities',ACCESS,result={'idents':{'type':'List<String>','bindings':[
                {'when':{'eq':[sr('projection','people'),lit(None)]},'from':sr('fallback','idents')},
                {'when':{'ne':[sr('projection','people'),lit(None)]},'from':sr('projectedIdents','idents')}]}}),
            loop(p+'auditPeople',sr('idents','idents'),'ident',[
                action(p+'audit','AuditLogger.log before permission query; HTTP context/callId errors propagate',audit,{'ident':ref('$loop.'+p+'auditPeople.item'),'event':n['with']['event']},kind='SYNC_CALL')],audit),
            action(p+'personCache','Get person permission cache; distinct idents in encounter order; load only misses per principal',cacheev+perdev,{'idents':sr('idents','idents')},{'missing':{'type':'List<String>'},'cached':{'type':'Map<String,Tilgang>'}},'READ'),
            decision(p+'missingPermissions',pred('missing is nonempty',[sr('personCache','missing')],cacheev),
                [action(p+'remotePermissions','POST tilgang/v2/personer Nav-Tema BAR; associateBy personIdent; exceptions propagate, no local retry',queryev,{'personIdenter':sr('personCache','missing')},{'loaded':{'type':'Map<String,Tilgang>'}},'SYNC_CALL')],
                [action(p+'emptyPermissions','No remote request; loaded map is empty',cacheev,result={'loaded':lit({})})]),
            action(p+'mergePermissions','Cache loaded values in encounter order, then cached + loaded; do not require response cardinality',cacheev,result={'permissions':{'type':'Map<String,Tilgang>','bindings':[
                {'when':pred('missing nonempty',[sr('personCache','missing')],cacheev),'from':sr('remotePermissions','loaded'),'combineWith':sr('personCache','cached')},
                {'when':pred('missing empty',[sr('personCache','missing')],cacheev),'from':sr('emptyPermissions','loaded'),'combineWith':sr('personCache','cached')}]}}),
            action(p+'loadedAccess','permissions.values.all(harTilgang), left-to-right short circuit; empty map true; cache loader returns Boolean',ACCESS,{'permissions':sr('mergePermissions','permissions')},{'allowed':{'type':'Boolean'}})]
    miss=action(p+'cacheLoader','Treatment cache value loader; runs only on miss',ACCESS,n['with'],
                {'allowed':{'type':'Boolean','normalFrom':sr('loadedAccess','allowed')}})
    miss['flow']=loader
    nonsystem=[action(p+'cache','Get validerTilgangTilBehandling cache or error; key Pair(behandlingId,principal); cache hit/loader behavior runtime bounded',ACCESS,n['with'],{'present':{'type':'Boolean'},'value':{'type':'Boolean?'}},'READ'),
        decision(p+'cacheHit',pred('treatment cache supplies cached Boolean (false is a hit)',[sr('cache','present')],ACCESS),
                 [action(p+'cachedAccess','Reuse cached Boolean; skip loader/audit/person permission requests',ACCESS,{'value':sr('cache','value')},{'allowed':{'type':'Boolean','from':sr('cache','value')}})], [miss]),
        action(p+'cacheResult','Merge hit/loader return; a null returned cache value raises IllegalStateException, not denied=false',ACCESS,result={'allowed':{'type':'Boolean','bindings':[
            {'when':pred('cache hit',[sr('cache','present')],ACCESS),'from':sr('cachedAccess','allowed')},
            {'when':pred('cache miss',[sr('cache','present')],ACCESS),'from':sr('cacheLoader','allowed')}]}})]
    return [decision(p+'system',pred('SikkerhetContext.erSystemKontekst()',[],ACCESS),
             [action(p+'systemAccess','Return true from access helper; skip all caches, loader and audit',ACCESS,result={'allowed':lit(True)})], nonsystem),
            action(p+'accessResult','Merge selected helper Boolean; normal source return only',ACCESS,result={'allowed':{'type':'Boolean','bindings':[
                {'when':pred('system context',[],ACCESS),'from':sr('systemAccess','allowed')},
                {'when':pred('non-system context',[],ACCESS),'from':sr('cacheResult','allowed')}]}}),
            decision(p+'denied',{'eq':[sr('accessResult','allowed'),lit(False)]},
              [throw_step(doc,p+'raiseDenied','RolleTilgangskontrollFeil',ACCESS,effects,True)],[])]

def binding_repair(editor, nodes):
    lookup={value(n).get('id'):n for n in nodes}
    if 'perMonthDefault' not in lookup or 'resolvedPerMonth' in lookup: return False
    n=lookup['perMonthDefault']; m=pairs(n); d=value(n)
    evidence=d['condition']['evidence']
    for child in [lookup['featureDefault'],lookup['providedPerMonth']]:
        if 'result' in pairs(child):
            editor.fields(child,'result',{'result':{'perMonth':{'type':'Boolean','semantics':'Actual source toggle return; provider/runtime value stays UNKNOWN'}}})
        else:
            end=editor.offsets[child.end_mark.line]
            col=key_column(child)
            editor.insert(end,' '*col+'result:\n'+' '*(col+2)+'perMonth:\n'+' '*(col+4)+'type: Boolean\n'+' '*(col+4)+'from: {ref: $endpoint.inputs.body.erPerMåned}\n')
    merge=action('resolvedPerMonth','Select explicit non-null input (including false), otherwise the actual feature result; do not reevaluate toggle',evidence,
       result={'perMonth':{'type':'Boolean','bindings':[
           {'when':{'eq':[ref('$endpoint.inputs.body.erPerMåned'),lit(None)]},'from':ref('$steps.featureDefault.result.perMonth')},
           {'when':{'ne':[ref('$endpoint.inputs.body.erPerMåned'),lit(None)]},'from':ref('$steps.providedPerMonth.result.perMonth')}]}})
    target=lookup.get('savePeriod') or lookup.get('mutatePeriod')
    if target is None:
        target=next(x for x in nodes if value(x).get('action')=='WRITE' and any('period' in str(e.get('id','')).lower() for e in value(x).get('localEffects',[])))
    indent=key_column(target)
    rendered=yaml.dump([merge],Dumper=Dumper,allow_unicode=True,sort_keys=False,width=110)
    # List item's '-' is two columns before its mapping key.
    editor.insert(editor.offsets[target.start_mark.line],''.join(' '*(indent-2)+s+'\n' for s in rendered.rstrip().splitlines()))
    current=value(target).get('with',{})
    current['erPerMåned']=ref('$steps.resolvedPerMonth.result.perMonth')
    if 'values' in current:
        current['values']={'transform':'Copy_request_period_fields_overriding_erPerManed','args':[ref('$endpoint.inputs.body'),ref('$steps.resolvedPerMonth.result.perMonth')],
                           'semantics':'Copy fom,tom,feilutbetaltBeløp; replace erPerMåned with resolved Boolean; body id remains ignored.', 'evidence':evidence}
    editor.fields(target,'with',{'with':current})
    return True

def plan(path):
    text=path.read_text(); root=yaml.compose(text,Loader=yaml.CSafeLoader); doc=yaml.load(text,Loader=yaml.CSafeLoader)
    VALUES.clear(); VALUES.update({n['id']:n for n in data_flow(doc.get('flow',[]))})
    nodes=list(flow_nodes(pairs(root).get('flow'))); ed=Editor(text); fixes=[]; compound=False
    for node in nodes:
        n=value(node)
        if n.get('kind')!='ACTION' or 'branches' not in n or n.get('flow'):continue
        i=n['id']
        if i in ('personAccess','role'):
            effects=prior_effects(nodes,node)
            body=access_flow(doc,n,effects) if i=='personAccess' else role_flow(doc,n,effects)
            ed.fields(node,'branches',{'flow':body}); compound=True; fixes.append('structured_'+i)
        elif i=='featureDefault':
            ed.fields(node,'branches',{'configurationSelection':n['branches']}); fixes.append('provider_metadata_not_request_branch')
    if binding_repair(ed,nodes):fixes.append('resolved_per_month_bound_to_write')
    if path.name=='op.http.sett-pa-vent-controller.gjenoppta-behandling.yaml' and 'One shared date for every task' not in text:
        byid={value(n)['id']:n for n in nodes}
        deadline=byid['newDeadline']; query=byid['queryTasks']; patch=byid['patchTask']
        # Delete only the original computing ACTION, never its sibling PATCH or shared anchors.
        a=ed.offsets[deadline.start_mark.line]; b=ed.offsets[patch.start_mark.line]
        assert '&' not in text[a:b], 'Do not delete externally referenced anchors'
        ed.edits.append((a,b,''))
        evidence=ev('kjerne/behandling/settpåvent/SettPåVentService.kt','gjenopptaBehandling',111,114)
        compute=action('newDeadline','LocalDate.now().plusDays(1), evaluated once before task query and iteration',evidence,
                       result={'date':{'type':'LocalDate','semantics':'One shared date for every task; independent of stored old deadlines.'}})
        rendered=yaml.dump([compute],Dumper=Dumper,allow_unicode=True,sort_keys=False,width=110)
        indent=key_column(query)-2
        ed.insert(ed.offsets[query.start_mark.line],''.join(' '*indent+s+'\n' for s in rendered.rstrip().splitlines()))
        ed.fields(patch,'with',{'with':{'task':ref('$steps.getTask.result.remote'),'fristFerdigstillelse':{'transform':'LocalDate_toString','args':[ref('$steps.newDeadline.result.date')],'evidence':ev('integrasjoner/oppgave/OppgaveService.kt','settFristÅpneOppgaverPåBehandlingTil',296,312)}}})
        ed.fields(query,'with',{'with':{'behandlingId':ref('$endpoint.inputs.behandlingId')}})
        ed.fields(byid['getTask'],'with',{'with':{'id':{'transform':'String_toLong','args':[ref('$loop.tasks.item.gsakId')],
            'evidence':ev('integrasjoner/oppgave/OppgaveService.kt','settFristÅpneOppgaverPåBehandlingTil',296,312)}}})
        ed.fields(pairs(byid['taskGuard'])['default'],'meaning',{'meaning':'Only open task with usable id is patched; this method does not read or parse its old deadline'})
        fixes.append('shared_resume_deadline_no_old_date_parse')
    if path.name=='task.henlegg-behandling.yaml':
        for n in nodes:
            d=value(n)
            if d.get('id') not in ('cardinalityFailure','deadlineMissingFailure'):continue
            if any(f.get('step')==d['id'] and not f.get('when') for f in d['result']['failures']):continue
            r=pairs(n)['result']; v=d['result']; sid=d['id']; evidence=d['raise']['evidence']
            ed.fields(r,'business',{'business':{'status':'NOT_EVALUATED','code':None,'meaning':'Source error(...) throws IllegalStateException before dismissal; not a normal NO_OP return.'}})
            ed.fields(r,'background',{'background':{'status':'FAILED','continuationRefs':[],'meaning':'This doTask invocation throws. Engine persistence, retry and ultimate task outcome remain UNKNOWN.'}})
            ed.fields(r,'failures',{'failures':[{'kind':'TECHNICAL','reason':v['business']['meaning'],'step':sid,'exception':'IllegalStateException',
                'propagation':'Uncaught source error(...) exits doTask; actual engine handling/retry UNKNOWN.','evidence':evidence}]})
            ed.fields(r,'return',{'return':{'normal':False,'meaning':'No normal return or Resultat metadata assignment at this throw.'}})
            fixes.append('explicit_task_failure_'+sid)
    if compound and doc['dslVersion']=='0.2.0': ed.fields(root,'dslVersion',{'dslVersion':'0.2.1'})
    new=ed.render()
    if new!=text:
        loaded=yaml.load(new,Loader=yaml.CSafeLoader)
        assert loaded['id']==doc['id']
    return text,new,fixes

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--list',action='store_true'); ap.add_argument('--patch'); args=ap.parse_args()
    if args.list:
        out=[]
        for p in sorted((GT/'endpoint-facts/definitions').glob('*.yaml'))+sorted((GT/'endpoint-facts/continuations').glob('*.yaml')):
            # Keep the initial full scan cheap; other nodes are inspected during source-specific planning.
            if not any(s in p.read_text() for s in ('  branches:', 'id: perMonthDefault','id: newDeadline','id: cardinalityFailure')):continue
            old,new,fixes=plan(p)
            if new!=old:out.append({'path':str(p),'fixes':fixes})
        print(json.dumps(out,ensure_ascii=False));return
    p=Path(args.patch).resolve(); assert p.is_relative_to(GT/'endpoint-facts')
    old,new,fixes=plan(p)
    diff=list(difflib.unified_diff(old.splitlines(),new.splitlines(),n=3,lineterm=''))[2:]
    body='\n'.join('@@' if s.startswith('@@ ') else s for s in diff)
    print(json.dumps({'patch':'*** Begin Patch\n*** Update File: '+str(p)+'\n'+body+'\n*** End Patch','fixes':fixes},ensure_ascii=False))

if __name__=='__main__':main()
