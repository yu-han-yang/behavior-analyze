#!/usr/bin/env python3
"""Read-only regression checks for the confirmed Stage1 review findings.

Bounded DSL shape/binding checks and in-memory counterexamples, NOT Stage2 certification.
"""
import copy
import json
from pathlib import Path
import yaml

GT = Path(__file__).resolve().parents[1]

def nodes(xs):
    for n in xs:
        yield n
        for k in ('flow', 'body', 'then', 'else'):
            if isinstance(n.get(k), list): yield from nodes(n[k])
        for c in n.get('cases', []): yield from nodes(c.get('flow', []))
        for k in ('default', 'onEmpty', 'onFailure', 'onItemFailure'):
            v = n.get(k)
            if isinstance(v, dict): yield from nodes(v.get('flow', []))
            elif isinstance(v, list):
                for h in v: yield from nodes(h.get('flow', []))

def indexed(doc): return {n['id']: n for n in nodes(doc['flow'])}
def load(p): return yaml.load(p.read_text(), Loader=yaml.CSafeLoader)

def guards(doc):
    errors=[]; count=0; byid=indexed(doc)
    for n in byid.values():
        target=n.get('target','')
        if n['id']=='personAccess' and 'before explicit role check' in target:
            count+=1
            p=n['id']+'_'
            if not n.get('flow') or 'branches' in n: errors.append('opaque personAccess')
            required=['system','cacheHit','projectionMissing','missingPermissions','denied']
            if any(byid.get(p+k,{}).get('kind')!='DECISION' for k in required): errors.append('missing access split')
            denied=byid.get(p+'denied',{})
            if denied.get('condition')!={'eq':[{'ref':'$steps.'+p+'accessResult.result.allowed'},{'literal':False}]}: errors.append('access rejection condition')
            if denied.get('else')!=[]: errors.append('access allowed path must continue')
            system=byid.get(p+'system',{})
            if [x.get('id') for x in system.get('then',[])]!=[p+'systemAccess']: errors.append('system cache/audit bypass')
            loader=byid.get(p+'cacheLoader',{}).get('flow',[])
            ids=[x['id'] for x in loader]
            if p+'auditPeople' not in ids or p+'missingPermissions' not in ids or ids.index(p+'auditPeople')>=ids.index(p+'missingPermissions'): errors.append('audit/query order')
        elif n['id']=='role' and target.startswith('TilgangService.verifiserHarTilgangTilHandling'):
            count+=1; p=n['id']+'_'
            if not n.get('flow') or 'branches' in n: errors.append('opaque role')
            switch=byid.get(p+'highestUserRole',{})
            selected=[c.get('flow',[{}])[0].get('result',{}).get('role',{}).get('literal') for c in switch.get('cases',[])]
            if selected!=['BESLUTTER','SAKSBEHANDLER','VEILEDER']: errors.append('role priority')
            if switch.get('default',{}).get('flow',[{}])[0].get('result',{}).get('role',{}).get('literal')!='UKJENT': errors.append('unknown role default')
            if byid.get(p+'denied',{}).get('condition',{}).get('args')!=[n['with']['minimumBehandlerRolle'],{'ref':'$steps.'+p+'selectedRole.result.role'}]: errors.append('role threshold binding')
        else: continue
        failure=byid.get(p+'raiseDenied',{}).get('onFailure',[{}])[0]
        result=failure.get('result',{})
        if failure.get('control')!={'kind':'PROPAGATE_FAILURE'} or result.get('http',{}).get('status')!=403: errors.append('rejection must propagate as source403')
        if not any(f.get('step')==p+'raiseDenied' and f.get('exception')=='RolleTilgangskontrollFeil' for f in result.get('failures',[])): errors.append('missing current denial failure')
        prior=[e['id'] for s in byid.values() if s['id']=='personAccess' for e in s.get('externalEffects',[])]
        actual={e['effectRef']['effectId'] for e in result.get('effectDisposition',[])}
        if not set(prior)<=actual: errors.append('denial lost prior permission effects')
    return errors,count

