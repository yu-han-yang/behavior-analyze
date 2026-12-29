"""Read-only checks for the Spring Batch REST source and offline DSL profile."""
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
    for row in objects([list(defs.values()), index, candidates, model, evidence, list(issues.values())]):
        for key in ("tests", "evidence"):
            if isinstance(row.get(key), list):
                assert set(row[key]) <= anchors.keys(), row
        if "unresolved" in row:
            assert set(row["unresolved"]) <= issues.keys()
    spec = json.loads((P / "spring-batch-rest.json").read_text())
    http = {(m.upper(), path) for path, methods in spec["paths"].items() for m in methods}
    assert http == {(v["method"], v["routes"][0]) for v in ops.values() if v["scope"] == "CORE"}
    found = set()
    for path in actual:
        if not path.endswith(".java") or "/test/" in path:
            continue
        src = (P / path).read_text()
        if "@RestController" not in src:
            continue
        root = re.search(r'@RequestMapping\(value = "([^"]+)"', src)[1]
        for verb, suffix in re.findall(r'@(Get|Post|Put|Patch|Delete)Mapping(?:\("([^"]*)"\))?', src):
            found.add((path, verb.upper(), root + suffix))
    assert found == {(v["source"]["path"], v["method"], v["routes"][0]) for v in ops.values()}
    assert len(found) == len(ops)
    assert set(ops) == {p.stem for p in (G / "endpoint-facts/definitions").glob("*.yaml")}
    for key, op in ops.items():
        d = defs[key]
        assert d["source"]["treeSha256"] == digest
        assert all(d[k] == op[k] for k in ("id", "routes", "method", "scope"))
        assert all(d["source"][k] == v for k, v in op["source"].items())
        src = op["source"]
        lines = (P / src["path"]).read_text().splitlines()
        body = "\n".join(lines[src["lines"]["start"]-1:src["lines"]["end"]])
        assert "@" + d["method"].title() + "Mapping" in body
        assert src["handler"].split("#")[1].split("(")[0] + "(" in body
        assert set(re.findall(r"{(\w+)}", op["routes"][0])) == {
            f["name"] for f in d["inputs"] if f["location"] == "PATH"}
        indexed(d["inputs"])
        indexed(d["outputs"])
        indexed([o for o in objects(d["flow"]) if "id" in o and "kind" in o])
        assert d["flow"][-1]["kind"] in ("END", "DECISION")
        assert all(o["continuationRef"] in {key + "#" + x["id"] for x in d["continuations"]}
                   for o in objects(d["flow"]) if o.get("kind") == "ASYNC_SCHEDULE")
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
    print("Baseline", digest, len(actual), "files,", len(found), "routes,", len(http), "Core")


def long_id(v):
    return type(v) is int and -(2**63) <= v < 2**63


def valid_execution(e):
    return (isinstance(e, dict) and all(long_id(e.get(k)) for k in ("id", "jobId"))
            and all(isinstance(e.get(k), str) and e[k] for k in ("jobName", "status", "exitCode")))


def rows(body):
    return [x["jobExecution"] for x in body["_embedded"]["jobExecutionResourceList"]]


def names(body):
    return [x["job"]["name"] for x in body["_embedded"]["jobResourceList"]]


def accepted_resource(reply, key):
    if not reply or reply.get("status") != 200:
        return False
    try:
        b = reply["body"]
        if key == "jobList":
            return isinstance(b["_embedded"]["jobResourceList"], list) and all(
                type(n) is str for n in names(b))
        if key == "execList":
            return isinstance(b["_embedded"]["jobExecutionResourceList"], list) and all(
                valid_execution(x) for x in rows(b))
        e = b["jobExecution"]
        return valid_execution(e) and (key != "launch" or e["exitCode"] != "FAILED")
    except (KeyError, TypeError):
        return False


def confirmed_failure(reply):
    return bool(reply and (reply.get("transport") == "TIMEOUT" or
                (type(reply.get("status")) is int and 400 <= reply["status"] <= 599)))


def ready(fixture, key, *data):
    if fixture != "isolatedCore":
        return False
    if key == "catalog":
        return not data
    if not data or data[0] != "personJob":
        return False
    if key in ("track", "submit"):
        return type(data[1]) is bool
    if key in ("history", "filter"):
        return type(data[1]) is int and data[1] in ((3, 101) if key == "history" else (1, 2))
    return key != "snapshot" or all(long_id(x) for x in data[1:])


def completed(status, code):
    return status == code == "COMPLETED"


def retry(mode, status, code):
    return mode and status in ("STARTING", "STARTED") and code in ("UNKNOWN", "EXECUTING")


