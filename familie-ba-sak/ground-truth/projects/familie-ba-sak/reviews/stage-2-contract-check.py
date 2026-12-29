#!/usr/bin/env python3
"""Stage-2 compatibility copy of the preserved Stage-1 bounded checks.

Only additive version gates change: ACTION.flow accepts 0.2.1 through 0.2.7, effect
quantification accepts 0.2.2 through 0.2.7, 0.2.5 adds pure FIXPOINT/DECISION.result,
0.2.6 adds branch-scoped SWITCH.result, and 0.2.7 adds opt-in parallel exit snapshots.
New 0.2.3 semantics require the separate
stage-2-failure-collection-check.py. Historical checker remains unchanged.
"""
import collections, json, re
from pathlib import Path
import yaml
def fast_load(value):
    return yaml.load(value, Loader=yaml.CSafeLoader)
import importlib.util
GT = Path(__file__).resolve().parents[1]
PROJECT = GT.parents[2]
spec = importlib.util.spec_from_file_location("base_check", GT/"reviews/stage-1-check.py")
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
gate_spec = importlib.util.spec_from_file_location("parallel_gate", GT/"reviews/stage-2-check.py")
gate = importlib.util.module_from_spec(gate_spec); gate_spec.loader.exec_module(gate)
errors=[]; warnings=[]; counts={}
def walk(x, seen=None):
    """Visit shared content once; executable steps keep their own traversal."""
    if not isinstance(x, (dict, list)):
        return
    if seen is None:
        seen = set()
    if id(x) in seen:
        return
    seen.add(id(x))
    yield x
    children = x.values() if isinstance(x, dict) else x
    for child in children:
        yield from walk(child, seen)
def err(f,s): errors.append(f.name+": "+s)
def source(f,d):
    for x in walk(d):
        if not isinstance(x,dict): continue
        if isinstance(x.get("path"),str) and isinstance(x.get("lines"),dict):
            p=PROJECT/x["path"]
            if p not in counts: counts[p]=len(p.read_text().splitlines()) if p.is_file() else 0
            a=x["lines"].get("start"); b=x["lines"].get("end")
            if not(isinstance(a,int) and isinstance(b,int) and 1<=a<=b<=counts[p]):
                err(f, "evidence "+x["path"]+" "+str(a)+"-"+str(b)+" length"+str(counts[p]))