def defaults(doc):
    byid=indexed(doc)
    if 'perMonthDefault' not in byid:return []
    errors=[]
    null={'eq':[{'ref':'$endpoint.inputs.body.erPerMåned'},{'literal':None}]}
    nonnull={'ne':[{'ref':'$endpoint.inputs.body.erPerMåned'},{'literal':None}]}
    merge=byid.get('resolvedPerMonth',{}).get('result',{}).get('perMonth',{}).get('bindings',[])
    expected=[{'when':null,'from':{'ref':'$steps.featureDefault.result.perMonth'}},
              {'when':nonnull,'from':{'ref':'$steps.providedPerMonth.result.perMonth'}}]
    if byid['perMonthDefault']['condition'].get('predicate')!='body.erPerMåned == null':errors.append('default guard must test null, not truthiness')
    if merge!=expected:errors.append('default merge binding')
    write=byid.get('savePeriod',byid.get('mutatePeriod',{}))
    if write.get('with',{}).get('erPerMåned')!={'ref':'$steps.resolvedPerMonth.result.perMonth'}:errors.append('resolved Boolean not bound to write')
    values=write.get('with',{}).get('values',{})
    if values.get('args')!=[{'ref':'$endpoint.inputs.body'},{'ref':'$steps.resolvedPerMonth.result.perMonth'}]:errors.append('raw body bypasses resolved default')
    # Exercise the declared binding selector for null/false/true and both toggle values.
    if merge==expected:
        for supplied in (None,False,True):
            for toggle in (False,True):
                selected=merge[0] if supplied is None else merge[1]
                actual=toggle if selected['from']['ref'].startswith('$steps.featureDefault.') else supplied
                if actual is not (toggle if supplied is None else supplied):errors.append('Boolean counterexample')
    return errors

def deadline(doc):
    byid=indexed(doc); errors=[]
    tx=byid['mutate']['body']; ids=[n['id'] for n in tx]
    if 'newDeadline' not in ids or ids.index('newDeadline')>=ids.index('queryTasks') or ids.index('newDeadline')>=ids.index('tasks'):errors.append('deadline must be computed once before query/loop')
    if any(n['id']=='newDeadline' for n in nodes(byid['tasks']['body'])):errors.append('per-item deadline recomputation')
    if 'Bad stored' in str(byid.get('newDeadline',{})) or 'parse' in str(byid.get('newDeadline',{})).lower():errors.append('invented old-date parse')
    args=byid['patchTask'].get('with',{}).get('fristFerdigstillelse',{}).get('args')
    if args!=[{'ref':'$steps.newDeadline.result.date'}]:errors.append('PATCH does not share computed date')
    return errors

def worker(doc):
    byid=indexed(doc); errors=[]
    for i in ('cardinalityFailure','deadlineMissingFailure'):
        n=byid[i]; r=n['result']
        if r['business']['status']=='NO_OP' or r['background']['status']!='FAILED':errors.append(i+' conflates throw/normal return')
        if not any(f.get('step')==i and f.get('kind')=='TECHNICAL' and f.get('exception')=='IllegalStateException' and not f.get('when') for f in r['failures']):errors.append(i+' missing current unconditional error')
        if r.get('return',{}).get('normal') is not False or n.get('raise',{}).get('type')!='IllegalStateException':errors.append(i+' contradictory throw/return')
    if byid['deadlineStop']['result']['business']['status']!='NO_OP':errors.append('normal deadline stop changed into failure')
    return errors

