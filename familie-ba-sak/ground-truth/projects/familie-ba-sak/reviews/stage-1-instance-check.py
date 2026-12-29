#!/usr/bin/env python3
"""Read-only Stage1 effect-instance loop-stack check; run from project root."""
import yaml,json,sys
from pathlib import Path
p=Path("ground-truth/projects/familie-ba-sak/endpoint-facts");err=[];shape=[];coverage=[];total=0
def walk(x,seen):
 if isinstance(x,(dict,list)):
  if id(x) in seen:return
  seen.add(id(x))
 yield x
 if isinstance(x,dict):
  for v in x.values():yield from walk(v,seen)
 elif isinstance(x,list):
  for v in x:yield from walk(v,seen)
def extra(v,s,k,loops,out):
 if isinstance(v,dict):gather(v.get("flow",[]),loops,out)
 elif isinstance(v,list):
  if v:shape.append((current,s.get("id"),k,"nonempty list"));gather(v,loops,out)
def gather(flow,loops,out):
 for s in flow:
  if not isinstance(s,dict):continue
  for k in ("localEffects","externalEffects","asyncEffects"):
   for e in s.get(k,[]):out[e["id"]]=list(loops)
  for k in ("then","else","body","flow"):
   if isinstance(s.get(k),list):gather(s[k],loops+[s["id"]] if s.get("kind")=="LOOP" and k=="body" else loops,out)
  for c in s.get("cases",[]):gather(c.get("flow",[]),loops,out)
  extra(s.get("default"),s,"default",loops,out)
  for h in s.get("onFailure",[]):extra(h,s,"onFailure",loops,out)
  for k in ("onEmpty","onItemFailure"):extra(s.get(k),s,k,loops,out)
for f in sorted(p.glob("*/*.yaml")):
 if f.parent.name not in ("definitions","continuations"):continue
 current=f.name;d=yaml.load(f.read_text(),Loader=yaml.CSafeLoader);out={};covered=set();gather(d["flow"],[],out)
 for x in walk(d["flow"],set()):
  if not isinstance(x,dict) or not isinstance(x.get("effectRef"),dict):continue
  e=x["effectRef"]
  if e.get("definitionRef")!=d["id"]:continue
  total+=1;covered.add(e.get("effectId"));expected=out.get(e.get("effectId"));got=[i["loopId"] for i in e.get("iterations",[])]
  if expected!=got:err.append({"file":f.name,"effect":e.get("effectId"),"expected":expected,"actual":got})
 missing=sorted(set(out)-covered)
 if missing:coverage.append({"file":f.name,"unreferencedProducingEffects":missing})
print(json.dumps({"status":"PASS" if not err and not shape and not coverage else "FAIL","scope":"Current-definition effect references: complete outer-to-inner producing loop selector stack; explicit nonempty default flow traversal. Not runtime/path-dominance proof.","checkedSelectors":total,"unreferencedProducingEffects":coverage,"mismatchCount":len(err),"mismatches":err,"nonstandardNonemptyContainers":shape},ensure_ascii=False,indent=2))
sys.exit(bool(err or shape or coverage))


