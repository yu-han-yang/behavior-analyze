"""Read-only checks for the Quartz Manager source and offline DSL profile."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys

import yaml

G = Path(__file__).resolve().parents[1]
P = G.parents[2]
A = G / "assembled-behaviors"
if not __debug__:
    sys.exit("Run without -O. Checks require assertions.")


class Strict(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        pairs = self.construct_pairs(node, deep)
        assert len(dict(pairs)) == len(pairs), "Duplicate YAML key"
        return dict(pairs)


def read(path):
    return yaml.load((G / (path + ".yaml")).read_text(encoding="utf8"), Loader=Strict)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def objects(item):
    if isinstance(item, dict):
        yield item
        for sub in item.values():
            yield from objects(sub)
    if isinstance(item, list):
        for sub in item:
            yield from objects(sub)


def indexed(rows):
    result = {r["id"]: r for r in rows}
    assert len(rows) == len(result)
    return result


manifest = read("source-manifest")
digest = manifest["treeSha256"]
index = read("endpoint-facts/index")
ops = indexed(index["operations"])
defs = {k: read("endpoint-facts/" + v["definitionRef"][:-5]) for k, v in ops.items()}
evidence = read("assembled-behaviors/evidence")
anchors = evidence["anchors"]
candidates = read("behavior-candidates")
accepted = {k: c for k, c in indexed(candidates["candidates"]).items() if c["status"] == "ACCEPTED"}
model = read("assembled-behaviors/behaviors")
fixtures = read("assembled-behaviors/fixtures")
behaviors = indexed(model["behaviors"])
mapping = read("assembled-behaviors/operation-mapping")
issues = indexed(read("assembled-behaviors/pending")["issues"])


def baseline():
    paths = list((P / "src").rglob("*"))
    actual = {str(p.relative_to(P)): sha(p) for p in paths if p.is_file()}
    links = {str(p.relative_to(P)): str(p.readlink()) for p in paths if p.is_symlink()}
    assert actual == manifest["files"] and links == manifest["links"]
    assert all((P / link).is_dir() for link in links)
    record = "".join(k + "\0" + v + "\n" for k, v in sorted({**actual, **links}.items()))
    assert hashlib.sha256(record.encode()).hexdigest() == digest
    for path, h in manifest["auxiliary"].items():
        assert sha(P / path) == h, path
    for doc in (index, evidence, candidates, model):
        assert doc["treeSha256"] == digest
    for key, a in anchors.items():
        path, span = a["path"], a["lines"]
        assert path in actual or path in manifest["auxiliary"]
        assert 1 <= span["start"] <= span["end"] <= len((P / path).read_text().splitlines()), key
    checked = [read("endpoint-facts/continuations/fire"), list(defs.values()), index,
               candidates, model, evidence, list(issues.values())]
    for row in objects(checked):
        for key in ("tests", "evidence"):
            if isinstance(row.get(key), list):
                assert set(row[key]) <= anchors.keys(), row
        if "unresolved" in row:
            assert set(row["unresolved"]) <= issues.keys()
    spec = json.loads((P / "quartz-manager.json").read_text())
    http = {(m.upper(), path) for path, methods in spec["paths"].items() for m in methods}
    assert http == {(v["method"], v["routes"][0]) for v in ops.values() if v["scope"] == "CORE"}
    found = set()
    for path in actual:
        if not path.endswith(".java") or "/test/" in path:
            continue
        src = (P / path).read_text()
        if not re.search(r"@(Rest)?Controller\b", src):
            continue
        match = re.search(r'BASE_URL\s*=\s*[^;]*BASE_CONTEXT_PATH\s*\+\s*"([^"]+)"', src)
        if match:
            root = "/quartz-manager" + match[1]
        elif "QUARTZ_MANAGER_AUTH_PATH" in src:
            root = "/quartz-manager/auth"
        else:
            prefix = re.search(r'@RequestMapping\("([^"]+)"\)', src)
            root = prefix[1] if prefix else ""
        for verb, expr in re.findall(r'@(Get|Post|Put|Patch|Delete)Mapping(?:\(([^)]*)\))?', src):
            suffix = expr.strip('"')
            if expr == "WHOAMI_URL":
                suffix = re.search(r'WHOAMI_URL = "(.*?)"', src)[1]
            found.add((path, verb.upper(), root + suffix))
    assert found == {(v["source"]["path"], v["method"], v["routes"][0]) for v in ops.values()
                     if v["entry"] == "HANDLER"}
    assert {(k, o["method"], o["routes"][0]) for k, o in ops.items() if o["entry"] == "FILTER_CONFIG"} == {
        ("op.http.login", "POST", "/quartz-manager/auth/login"),
        ("op.http.logout", "ANY", "/quartz-manager/auth/logout")}
    assert len(found) + 2 == len(ops)
    assert set(ops) == {p.stem for p in (G / "endpoint-facts/definitions").glob("*.yaml")}
    for key, op in ops.items():
        d = defs[key]
        assert d["source"]["treeSha256"] == digest
        assert all(d[k] == op[k] for k in ("id", "routes", "method", "scope"))
        assert all(d["source"][k] == v for k, v in op["source"].items())
        src = op["source"]
        lines = (P / src["path"]).read_text().splitlines()
        body = "\n".join(lines[src["lines"]["start"]-1:src["lines"]["end"]])
        if op["entry"] == "HANDLER":
            assert "@" + d["method"].title() + "Mapping" in body
        assert src["handler"].split("#")[1].split("(")[0] + "(" in body
        assert set(re.findall(r"{(\w+)}", op["routes"][0])) == {
            f["name"] for f in d["inputs"] if f["location"] == "PATH"}
        indexed(d["inputs"])
        indexed(d["outputs"])
        indexed([o for o in objects(d["flow"]) if "id" in o and "kind" in o])
        assert d["flow"][-1]["kind"] in ("END", "DECISION")
        if op["id"].split(".")[-1] in ("update", "create"):
            follow = d["continuations"][0]
            assert read("endpoint-facts/" + follow["definitionRef"][:-5])["id"] == follow["id"]
        if d["scope"] == "CORE" and key != "op.http.login":
            assert d["flow"][0]["id"] == "authenticated"
            auth_input = indexed(d["inputs"])["Authorization"]
            assert not auth_input["required"] and auth_input["requiredForProfile"]
        assert d["review"]["structure"] == "PASS"
        ends = [x for x in objects(d["flow"]) if x.get("kind") == "END"]
        codes = {x["result"]["http"]["status"] for x in ends}
        short = key.split(".")[-1]
        if short in ("pause", "resume", "run", "stop"):
            assert codes == {204, 401}
            assert all(t["result"]["http"]["bodyPresent"] is False for t in ends
                       if t["result"]["http"]["status"] == 204)
        if short in ("create", "update"):
            assert codes == {400, 401, 201 if short == "create" else 200}
            assert d["flow"][1]["condition"]["predicate"] == "validSimpleInput"
            assert not any("localEffects" in n for n in objects(d["flow"][1]["else"]))
        if short == "detail":
            assert codes == {200, 401, 404}
        if short == "scheduler":
            assert {"stopped", "standby", "running"} <= {x["id"] for x in ends}
        for expr in objects(d["flow"]):
            if "ref" in expr and expr["ref"].startswith("$endpoint.inputs."):
                assert expr["ref"].split(".")[-1] in indexed(d["inputs"])
    assert {a["id"] for a in ops.values() if a["scope"] == "CORE"} == {
        op for c in accepted.values() for op in c["operations"]}
    assert set(behaviors) == {"behavior." + k for k in accepted}
    assert {x["id"] for x in evidence["relations"]} == {k for k, v in accepted.items() if v["class"] == "MULTI"}
    assert set(mapping["operations"]) == set(ops)
    for op, entry in mapping["operations"].items():
        assert set(entry["behaviors"]) == {b["id"] for b in behaviors.values()
                                          if op in [o.get("endpointRef") for o in objects(b["flow"])]}
    for c in candidates["candidates"]:
        assert set(c["operations"]) <= ops.keys()
        if c["status"] == "PENDING":
            assert c["id"] in issues
    print("Baseline", digest, len(actual), "files,", len(found), "handlers, 2 filters,", len(http), "Core")


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def key_ok(value):
    return isinstance(value, dict) and all(nonblank(value.get(k)) for k in ("name", "group"))


def keys_ok(items):
    return isinstance(items, list) and all(key_ok(item) for item in items)


def job_class(dto):
    obj = dto.get("jobDetailDTO")
    return obj.get("jobClassName") if isinstance(obj, dict) else None


def accepted_resource(reply, k):
    if not isinstance(reply, dict):
        return False
    status, body = reply.get("status"), reply.get("body")
    if k in ("run", "pause", "resume", "stop"):
        return status == 204 and body is None
    if status != (201 if k == "create" else 200):
        return False
    if k == "jobs":
        return isinstance(body, list) and all(nonblank(x) for x in body)
    if k == "triggers":
        return keys_ok(body)
    if not isinstance(body, dict):
        return False
    if k == "login":
        return (nonblank(body.get("accessToken")) and type(body.get("expiresInSec")) is int
                and body["expiresInSec"] > 0)
    if k == "scheduler":
        return (nonblank(body.get("name")) and nonblank(body.get("instanceId"))
                and body.get("status") in ("STOPPED", "RUNNING", "PAUSED")
                and "triggerKeys" in body and (body["triggerKeys"] is None or keys_ok(body["triggerKeys"])))
    if k in ("detail", "create", "update"):
        return (key_ok(body.get("triggerKeyDTO")) and key_ok(body.get("jobKeyDTO"))
                and nonblank(job_class(body)) and (k == "update" or
                all(type(body.get(x)) is int for x in ("repeatCount", "repeatInterval",
                                                       "misfireInstruction", "timesTriggered"))))
    raise ValueError(k)


def confirmed_failure(reply):
    return bool(reply and (reply.get("transport") == "TIMEOUT" or
                (type(reply.get("status")) is int and 400 <= reply["status"] <= 599)))


def bean_valid(body):
    # The exercised input subset is already decoded; both timestamps use the same fixed format.
    repeat, interval = body.get("repeatCount"), body.get("repeatInterval")
    start, end = body.get("startDate"), body.get("endDate")
    return (nonblank(body.get("jobClass")) and ((repeat is None) == (interval is None))
            and (interval is None or interval > 0)
            and (start is None or end is None or end >= start))


def matches_phase(name, instance, status, keys, wanted_name, wanted_id, phase):
    if (name, instance) != (wanted_name, wanted_id):
        return False
    actual = ("CLOSED" if keys is None else "FRESH") if status == "STOPPED" else status
    if status != "STOPPED" and keys is None:
        return False
    return phase == "ANY" or phase == actual or (phase == "LIVE" and actual in ("RUNNING", "PAUSED"))


def ack_matches(dto, trigger, job, job_cls):
    return dto["triggerKeyDTO"] == trigger and dto["jobKeyDTO"] == job and job_class(dto) == job_cls


def matches_plan(dto, name, cls, job, count, interval, policy, data):
    return (ack_matches(dto, {"name": name, "group": "DEFAULT"}, job or dto["jobKeyDTO"], cls)
            and dto["repeatCount"] == count and dto["repeatInterval"] == interval
            and dto["timesTriggered"] == 0 and policy == "MISFIRE_INSTRUCTION_FIRE_NOW"
            and dto["misfireInstruction"] == 1 and dto.get("jobDataMap") == data)


def ready(fixture, key, *values):
    model = behaviors["behavior." + key]
    data = dict(zip([x["id"] for x in model["inputs"]][1:], values, strict=True))
    if fixture != "isolated":
        return False
    for field in model["inputs"][1:]:
        value, t = data[field["id"]], field["type"]
        if t in ("String", "SecretRef", "BearerHeader") and not nonblank(value):
            return False
        if t == "boolean" and type(value) is not bool:
            return False
        if t in ("int", "long") and type(value) is not int:
            return False
        if t == "JobKey" and not key_ok(value):
            return False
        if t == "Phase" and value not in ("FRESH", "CLOSED", "RUNNING", "PAUSED"):
            return False
        if t == "List<TriggerKey>" and not keys_ok(value):
            return False
        if t == "List<String>" and (not isinstance(value, list) or not all(map(nonblank, value))):
            return False
    if key == "shutdown" and data["disposable"] is not True:
        return False
    if "name" in data and not re.fullmatch(r"[A-Za-z0-9_-]+", data["name"]):
        return False
    if "jobClass" in data and data["jobClass"] != "it.fabioformosa.quartzmanager.jobs.myjobs.SampleJob":
        return False
    for prefix in ("base", "next"):
        if prefix + "RepeatCount" in data:
            if not (data[prefix + "RepeatCount"] >= 0 and data[prefix + "RepeatInterval"] > 0
                    and data[prefix + "MisfireInstruction"] == "MISFIRE_INSTRUCTION_FIRE_NOW"
                    and isinstance(data[prefix + "JobDataMap"], dict)):
                return False
    return key != "revise" or any(data["base" + k] != data["next" + k]
                                  for k in ("RepeatCount", "RepeatInterval"))


def pairs(keys):
    return sorted((k["name"], k["group"]) for k in keys)


predicates = {
    "ready": ready, "acceptedResource": accepted_resource, "confirmedFailure": confirmed_failure,
    "isTrue": lambda a: a is True, "isFalse": lambda a: a is False,
    "present": lambda a: a is not None, "equal": lambda a, b: a == b,
    "matchesPhase": matches_phase, "matchesPlan": matches_plan, "ackMatches": ack_matches,
    "classSet": lambda a, b: sorted(a) == sorted(b), "keySet": lambda a, b: pairs(a) == pairs(b),
}


def check_structure(b):
    key = b["id"].split(".")[-1]
    c = accepted[key]
    assert b["classification"] == c["class"] and b["goal"] == c["reason"]
    assert b["requires"] and b["constraints"] and b["scenarios"]
    assert b["review"]["structure"] == "PASS"
    assert b["requires"][0]["condition"]["predicate"] == "ready"
    assert b["requires"][0]["condition"]["args"][1] == {"literal": key}
    assert b["requires"][0]["ifFalse"] == "BLOCKED"
    nodes = indexed([x for x in objects(b["flow"]) if "id" in x and "kind" in x])
    ops_used = [n["endpointRef"] for n in nodes.values() if n["kind"] == "CALL"]
    assert ops_used == c["operations"]
    assert set(b["unresolved"]) == {issue for op in ops_used for issue in defs[op]["unresolved"]}
    assert all(ops[k]["scope"] == "CORE" for k in ops_used)
    assert set(b["constraints"][0]["enforcedBy"]) <= nodes.keys()
    assert [a["ref"] for a in b["requires"][0]["condition"]["args"][2:]] == [
        "$behavior.inputs." + v["id"] for v in b["inputs"][1:]]
    available = {"$behavior.inputs." + k for k in indexed(b["inputs"])}

    def refs(expr, scope):
        for o in objects(expr):
            if "literal" in o or "ref" in o:
                assert len(o) == 1, o
            if "ref" in o:
                assert o["ref"] in scope, (key, o)
            if "predicate" in o:
                assert o["predicate"] in predicates and o["evidence"]

    def path(flow, scope):
        scope = set(scope)
        for node in flow:
            k, i = node["kind"], node["id"]
            if k == "CALL":
                d = defs[node["endpointRef"]]
                assert node["stage2Assessment"]["unresolvedIds"] == d["unresolved"]
                refs(node["with"], scope)
                assert node["route"] in d["routes"]
                req = node["with"]
                assert req["headers"]["Accept"] == {"literal": "application/json"}
                if i == "login":
                    assert req["form"] == {x: {"ref": "$behavior.inputs." + x} for x in ("username", "password")}
                    assert "Authorization" not in req["headers"]
                else:
                    auth = "$steps.authorize.result.header" if key == "access" else "$behavior.inputs.credential"
                    assert req["headers"]["Authorization"] == {"ref": auth}
                assert not req["query"]
                assert set(req["path"]) == set(re.findall(r"{(\w+)}", node["route"]))
                if req["path"]:
                    target = {"selectedRead": "selectedKey", "knownRead": "knownKey",
                              "change": "key", "after": "key"}.get(i)
                    if key == "inspect":
                        target = "pick"
                    ref = "$steps." + target + ".result.name" if target else "$behavior.inputs.name"
                    assert req["path"]["name"] == {"ref": ref}
                if d["id"] in ("op.http.create", "op.http.update"):
                    fields = req["body"]["fields"]
                    bindings = {x["pointer"]: x["value"] for x in fields}
                    assert len(fields) == 5 and set(bindings) == {
                        "/jobClass", "/repeatInterval", "/repeatCount", "/jobDataMap", "/misfireInstruction"}
                    cls = "$steps.select.result.className" if i == "selected" else "$behavior.inputs.jobClass"
                    assert bindings["/jobClass"] == {"ref": cls}
                else:
                    assert "body" not in req
                h = node["resultHandling"]
                assert [(x["when"]["predicate"], x["control"]["kind"]) for x in h["cases"]] == [
                    ("acceptedResource", "NEXT"), ("confirmedFailure", "PROPAGATE_FAILURE")]
                assert all(not x["flow"] for x in h["cases"])
                assert h["cases"][0]["when"]["args"][1] == {"literal": d["id"].split(".")[-1]}
                assert h["default"]["control"]["kind"] == "END"
                assert len(h["default"]["flow"]) == 1
                assert h["default"]["flow"][0]["result"]["business"]["status"] == "UNKNOWN"
                refs(h, scope | {"$calls." + i + ".result"})
                path(h["default"]["flow"], scope)
                scope.update("$calls." + i + ".outputs." + x["id"] for x in d["outputs"])
            elif k == "ACTION":
                refs(node["with"], scope)
                assert node["action"] in ("READ", "COMPUTE")
                assert node["target"] in ("asBearer", "uniqueClass", "triggerName", "uniqueDefault")
                scope.update("$steps." + i + ".result." + x for x in node["result"])
            elif k == "DECISION":
                refs(node["condition"], scope)
                yes = set(scope)
                if i == "seeded":
                    # Same immutable input as the earlier prepare decision. Its sole live true path
                    # contains a validated seed response. No branch-local reference escapes this block.
                    prepare = nodes["prepare"]
                    assert flow.index(prepare) < flow.index(node)
                    for decision in (prepare, node):
                        assert decision["condition"]["predicate"] == "isTrue"
                        assert decision["condition"]["args"] == [{"ref": "$behavior.inputs.seed"}]
                    assert [x["id"] for x in prepare["then"]] == ["seed", "seedCheck"]
                    yes.add("$calls.seed.outputs.jobKeyDTO")
                path(node["then"], yes)
                path(node["else"], scope)
            else:
                assert k == "END"
                assert node["result"]["callTrace"] == {
                    "mode": "REACHED_PREFIX", "rawEnvelopes": "PRESERVE", "aggregate": "BY_CALL_INSTANCE"}
    refs(b["requires"], available)
    path(b["flow"], available)
    return [i for i, n in nodes.items() if n["kind"] == "CALL"]


def replay(b, scenario, calls):
    expect = scenario["expected"]
    fx = expect["offlineFixture"]
    assert set(fx["inputs"]) == set(indexed(b["inputs"]))
    ctx = {"$behavior.inputs." + k: v for k, v in fx["inputs"].items()}
    trace, reached_nodes = [], []
    events = fx["events"]

    def value(o):
        if "literal" in o:
            return o["literal"]
        if "ref" in o:
            return ctx[o["ref"]]
        args = [value(x) for x in o["args"]]
        return predicates[o["predicate"]](*args)

    def action(node):
        data = {k: value(v) for k, v in node["with"].items()}
        t = node["target"]
        if t == "uniqueClass":
            matches = [x for x in data["options"] if x == data["target"]]
            return {"className": matches[0] if len(matches) == 1 else None}
        if t == "uniqueDefault":
            matches = [x["name"] for x in data["keys"]
                       if x["group"] == "DEFAULT" and x["name"] == data["name"]]
            return {"name": matches[0] if len(matches) == 1 else None}
        if t == "triggerName":
            return {"name": data["key"]["name"]}
        assert t == "asBearer"
        return {"header": "Bearer " + data["token"]}

    def invoke(node, iteration):
        i, e = node["id"], defs[node["endpointRef"]]
        req = node["with"]
        path = node["route"]
        for name, v in req["path"].items():
            path = path.replace("{" + name + "}", value(v))
        actual = {"method": e["method"], "path": path, "query": {},
                  "headers": {k: value(v) for k, v in req["headers"].items()}}
        if "form" in req:
            actual["form"] = {k: value(v) for k, v in req["form"].items()}
        if "body" in req:
            actual["body"] = {x["pointer"][1:]: value(x["value"]) for x in req["body"]["fields"]}
            assert bean_valid(actual["body"])
        event = events[len(trace)]
        assert i == event["call"]
        expected_request = fixtures["requests"][event["request"]]
        assert json.dumps(actual, sort_keys=True) == json.dumps(expected_request, sort_keys=True), i
        r = copy.deepcopy(fixtures["responses"][event["response"]])
        trace.append({"id": i, "iteration": iteration, "request": actual, "raw": r})
        ctx["$calls." + i + ".result"] = r
        h = node["resultHandling"]
        for case in h["cases"]:
            if not value(case["when"]):
                continue
            if case["control"]["kind"] == "PROPAGATE_FAILURE":
                return (i + "Failure", "PROPAGATE_FAILURE")
            prefix = "$calls." + i + ".outputs."
            for field in e["outputs"]:
                if field["id"] == "error" or field["location"] == "RESPONSE_HEADER":
                    continue
                data = r["status"] if field["location"] == "HTTP_STATUS" else r["body"]
                for k in field.get("pointer", "").split("/")[1:]:
                    data = data.get(k) if isinstance(data, dict) else None
                ctx[prefix + field["id"]] = data
            return None
        return walk(h["default"]["flow"], iteration)

    def walk(flow, iteration=None):
        for n in flow:
            kind, i = n["kind"], n["id"]
            reached_nodes.append(i)
            result = None
            if kind == "END":
                business = n["result"]["business"]
                return i, business["code"] or business["status"]
            if kind == "CALL":
                result = invoke(n, iteration)
            if kind == "ACTION":
                output = action(n)
                assert output.keys() == n["result"].keys()
                ctx.update({"$steps." + i + ".result." + k: v for k, v in output.items()})
            if kind == "DECISION":
                result = walk(n["then"] if value(n["condition"]) else n["else"], iteration)
            if result:
                return result
        return None

    ok = all(value(p["condition"]) for p in b["requires"])
    result = walk(b["flow"]) if ok else ("precondition", "BLOCKED")
    assert result == (expect["terminal"], expect["verdict"]), (scenario["id"], result)
    verdict = result[1]
    status = {"BLOCKED": "NOT_EVALUATED", "ASSERTION_FAILED": "UNKNOWN"}.get(verdict, verdict)
    if verdict == "PROPAGATE_FAILURE":
        last = trace[-1]["raw"]
        status = "BUSINESS_FAILURE" if last.get("status") in (400, 404) else "UNKNOWN"
    assert expect["business"] == status
    raw = [t["raw"] or {} for t in trace]
    assert [r.get("status") for r in raw] == expect["httpStatuses"]
    reached = [t["id"] for t in trace]
    assert reached == expect["httpCallSequence"] and len(events) == len(trace)
    assert reached_nodes == scenario["flowRefs"]
    assert [c for c in calls if c not in reached] == expect["skippedCalls"]
    assert all(t["raw"] == fixtures["responses"][e["response"]] for t, e in zip(trace, events))
    assert len({(t["id"], t["iteration"]) for t in trace}) == len(trace)
    if expect["caseType"] == "POSITIVE":
        assert result[1] == "SUCCESS"
        assert len(trace) >= (2 if b["classification"] == "MULTI" else 1)
    else:
        assert result[1] != "SUCCESS"
    return trace


def run(b):
    calls = check_structure(b)
    cases = indexed(b["scenarios"])
    positive = 0
    for case in cases.values():
        replay(b, case, calls)
        positive += case["expected"]["caseType"] == "POSITIVE"
    assert 0 < positive < len(cases)
    return len(cases), positive



def mutations():
    trials = [
        ("access", "read", ["with", "headers", "Authorization"], {"literal": "Bearer fixture-scope"}),
        ("start", "run", ["route"], "/quartz-manager/scheduler/resume"),
        ("maintenance", "paused", ["condition", "args", 5], {"literal": "RUNNING"}),
        ("maintenance", "chooseCommand", ["condition", "predicate"], "isTrue"),
        ("shutdown", "closed", ["condition", "args", 5], {"literal": "FRESH"}),
        ("shutdown", "done", ["result", "callTrace", "mode"], "LAST_ONLY"),
        ("create", "selected", ["with", "body", "fields", 0, "value"], {"ref": "$behavior.inputs.jobClass"}),
        ("create", "selectedStored", ["condition", "args", 3], {"literal": None}),
        ("revise", "change", ["with", "body", "fields", 2, "value"], {"ref": "$behavior.inputs.baseRepeatInterval"}),
        ("revise", "seeded", ["condition", "predicate"], "isFalse"),
        ("revise", "stored", ["condition", "args", 3], {"literal": None}),
        ("inspect", "read", ["with", "path", "name"], {"ref": "$behavior.inputs.name"}),
        ("snapshot", "read", ["resultHandling", "cases", 1, "control", "kind"], "NEXT"),
    ]
    for key, step, path, value in trials:
        b = copy.deepcopy(behaviors["behavior." + key])
        target = next(o for o in objects(b["flow"]) if o.get("id") == step)
        for part in path[:-1]:
            target = target[part]
        assert target[path[-1]] != value
        target[path[-1]] = value
        try:
            run(b)
        except AssertionError:
            continue
        raise AssertionError(("undetected mutation", key, step))
    print("Rejected model mutations:", len(trials))


if __name__ == "__main__":
    baseline()
    for case in fixtures["beanCases"].values():
        assert bean_valid(case["body"]) == case["passesBeanConstraints"]
    print("Input checks:", len(fixtures["beanCases"]))
    total = positive = multi = reached = 0
    for b in behaviors.values():
        n, p = run(b)
        print(b["id"], n, "scenarios,", p, "positive")
        total += n
        positive += p
        if b["classification"] == "MULTI":
            multi += 1
            reached += sum(len(s["expected"]["httpCallSequence"]) >= 2 for s in b["scenarios"])
    mutations()
    print("PASS:", total, "offline scenarios,", positive, "positive,", multi, "multi-call goals,",
          reached, "paths reaching at least two requests. No live HTTP.")