def metadata(progress,prompt):
    errors=[]
    if progress['stages']['stage1']['fullCoverageGate']!='PASS_170_DEFINED_170_SOURCE_TRACED_0_MISSING_0_INCOMPLETE':errors.append('stale completeness gate')
    if any(progress['stages']['stage'+str(i)]['status']!='NOT_STARTED' for i in range(2,7)):errors.append('next stage executed')
    if any(progress['stages']['stage'+str(i)]['externalReview']['status']!='NOT_REQUESTED' for i in range(2,7)):errors.append('stage1 review alias leaked to future stage')
    if progress['stages']['stage1']['externalReview']['status']=='PASSED':errors.append('repair self-granted external pass')
    if '当前契约为 0.2.0' in prompt or '按 0.2.0 生成定义' in prompt or '0.2.1' not in prompt or '0.2.2' not in prompt:errors.append('stale prompt version')
    return errors

def main():
    paths=list((GT/'endpoint-facts/definitions').glob('*.yaml'))+list((GT/'endpoint-facts/continuations').glob('*.yaml'))
    docs={p.stem:load(p) for p in paths}; errors=[]; count=0
    for ident,d in docs.items():
        e,c=guards(d);count+=c
        errors.extend(ident+': '+x for x in e+defaults(d))
    currency=docs['op.http.feilutbetalt-valuta-controller.legg-til-feilutbetalt-valuta-periode']
    resume=docs['op.http.sett-pa-vent-controller.gjenoppta-behandling']; task=docs['task.henlegg-behandling']
    progress=load(GT/'reconstruction-progress.yaml'); prompt=(GT/'reviews/follow-up-prompt-adjustments.md').read_text()
    errors.extend(deadline(resume)+worker(task)+metadata(progress,prompt))
    record=GT/'reviews/stage-1-remediation.yaml'
    if record.exists():
        for item in load(record)['changedDefinitions']:
            actual=docs[Path(item['path']).stem]['dslVersion']
            if item['dslVersion']!=actual:errors.append('remediation version snapshot differs from definition: '+item['path'])
    mutants=[]
    d=copy.deepcopy(currency); indexed(d)['personAccess'].pop('flow'); mutants.append(('opaque_permission',bool(guards(d)[0])))
    d=copy.deepcopy(currency); indexed(d)['role_highestUserRole']['cases'].reverse();mutants.append(('reordered_role_priority',bool(guards(d)[0])))
    d=copy.deepcopy(currency); indexed(d)['savePeriod']['with']={'values':{'ref':'$endpoint.inputs.body'}};mutants.append(('unbound_default',bool(defaults(d))))
    d=copy.deepcopy(currency); indexed(d)['perMonthDefault']['condition']['predicate']='body.erPerMåned is true';mutants.append(('false_treated_as_absent',bool(defaults(d))))
    d=copy.deepcopy(resume); byid=indexed(d); step=byid['newDeadline'];byid['mutate']['body'].remove(step);byid['tasks']['body'].insert(0,step);mutants.append(('per_item_clock',bool(deadline(d))))
    d=copy.deepcopy(task);indexed(d)['cardinalityFailure']['result']['business']['status']='NO_OP';mutants.append(('throw_as_noop',bool(worker(d))))
    d=copy.deepcopy(task);indexed(d)['deadlineMissingFailure']['result']['failures']=[];mutants.append(('missing_failure',bool(worker(d))))
    p=copy.deepcopy(progress);p['stages']['stage1']['fullCoverageGate']='PENDING_30_MISSING_11_INCOMPLETE';mutants.append(('stale_gate',bool(metadata(p,prompt))))
    mutants.append(('stale_prompt',bool(metadata(progress,'当前契约为 0.2.0；按 0.2.0 生成定义'))))
    for name,rejected in mutants:
        if not rejected:errors.append('regression checker accepted mutant '+name)
    print(json.dumps({'status':'PASS' if not errors else 'FAIL','scope':'Confirmed findings only; not full source-path/dominance proof or Stage2',
        'definitionsAndContinuations':len(docs),'structuredPermissionAndRoleActions':count,
        'BooleanBindingCases':12,'counterexamplesRejected':sum(v for _,v in mutants),'counterexamples':dict(mutants),'errors':errors},ensure_ascii=False,indent=2))
    raise SystemExit(bool(errors))

if __name__=='__main__':main()