def contains(body, eid, instance, name, status, code, limit):
    data = rows(body)
    return (len(data) <= limit and all(x["jobName"] == name and x["exitCode"] == code for x in data)
            and sum(x["id"] == eid for x in data) == 1
            and any(x["id"] == eid and x["jobId"] == instance and x["status"] == status for x in data))


def ordered(body, name, limit):
    return ([x["id"] for x in rows(body)] == [24, 23][:limit] and
            all(x["jobName"] == name and x["jobId"] == 23 and x["exitCode"] == "FAILED"
                for x in rows(body)))


csv_path = P / anchors["csv"]["path"]
people = [r.split(",") for r in csv_path.read_text().splitlines()]
first_rows = [[v.upper() for v in row] for row in people if row[1].startswith("D")]
second_rows = [[v.lower() for v in row] for row in people if row[1].startswith("To")]

predicates = {
    "ready": ready, "acceptedResource": accepted_resource, "confirmedFailure": confirmed_failure,
    "sameCompleted": lambda n, expected, s, c: n == expected and completed(s, c),
    "canTrack": lambda mode, s, c: completed(s, c) or retry(mode, s, c),
    "completed": completed, "canRetry": retry,
    "failedState": lambda s, c: s == "FAILED" and c == "FAILED",
    "equal": lambda x, y: x == y, "different": lambda x, y: x != y,
    "sameExecution": lambda *ids: ids[:3] == ids[3:],
    "sameFailure": lambda *a: a[:3] == a[3:6] and a[6:] == ("FAILED", "FAILED"),
    "present": lambda x: x is not None, "empty": lambda x: x == [],
    "containsExecution": contains, "orderedFailed": ordered,
    "matchesD": lambda x: x == first_rows,
    "matchesTo": lambda x, y: x == first_rows and y == x + second_rows,
    "onlyPerson": lambda body: names(body) == ["personJob"]
}