paths=list((GT/"endpoint-facts/definitions").glob("*.yaml"))+list((GT/"endpoint-facts/continuations").glob("*.yaml"))
for f in paths:
    d=fast_load(f.read_text()); source(f,d)
    for finding in gate.parallel_failure_errors(d):
        err(f, "parallel failure snapshot " + json.dumps(finding, ensure_ascii=False))
    steps=list(base.flow_steps(d.get("flow",[])))
    ids={s.get("id"):s for s in steps}
    inputs={i.get("id") for i in d.get("inputs",[])}
    for i in inputs:
        if not isinstance(i,str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_]*",i): err(f,"input id is not ASCII identifier: "+str(i))
    if not steps or not any(s.get("kind")=="END" for s in steps):err(f,"nonempty executable flow ending required")
    step_ids=[s.get("id") for s in steps]
    if None in step_ids or len(step_ids)!=len(set(step_ids)):err(f,"duplicate/missing executable step ids")
    if d.get("kind")=="Continuation":
        for k in ("dslVersion","id","purpose","source","trigger","executionBoundary","inputs","outputs","flow","continuations","review","unresolved"):
            if k not in d:err(f,"Continuation missing "+k)
        if d.get("source",{}).get("treeSha256") != base.BASE["sourceBaseline"]["treeSha256"]:err(f,"Continuation baseline mismatch")
    required={
      "ACTION":("action","target","with"),"DECISION":("condition","then","else"),
      "SWITCH":("select","cases","default"),"LOOP":("over","item","mode","body","onEmpty","exit","onItemFailure"),
      "TRANSACTION":("manager","propagation","scope","begin","commit","rollback","body"),
      "ASYNC_SCHEDULE":("continuationRef","with","mechanism","durability","schedulePoint","activation"),"END":("result",),
      "FIXPOINT":("initialState","test","condition","body","nextState","result","exit","failure")}
    if d.get("review",{}).get("extraction")=="SOURCE_TRACED":
        for x in walk(d.get("flow",[])):
            if isinstance(x,dict) and x.get("traceStatus") in ("IN_PROGRESS","PENDING"):
                err(f,"SOURCE_TRACED contains unfinished source subchain "+str(x.get("id")))
        for u in d.get("unresolved",[]):
            if str(u.get("id","")).startswith("TRACE_") and u.get("status")=="OPEN":
                err(f,"SOURCE_TRACED contains open source trace "+u["id"])
    for s in steps:
        kind=s.get("kind")
        if kind not in required:err(f,"unknown executable kind "+str(kind));continue
        for k in required[kind]:
            if k not in s:err(f,str(s.get("id"))+" "+kind+" missing "+k)
        if kind=="ACTION" and s.get("action") not in ("READ","COMPUTE","WRITE","SYNC_CALL"):
            err(f,"invalid ACTION action "+str(s.get("id")))
        if kind=="ACTION" and s.get("flow") and d.get("dslVersion") not in ("0.2.1","0.2.2","0.2.3","0.2.4","0.2.5","0.2.6","0.2.7"):
            err(f,"ACTION.flow needs0.2.1 "+s["id"])
        if kind=="SWITCH" and (not isinstance(s.get("default"),dict) or not isinstance(s.get("default",{}).get("flow"),list)):
            err(f,"SWITCH default must be {flow: [...]} "+str(s.get("id")))
        if kind=="SWITCH" and s.get("result"):
            if d.get("dslVersion") not in ("0.2.6","0.2.7"):err(f,"SWITCH.result needs0.2.6 "+s["id"])
            cases=s.get("cases",[]); default_flow=s.get("default",{}).get("flow",[])
            default_ids={x.get("id") for x in base.flow_steps(default_flow)}
            for name,spec in s["result"].items():
                if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*",str(name)) or not isinstance(spec,dict) or not all(k in spec for k in ("type","nullable","cases","default")):
                    err(f,"SWITCH.result field requires type/nullable/cases/default "+s["id"]+"."+str(name));continue
                if not isinstance(spec.get("type"),str) or type(spec.get("nullable")) is not bool:
                    err(f,"SWITCH.result type/nullable invalid "+s["id"]+"."+str(name))
                bindings=spec.get("cases")
                if not isinstance(bindings,list) or len(bindings)!=len(cases):
                    err(f,"SWITCH.result cases must correspond one-to-one "+s["id"]+"."+str(name));continue
                for index,(case,binding) in enumerate(zip(cases,bindings)):
                    if not isinstance(binding,dict) or binding.get("when")!=case.get("when") or not isinstance(binding.get("from"),dict):
                        err(f,"SWITCH.result case binding/order mismatch "+s["id"]+"."+str(name)+"["+str(index)+"]");continue
                    ref=binding["from"].get("ref",""); match=re.fullmatch(r"\$steps\.([A-Za-z][A-Za-z0-9_]*)\.result\.([A-Za-z][A-Za-z0-9_]*)",ref) if isinstance(ref,str) else None
                    branch_ids={x.get("id") for x in base.flow_steps(case.get("flow",[]))}
                    if not match or match.group(1) not in branch_ids:
                        err(f,"SWITCH.result case source outside selected branch "+s["id"]+"."+str(name)+"["+str(index)+"]")
                    elif match.group(2) not in ids.get(match.group(1),{}).get("result",{}):
                        err(f,"SWITCH.result undeclared case source "+s["id"]+"."+str(name)+"["+str(index)+"]")
                default=spec.get("default",{}); ref=default.get("ref","") if isinstance(default,dict) else ""
                match=re.fullmatch(r"\$steps\.([A-Za-z][A-Za-z0-9_]*)\.result\.([A-Za-z][A-Za-z0-9_]*)",ref) if isinstance(ref,str) else None
                if not match or match.group(1) not in default_ids:
                    err(f,"SWITCH.result default source outside selected branch "+s["id"]+"."+str(name))
                elif match.group(2) not in ids.get(match.group(1),{}).get("result",{}):
                    err(f,"SWITCH.result undeclared default source "+s["id"]+"."+str(name))
        if kind=="LOOP":
            over=s.get("over")
            if not isinstance(over,dict) or not any(k in over for k in ("ref","literal","transform")):
                err(f,"LOOP needs typed over binding "+s["id"])
            elif "literal" in over and not isinstance(over["literal"],list):
                err(f,"LOOP descriptive literal not collection "+s["id"])
        if kind=="FIXPOINT":
            if d.get("dslVersion") not in ("0.2.5","0.2.6","0.2.7"):err(f,"FIXPOINT needs0.2.5 "+s["id"])
            state=s.get("initialState",{})
            if not isinstance(state,dict) or not state:err(f,"FIXPOINT initialState must be nonempty mapping "+s["id"])
            for name,spec in state.items() if isinstance(state,dict) else []:
                if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*",str(name)):err(f,"invalid FIXPOINT state id "+str(name))
                if not isinstance(spec,dict) or not all(k in spec for k in ("type","value","evidence")):
                    err(f,"FIXPOINT state requires type/value/evidence "+s["id"]+"."+str(name))
            test=s.get("test",{})
            if not isinstance(test,dict) or not all(k in test for k in ("target","with","result","evidence")):
                err(f,"FIXPOINT test requires target/with/result/evidence "+s["id"])
            if not isinstance(s.get("condition"),dict):err(f,"FIXPOINT condition must be explicit expression "+s["id"])
            if not isinstance(s.get("body"),list) or not s.get("body"):err(f,"FIXPOINT body must be nonempty "+s["id"])
            if not isinstance(s.get("nextState"),dict) or set(s.get("nextState",{}))!=set(state if isinstance(state,dict) else {}):
                err(f,"FIXPOINT nextState must replace every state field exactly once "+s["id"])
            if not isinstance(s.get("result"),dict) or set(s.get("result",{}))!=set(state if isinstance(state,dict) else {}):
                err(f,"FIXPOINT result must expose every final state field "+s["id"])
            if not isinstance(s.get("exit"),dict) or not isinstance(s.get("failure"),dict):
                err(f,"FIXPOINT exit/failure semantics required "+s["id"])
            forbidden={"WRITE","SYNC_CALL","TRANSACTION","ASYNC_SCHEDULE","CALL"}
            for child in base.flow_steps(s.get("body",[])):
                if child.get("kind") in forbidden or (child.get("kind")=="ACTION" and child.get("action")!="COMPUTE") or child.get("localEffects") or child.get("externalEffects") or child.get("asyncEffects"):
                    err(f,"FIXPOINT body must remain pure and effect-free "+s["id"]+"/"+str(child.get("id")))
        if kind=="DECISION" and s.get("result"):
            then_ids={x.get("id") for x in base.flow_steps(s.get("then",[]))}
            else_ids={x.get("id") for x in base.flow_steps(s.get("else",[]))}
            for name,spec in s["result"].items():
                if not isinstance(spec,dict):
                    err(f,"DECISION.result field must be mapping "+s["id"]+"."+str(name));continue
                # Existing condition-keyed bindings remain compatible. 0.2.5 adds
                # a direct, branch-scoped then/else source form without changing them.
                if "bindings" in spec:
                    continue
                if d.get("dslVersion") not in ("0.2.5","0.2.6","0.2.7"):err(f,"DECISION.result then/else needs0.2.5 "+s["id"])
                if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*",str(name)) or not all(k in spec for k in ("type","then","else")):
                    err(f,"DECISION.result field requires type/then/else or legacy bindings "+s["id"]+"."+str(name));continue
                for branch,available in (("then",then_ids),("else",else_ids)):
                    binding=spec[branch]
                    if isinstance(binding,dict) and isinstance(binding.get("ref"),str) and binding["ref"].startswith("$steps."):
                        source_id=binding["ref"].split(".")[1]
                        if source_id not in available:err(f,"DECISION.result branch source outside executed "+branch+" branch "+s["id"]+"."+str(name))
        for key in ("localEffects","externalEffects","asyncEffects"):
            for e in s.get(key,[]):
                for k in ("id","target","action","when","evidence"):
                    if k not in e: err(f,key+" "+str(e.get("id"))+" missing "+k)
        for h in s.get("onFailure",[]) if isinstance(s.get("onFailure",[]),list) else []:
            for k in ("when","handling","handlerEvidence","result","control"):
                if k not in h: err(f,s["id"]+" onFailure missing "+k)
        if kind=="END":
            result=s.get("result",{})
            for k in ("http","business","background","failures","effectDisposition"):
                if k not in result:err(f,s["id"]+" result missing "+k)
            for failure in result.get("failures",[]):
                if not isinstance(failure,dict):err(f,s["id"]+" failure must be structured")
    if d.get("kind")=="Continuation":
        for x in walk(d.get("flow",[])):
            if isinstance(x,dict) and "http" in x and "business" in x:
                if x["http"].get("status")!="NOT_APPLICABLE" or x["http"].get("bodyPresent")!="NOT_APPLICABLE":
                    err(f,"Continuation result fabricates HTTP response")
    for x in walk(d.get("flow",[])):
        if isinstance(x,dict) and "effectDisposition" in x:
            for e in x["effectDisposition"]:
                for k in ("effectRef","state","when"):
                    if k not in e:err(f,"effect disposition missing "+k)
                if e.get("state") not in ("COMMITTED","ROLLED_BACK","RETAINED","NOT_EXECUTED","UNKNOWN"):err(f,"invalid effect disposition state")
        if isinstance(x,dict) and isinstance(x.get("onFailure"),list):
            for h in x["onFailure"]:
                if h.get("handling") not in ("PROPAGATE","SOURCE_CATCH","FRAMEWORK_HANDLER"):err(f,"invalid failure handling")
    quantified_seen = set()
    def quantified(x, scope=frozenset()):
        if not isinstance(x, (dict, list)):
            return
        # An alias can appear both inside and outside a quantifier's scope.
        occurrence = (id(x), scope)
        if occurrence in quantified_seen:
            return
        quantified_seen.add(occurrence)
        if isinstance(x,dict):
            declarations=x.get("quantification",{}).get("forEach",[])
            local=set(scope)
            for q in declarations:
                name=q.get("variable"); loop=q.get("loopId")
                if d.get("dslVersion") not in ("0.2.2","0.2.3","0.2.4","0.2.5","0.2.6","0.2.7"):err(f,"quantification requires0.2.2")
                if not isinstance(name,str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_]*",name):err(f,"invalid quantified variable")
                if ids.get(loop,{}).get("kind")!="LOOP":err(f,"quantified loop doesnotexist "+str(loop))
                if q.get("domain") not in ("REACHED_ITERATIONS","COMPLETED_ITERATIONS"):err(f,"invalid quantifier domain")
                local.add(name)
            if isinstance(x.get("ref"),str) and x["ref"].startswith("$quantifiers."):
                if x["ref"].split(".",1)[1] not in local:err(f,"unbound quantifier "+x["ref"])
            for v in x.values():quantified(v,frozenset(local))
        elif isinstance(x,list):
            for v in x:quantified(v,scope)
    quantified(d.get("flow",[]))
    for x in walk(d.get("flow",[])):
        if not isinstance(x,dict) or "ref" not in x:continue
        ref=x["ref"]
        if not isinstance(ref,str) or not ref.startswith("$"):err(f,"invalid ref "+str(ref));continue
        m=re.fullmatch(r"\$(endpoint|continuation)\.inputs\.([A-Za-z][A-Za-z0-9_]*)(?:\..*)?",ref)
        if m:
            if m[2] not in inputs:err(f,"unbound input "+ref)
            if m[1]!=("endpoint" if d.get("kind")=="Endpoint" else "continuation"):err(f,"cross execution input "+ref)
            continue
        m=re.fullmatch(r"\$steps\.([A-Za-z][A-Za-z0-9_]*)\.result(?:\.([A-Za-z][A-Za-z0-9_]*)(?:\..*)?)?",ref)
        if m:
            target=ids.get(m[1])
            if target is None:err(f,"missing step "+ref)
            elif m[2] and m[2] not in target.get("result",{}) and m[2] not in {target.get("collect",{}).get("name")}:
                err(f,"undeclared result "+ref)
            continue
        m=re.fullmatch(r"\$loop\.([A-Za-z][A-Za-z0-9_]*)\.(item|index)(?:\..*)?",ref)
        if m:
            if ids.get(m[1],{}).get("kind")!="LOOP":err(f,"unbound loop "+ref)
            continue
        m=re.fullmatch(r"\$fixpoint\.([A-Za-z][A-Za-z0-9_]*)\.(state|test\.result)\.([A-Za-z][A-Za-z0-9_]*)(?:\..*)?",ref)
        if m:
            target=ids.get(m[1])
            if target is None or target.get("kind")!="FIXPOINT":err(f,"unbound FIXPOINT "+ref)
            elif m[2]=="state" and m[3] not in target.get("initialState",{}):err(f,"unknown FIXPOINT state "+ref)
            elif m[2]=="test.result" and m[3] not in target.get("test",{}).get("result",{}):err(f,"unknown FIXPOINT test result "+ref)
            continue
        if ref.startswith("$quantifiers."):
            continue # Scoped validation below.
        err(f,"unrecognized ref "+ref)
for f in (GT/"reviews").glob("stage-1-*.yaml"):
    if f.name in ("stage-1-validation.yaml","stage-1-file-inventory.yaml"):continue
    source(f,fast_load(f.read_text()))
print(json.dumps({"status":"PASS" if not errors else "FAIL","scope":"Evidence ranges, expression syntax and declared targets, flow shape/effects. No claim full path dominance or runtime schema.","definitionsAndContinuations":len(paths),"errors":sorted(set(errors)),"warnings":warnings},ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))




