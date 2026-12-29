#!/usr/bin/env python3
"""Stage-1 additional source/contract checks. Bounded static checks, not runtime certification."""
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
errors=[]; warnings=[]; counts={}
def walk(x):
    yield x
    if isinstance(x,dict):
        for v in x.values(): yield from walk(v)
    elif isinstance(x,list):
        for v in x: yield from walk(v)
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
      "ASYNC_SCHEDULE":("continuationRef","with","mechanism","durability","schedulePoint","activation"),"END":("result",)}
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
        if kind=="ACTION" and s.get("flow") and d.get("dslVersion") not in ("0.2.1","0.2.2"):
            err(f,"ACTION.flow needs0.2.1 "+s["id"])
        if kind=="SWITCH" and (not isinstance(s.get("default"),dict) or not isinstance(s.get("default",{}).get("flow"),list)):
            err(f,"SWITCH default must be {flow: [...]} "+str(s.get("id")))
        if kind=="LOOP":
            over=s.get("over")
            if not isinstance(over,dict) or not any(k in over for k in ("ref","literal","transform")):
                err(f,"LOOP needs typed over binding "+s["id"])
            elif "literal" in over and not isinstance(over["literal"],list):
                err(f,"LOOP descriptive literal not collection "+s["id"])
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
    def quantified(x, scope=frozenset()):
        if isinstance(x,dict):
            declarations=x.get("quantification",{}).get("forEach",[])
            local=set(scope)
            for q in declarations:
                name=q.get("variable"); loop=q.get("loopId")
                if d.get("dslVersion")!="0.2.2":err(f,"quantification requires0.2.2")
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
        if ref.startswith("$quantifiers."):
            continue # Scoped validation below.
        err(f,"unrecognized ref "+ref)
for f in (GT/"reviews").glob("stage-1-*.yaml"):
    if f.name in ("stage-1-validation.yaml","stage-1-file-inventory.yaml"):continue
    source(f,fast_load(f.read_text()))
print(json.dumps({"status":"PASS" if not errors else "FAIL","scope":"Evidence ranges, expression syntax and declared targets, flow shape/effects. No claim full path dominance or runtime schema.","definitionsAndContinuations":len(paths),"errors":sorted(set(errors)),"warnings":warnings},ensure_ascii=False,indent=2))
raise SystemExit(bool(errors))