def check_structure(b):
    key = b["id"].split(".")[-1]
    c = accepted[key]
    assert b["classification"] == c["class"] and b["goal"] == c["reason"]
    assert b["requires"] and b["constraints"] and b["scenarios"]
    assert b["requires"][0]["condition"]["predicate"] == "ready"
    assert b["requires"][0]["condition"]["args"][1] == {"literal": key}
    assert b["requires"][0]["ifFalse"] == "BLOCKED"
    nodes = indexed([x for x in objects(b["flow"]) if "id" in x and "kind" in x])
    ops_used = [n["endpointRef"] for n in nodes.values() if n["kind"] == "CALL"]
    assert ops_used == c["operations"]
    assert all(ops[k]["scope"] == "CORE" for k in ops_used)
    assert set(b["constraints"][0]["enforcedBy"]) <= nodes.keys()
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
                if key == "discover" and i == "submit":
                    assert node["with"]["body"]["fields"][0]["value"] == {"ref": "$steps.choose.result.name"}
                if key == "history" and i == "history":
                    for field in ("jobName", "exitCode"):
                        assert node["with"]["query"][field] == {"ref": "$calls.submit.outputs." + field}
                assert node["route"] in d["routes"]
                req = node["with"]
                assert req["headers"]["Accept"] == {"literal": "application/hal+json"}
                for loc in ("path", "query"):
                    params = {x["name"]: x for x in d["inputs"] if x["location"] == loc.upper()}
                    assert {n for n, p in params.items() if p["required"]} <= req[loc].keys() <= params.keys()
                if d["method"] == "POST":
                    assert req["headers"]["Content-Type"] == {"literal": "application/json"}
                    fs = req["body"]["fields"]
                    assert len(fs) == 3 and {x["pointer"] for x in fs} == {"/name", "/properties", "/asynchronous"}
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
                scope.update("$steps." + i + ".result." + x for x in node["result"])
            elif k == "DECISION":
                refs(node["condition"], scope)
                path(node["then"], scope)
                path(node["else"], scope)
            elif k == "LOOP":
                refs(node["over"], scope)
                assert node["over"]["transform"] == "readDelaysMs" and node["mode"] == "SEQUENTIAL"
                assert node["onItemFailure"] == "PROPAGATE_FAILURE" and node["onEmpty"] == "BLOCKED"
                path(node["body"], scope | {"$loop." + i + ".item"})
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
    trace, probes, delays, reached_nodes = [], [], [], []
    events = fx["events"]

    def value(o):
        if "literal" in o:
            return o["literal"]
        if "ref" in o:
            return ctx[o["ref"]]
        args = [value(x) for x in o["args"]]
        if "transform" in o:
            assert o["transform"] == "readDelaysMs"
            return [0, 250, 250] if args[0] else [0]
        return predicates[o["predicate"]](*args)

    def action(node):
        data = {k: value(v) for k, v in node["with"].items()}
        t, i = node["target"], node["id"]
        if t == "writerSnapshot":
            probes.append(i)
            return {"rows": copy.deepcopy(fixtures["probes"][fx["probes"][i]])}
        if t == "uniqueRegistration":
            n = data["target"]
            return {"name": n if names(data["response"]).count(n) == 1 else None}
        if t == "uniqueFailed":
            records = rows(data["response"])
            if len(records) == 1:
                row = records[0]
                if (row["jobName"] == data["name"] and row["exitCode"] == "FAILED" and
                        row["id"] == data["expectedId"] and row["jobId"] == data["expectedInstance"]):
                    return {"id": row["id"], "jobId": row["jobId"]}
            return {"id": None, "jobId": None}
        assert t == "boundedDelay"
        delays.append(data["milliseconds"])
        return {}

    def invoke(node, iteration):
        i, e = node["id"], defs[node["endpointRef"]]
        req = node["with"]
        path = node["route"]
        for name, v in req["path"].items():
            assert long_id(value(v))
            path = path.replace("{" + name + "}", str(value(v)))
        actual = {"method": e["method"], "path": path,
                  "query": {k: value(v) for k, v in req["query"].items()}}
        if "body" in req:
            actual["body"] = {x["pointer"][1:]: value(x["value"]) for x in req["body"]["fields"]}
        event = events[len(trace)]
        assert i == event["call"]
        assert json.dumps(actual, sort_keys=True) == json.dumps(fixtures["requests"][event["request"]], sort_keys=True), actual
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
                if field["id"] == "apiError":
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
            if kind == "LOOP":
                for index, item in enumerate(value(n["over"])):
                    ctx["$loop." + i + ".item"] = item
                    result = walk(n["body"], (i, index))
                    if result:
                        break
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
        status = ("BUSINESS_FAILURE" if last.get("status") in (400, 404, 409) or
                  last.get("body", {}).get("jobExecution", {}).get("exitCode") == "FAILED" else "UNKNOWN")
    assert expect["business"] == status
    raw = [t["raw"] or {} for t in trace]
    assert [r.get("status") for r in raw] == expect["httpStatuses"]
    observed = [r.get("body", {}).get("jobExecution", {}).get("id") for r in raw]
    assert [v for v in observed if long_id(v)] == expect["retainedExecutionIds"]
    reached = [t["id"] for t in trace]
    assert reached == expect["httpCallSequence"] and len(events) == len(trace)
    assert reached_nodes == scenario["flowRefs"]
    assert [c for c in calls if c not in reached] == expect["skippedCalls"]
    assert set(probes) == set(fx["probes"])
    assert all(t["raw"] == fixtures["responses"][e["response"]] for t, e in zip(trace, events))
    assert len({(t["id"], t["iteration"]) for t in trace}) == len(trace)
    if b["id"] == "behavior.track":
        assert delays == [0, 250, 250][:reached.count("detail")]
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
    def change(target, path, value):
        for k in path[:-1]:
            target = target[k]
        assert target[path[-1]] != value, path
        target[path[-1]] = value

    trials = [
        ("track", "detail", ["with", "path", "id", "ref"], "$calls.submit.outputs.jobId"),
        ("track", "detail", ["route"], "/jobs/{jobName}"),
        ("track", "complete", ["result", "callTrace", "mode"], "LAST_ONLY"),
        ("track", "poll", ["over", "args", 0], {"literal": False}),
        ("history", "history", ["with", "query", "exitCode"], {"literal": "FAILED"}),
        ("inspect", "detail", ["with", "path", "id", "ref"], "$steps.select.result.jobId"),
        ("discover", "submit", ["with", "body", "fields", 0, "value", "ref"], "$behavior.inputs.jobName"),
        ("contrast", "second", ["with", "body", "fields", 2, "value", "literal", "upperCase"], "true"),
        ("discover", "submit", ["resultHandling", "cases", 1, "control", "kind"], "NEXT"),
    ]
    for key, step, path, value in trials:
        b = copy.deepcopy(behaviors["behavior." + key])
        node = next(o for o in objects(b["flow"]) if o.get("id") == step)
        change(node, path, value)
        try:
            run(b)
        except AssertionError:
            continue
        raise AssertionError(("undetected mutation", key, step))
    print("Rejected mutations:", len(trials))


if __name__ == "__main__":
    baseline()
    count = pos = 0
    for b in behaviors.values():
        n, p = run(b)
        print(b["id"], n, "cases,", p, "positive")
        count += n
        pos += p
    mutations()
    print("PASS:", count, "offline scenarios,", pos, "positive. No live HTTP or Java tests.")
