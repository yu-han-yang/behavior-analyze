#!/usr/bin/env python3
"""Check the versioned multi-CALL definitions and replay finite offline witnesses."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re

import yaml


HERE = Path(__file__).resolve().parent
GT = HERE.parent.parent
ROOT = GT.parents[2]
ABSENT = object()


def load(path):
    return yaml.load(path.read_text(), Loader=yaml.CSafeLoader)


def walk(nodes):
    for node in nodes:
        yield node
        for key in ("then", "else", "body", "onEmpty"):
            yield from walk(node.get(key, []))
        if "resultHandling" in node:
            handling = node["resultHandling"]
            for branch in [*handling["cases"], handling["default"]]:
                yield from walk(branch["flow"])


def references(value):
    if isinstance(value, dict):
        if "ref" in value:
            yield value["ref"]
        for item in value.values():
            yield from references(item)
    elif isinstance(value, list):
        for item in value:
            yield from references(item)


def endpoint_checks(node, definition, input_types, named_nodes):
    assert node["route"] in definition["routes"], node
    assert node["method"] == definition["method"]
    assert definition["review"]["extraction"] == "SOURCE_TRACED"
    assert definition["review"]["structure"] == "PASS"
    assert node["constraints"][0]["stage2Assessment"]
    binding = node["with"]
    assert set(re.findall(r"\{([^{}]+)\}", node["route"])) == set(binding["path"])
    body = binding.get("body", {})
    fields = {i["pointer"]: i["value"] for i in body.get("fields", [])}
    assert len(fields) == len(body.get("fields", []))
    body_definition = [i for i in definition["inputs"] if i["location"] == "BODY"]
    if "ref" in body:
        dto = input_types[body["ref"].split(".")[-1]]
        assert dto in {"RestJournalføring", "RestEndretUtbetalingAndel"}, (node["id"], dto)
        assert any(dto in str(i.get("type", "")) or dto in str(i.get("evidence", "")) for i in body_definition) or (
            node["id"] in {"archiveIncoming", "fillDraft"} and body_definition
        ), node["id"]
    allowed = {i.get("pointer", "/" + i.get("name", "")) for i in body_definition}
    if node["id"] == "recordRecovery":
        allowed |= {"/valg", "/begrunnelse"}
        assert set(fields) == {"/valg", "/begrunnelse"}
    assert set(fields) <= allowed, (node["id"], set(fields) - allowed)
    assert (not body_definition and not body) or body or all(
        i["required"] is not True for i in body_definition
    ), node["id"]
    for param in definition["inputs"]:
        location = param["location"].lower()
        if location == "header":
            location = "headers"
        if location == "body":
            if "ref" in body:
                continue
            pointer = param.get("pointer", "/" + param.get("name", ""))
            if pointer in ("", "/request", "/henleggInfo", "/restBeslutningPåVedtak"):
                if param["required"] is True:
                    assert body, (node["id"], param)
                continue
            value = fields.get(pointer, ABSENT)
        else:
            value = binding.get(location, {}).get(param.get("name"), ABSENT)
        if param["required"] is True:
            assert value is not ABSENT, (node["id"], param["id"])
        if value is not ABSENT and "ref" in value and param.get("type") in ("Long", "String"):
            parts = value["ref"].split(".")
            if parts[0] == "$steps":
                supplied = named_nodes[parts[1]]["result"][parts[3]]["type"]
            else:
                supplied = input_types[parts[2]]
            assert supplied == param["type"], (node["id"], param["id"], supplied)
    declared_headers = {i["name"] for i in definition["inputs"] if i["location"] == "HEADER"}
    assert set(binding["headers"]) <= declared_headers


# Controlled witnesses. These are typed fixture values, not HTTP responses captured from Spring.
INPUTS = {
    "caseworker": "fixture-caseworker", "approver": "fixture-approver",
    "behandlingId": 101, "resumeTarget": 101, "fagsakId": 211,
    "adjust": False, "pauseDeadline": "2026-11-17", "pauseReason": "AVVENTER_DOKUMENTASJON",
    "adjustDeadline": "2026-11-20", "adjustReason": "AVVENTER_DOKUMENTASJON",
    "applicantIdent": "fixture-applicant", "receivedDate": "2026-11-16",
    "unit": "9999", "justification": "fixture-justification",
    "evaluationDate": "2026-11-16", "expectedMonthlyPayment": 1000,
    "journalpostId": "1234", "oppgaveId": "5678",
    "journalRequest": {
        "avsender": {"navn": "Fixture Applicant", "id": "fixture-applicant"},
        "bruker": {"navn": "Fixture Applicant", "id": "fixture-applicant"},
        "datoMottatt": "2026-11-06T12:00:00", "journalpostTittel": "Søknad om ordinær barnetrygd",
        "kategori": "NASJONAL", "underkategori": "ORDINÆR", "knyttTilFagsak": True,
        "opprettOgKnyttTilNyBehandling": True, "tilknyttedeBehandlingIder": [],
        "dokumenter": [{"dokumentTittel": "Søknad om barnetrygd", "brevkode": "mock",
                        "dokumentInfoId": "1", "logiskeVedlegg": [], "eksisterendeLogiskeVedlegg": []}],
        "navIdent": "fixture-nav", "nyBehandlingstype": "FØRSTEGANGSBEHANDLING",
        "nyBehandlingsårsak": "SØKNAD", "fagsakType": "NORMAL",
    },
    "application": {
        "underkategori": "ORDINÆR", "søkerMedOpplysninger": {"ident": "fixture-applicant"},
        "barnaMedOpplysninger": [{"ident": "fixture-child"}], "endringAvOpplysningerBegrunnelse": "",
    },
    "adjustment": {"id": None, "personIdent": "fixture-child", "prosent": 0,
                   "fom": "2021-01", "tom": "2021-06", "årsak": "DELT_BOSTED",
                   "avtaletidspunktDeltBosted": "2021-01-01", "søknadstidspunkt": "2021-01-02",
                   "begrunnelse": "fixture-shared-residence", "erTilknyttetAndeler": True},
}
TEST_IDENTITIES = {
    "fixture-caseworker": ("fixture-worker-nav", {"SAKSBEHANDLER"}),
    "fixture-approver": ("fixture-approver-nav", {"BESLUTTER"}),
    "fixture-same-caseworker": ("fixture-worker-nav", {"BESLUTTER"}),
    "fixture-system": ("fixture-system-fallback", {"SYSTEM"}),
}
CREATED = {"behandlingId": 101, "status": "UTREDES", "steg": "REGISTRERE_SØKNAD"}
ASSESSMENT = {**CREATED, "steg": "VILKÅRSVURDERING"}
RESULT = {**CREATED, "steg": "VURDER_TILBAKEKREVING",
          "utbetalingsperioder": [{"periodeFom": "2026-11-01", "periodeTom": "2026-11-30", "utbetaltPerMnd": 1000}]}
OUTPUTS = {
    "getOrCreateCase": {"response": {"id": 211, "søkerFødselsnummer": "fixture-applicant"}},
    "createTreatment": {"response": CREATED},
    "createOnKnownCase": {"treatmentId": 101},
    "readKnownCase": {"response": {"fagsakId": 211, "behandlinger": [88, 101]}},
    "submit": {"response": {**CREATED, "status": "FATTER_VEDTAK", "steg": "BESLUTTE_VEDTAK"}},
    "decide": {"response": {**CREATED, "status": "IVERKSETTER_VEDTAK", "steg": "IVERKSETT_MOT_OPPDRAG"}},
    "archiveIncoming": {"caseId": "211"},
    "verifyArchivedCase": {"response": {"fagsakId": 211, "status": "OPPRETTET", "activeStep": "REGISTRERE_SØKNAD"}},
    "createForRegistration": {"response": CREATED},
    "registerApplication": {"response": ASSESSMENT},
    "validateEligibility": {"response": {**CREATED, "steg": "BEHANDLINGSRESULTAT"}},
    "deriveResult": {"response": RESULT}, "deriveForRecovery": {"response": RESULT},
    "recordRecovery": {"response": {**CREATED, "steg": "SEND_TIL_BESLUTTER",
                                    "tilbakekreving": {"valg": "IGNORER_TILBAKEKREVING",
                                                      "begrunnelse": INPUTS["justification"]}}},
    "createDraft": {"response": {**CREATED, "endretUtbetalingAndeler": [{"id": 301, "fom": None, "tom": None}]}},
    "fillDraft": {"response": {**CREATED, "endretUtbetalingAndeler": [{**INPUTS["adjustment"], "id": 301}]}},
    "dismiss": {"response": {**CREATED, "status": "AVSLUTTET", "steg": "BEHANDLING_AVSLUTTET",
                             "resultat": "HENLAGT_FEILAKTIG_OPPRETTET"}},
    "readDismissalLog": {"response": ["HENLEGG_BEHANDLING"]},
}

def project(id, args):
    if id == "changeBinding":
        return args["fixture"]
    data = args["decoded"]
    if id == "caseIdentity":
        value = data.get("id")
        owner = data.get("søkerFødselsnummer")
        return {
            **({"fagsakId": value} if type(value) is int and -(1 << 63) <= value < (1 << 63) else {}),
            **({"ownerIdent": owner} if isinstance(owner, str) and owner else {}),
        }
    if id == "knownCreated":
        return {"behandlingId": data} if type(data) is int and -(1 << 63) <= data < (1 << 63) else {}
    if id == "journalCase":
        if isinstance(data, str) and re.fullmatch(r"[+-]?[0-9]+", data):
            digits = data.lstrip("+-").lstrip("0") or "0"
            if len(digits) > 19:
                return {}
            number = int(("-" if data.startswith("-") else "") + digits)
            if -(1 << 63) <= number < (1 << 63):
                return {"fagsakId": number}
        return {}
    if id == "knownCaseRead":
        return {"fagsakId": data["fagsakId"], "treatmentCount": len(data["behandlinger"]),
                "createdOnCase": args["behandlingId"] in data["behandlinger"]}
    if id == "draftId":
        blank = [v for v in data["endretUtbetalingAndeler"] if v["fom"] is None and v["tom"] is None]
        return {"behandlingId": data["behandlingId"], **({"changeId": blank[0]["id"]} if len(blank) == 1 else {})}
    if id == "filledDraft":
        matching = next((x for x in data["endretUtbetalingAndeler"] if x["id"] == args["changeId"]), {})
        return {"behandlingId": data["behandlingId"], "matchesAdjustment": all(
            matching.get(k) == v for k, v in args["fixture"].items() if k != "id"
        )}
    if id == "derivedState":
        periods = sorted(data["utbetalingsperioder"],key=lambda x: x["periodeFom"])
        date = args["evaluationDate"]
        current = next((x for x in periods if x["periodeFom"] <= date < x["periodeTom"]), None)
        upcoming = next((x for x in periods if x["periodeFom"] > date), None)
        selected = current or upcoming
        return {**data, "payable": (selected["utbetaltPerMnd"] if selected else 0) == args["expectedMonthlyPayment"]}
    if id == "recoveryRecorded":
        choice = data.get("tilbakekreving") or {}
        return {**data, **({"recoveryChoice": choice["valg"], "recoveryReason": choice["begrunnelse"]} if choice else {})}
    if id == "dismissalLog":
        return {"dismissalCount": data.count("HENLEGG_BEHANDLING"),
                "distributionCount": data.count("DISTRIBUERE_BREV")}
    assert isinstance(data, dict), (id, data)
    return data


class Replay:
    def __init__(self, fixture):
        override = fixture.get("inputs", {})
        self.inputs = {**INPUTS, **override}
        self.inputs["changes"] = [
            {"vilkaarId": 500+i, "personIdent": "fixture-child", "results": [{
                "id": 500+i, "vilkårType": ("BOR_MED_SØKER","BOSATT_I_RIKET")[i % 2],
                "resultat": "OPPFYLT", "periodeFom": "2026-09-16", "periodeTom": None,
                "begrunnelse": "fixture-eligibility", "endretAv": "fixture-worker-nav",
                "endretTidspunkt": "2026-11-16T12:00:00", "behandlingId": 101,
            }]}
            for i in range(override.get("changeCount", 1))
        ]
        self.fixture = fixture
        self.run_identity = fixture.get("runIdentity", "offline-witness")
        self.wait_snapshot = None
        self.treatment_status = "UTREDES"
        self.trace = []
        self.scope = {"$behavior": {"inputs": self.inputs}, "$calls": {}, "$steps": {}, "$loop": {}}
        self.iterations = []

    def resolve(self, reference):
        current = self.scope
        for key in reference.split("."):
            if not isinstance(current, dict) or key not in current:
                return ABSENT
            current = current[key]
        return current

    def value(self, binding):
        if isinstance(binding, dict):
            if "ref" in binding:
                value = self.resolve(binding["ref"])
                assert value is not ABSENT, binding
                return value
            if "literal" in binding:
                return binding["literal"]
            return {k: self.value(v) for k, v in binding.items()}
        if isinstance(binding, list):
            return [self.value(v) for v in binding]
        return binding

    def condition(self, condition):
        if "exists" in condition:
            return self.resolve(condition["exists"]["ref"]) is not ABSENT
        if "eq" in condition:
            a,b = condition["eq"]
            return self.value(a) == self.value(b)
        if "not" in condition:
            return not self.condition(condition["not"])
        if "all" in condition:
            return all(self.condition(x) for x in condition["all"])
        predicate = condition["predicate"]
        if predicate == "confirmedTerminalFailure":
            return self.value(condition["args"][0])["terminalFailure"]
        if predicate == "distinctAuthorizedReviewActors":
            first, second = (TEST_IDENTITIES.get(self.value(x)) for x in condition["args"])
            return bool(first and second and first[0] != second[0]
                        and first[1] & {"SAKSBEHANDLER","SYSTEM"} and "BESLUTTER" in second[1])
        raise AssertionError(condition)

    def read_wait_snapshot(self, id, args):
        row = self.wait_snapshot
        if row is None or row["behandlingId"] != args["behandlingId"]:
            return {"verified": False}
        if id != "pausedState" and row["id"] != args["waitRowId"]:
            return {"verified": False}
        if id == "resumedState":
            return {"verified": not row["active"] and row["takenOff"] and self.treatment_status == "UTREDES"}
        deadline, reason = ("pauseDeadline", "pauseReason") if id == "pausedState" else ("deadline", "reason")
        verified = row["active"] and self.treatment_status == "SATT_PÅ_VENT" and (
            row["deadline"],row["reason"]
        ) == (args[deadline],args[reason])
        return {"verified": verified, **({"waitRowId": row["id"]} if id == "pausedState" and verified else {})}

    def invoke(self, node):
        id = node["id"]
        wire = self.value(node["with"])
        index = "[" + "][".join(str(i["index"]) for i in self.iterations) + "]" if self.iterations else ""
        instance = id + index
        match = lambda key: self.fixture.get(key) in (id, instance)
        # Explicitly keep a reached record even when a response is missing.
        envelope = None
        if not match("noEnvelopeAt"):
            wait_fields = {x["pointer"]: x["value"] for x in wire.get("body", {}).get("fields", [])}
            unchanged_wait = id == "adjustWait" and self.wait_snapshot and (
                wait_fields["/frist"],wait_fields["/årsak"]
            ) == (self.wait_snapshot["deadline"],self.wait_snapshot["reason"])
            technical = match("technicalAt")
            is_failure = bool(match("failureAt") or unchanged_wait or technical)
            is_unknown = match("unknownAt") or technical
            normal_http = 201 if id == "getOrCreateCase" else 200
            status = "NOT_RETURNED" if technical else 200 if is_failure else normal_http
            business = "UNKNOWN" if is_unknown else "BUSINESS_FAILURE" if is_failure else "SUCCESS"
            failures = []
            if is_failure or match("handledFailureAt"):
                failures.append({"source": instance, "kind": "TECHNICAL" if technical else "BUSINESS",
                                 "propagation": "TERMINAL" if is_failure else "HANDLED"})
            envelope = {"terminalFailure": is_failure, "http": {"status": status},
                        "business": {"status": business}, "failures": failures,
                        "effectDisposition": [{"source": instance, "state": "UNKNOWN" if is_failure or is_unknown else "RETAINED"}]}
        if envelope and envelope["business"]["status"] == "SUCCESS":
            if id == "place":
                self.wait_snapshot = {"id": 403, "behandlingId": wire["path"]["behandlingId"],
                                      "deadline": wait_fields["/frist"], "reason": wait_fields["/årsak"],
                                      "active": True, "takenOff": False}
                self.treatment_status = "SATT_PÅ_VENT"
            if id == "adjustWait":
                self.wait_snapshot.update(deadline=wait_fields["/frist"],reason=wait_fields["/årsak"])
            if id == "resume":
                self.wait_snapshot.update(active=False,takenOff=True)
                self.treatment_status = "UTREDES"
        self.trace.append({"runId": self.run_identity, "attemptOrdinal": len(self.trace),
                           "callId": id, "iterations": list(self.iterations), "method": node["method"],
                           "route": node["route"], "endpointRef": node["endpointRef"],
                           "with": wire, "rawEnvelope": envelope})
        outputs = OUTPUTS.get(id, {}) if envelope and envelope["business"]["status"] == "SUCCESS" else {}
        if id == "getOrCreateCase" and outputs and any(k in self.fixture for k in ("caseRawId", "caseOwner")):
            response = outputs["response"]
            outputs = {"response": {
                "id": self.fixture.get("caseRawId", response["id"]),
                "søkerFødselsnummer": self.fixture.get("caseOwner", response["søkerFødselsnummer"]),
            }}
        if id == "recordRecovery" and outputs and self.fixture.get("openRecovery"):
            outputs = {"response": {**outputs["response"],"tilbakekreving": None}}
        if id == "archiveIncoming" and outputs and "journalRawId" in self.fixture:
            outputs = {"caseId": self.fixture["journalRawId"]}
        visible = {k: v for k, v in outputs.items() if id+"."+k not in self.fixture.get("missing", [])}
        scope = self.scope["$calls"]
        scope[id] = {"outputs": visible, **({"result": envelope} if envelope is not None else {})}
        handling = node["resultHandling"]
        branch = next((b for b in handling["cases"] if self.condition(b["when"])), handling["default"])
        return self.run(branch["flow"]) or (None if branch["control"]["kind"]=="NEXT" else branch["control"]["kind"])

    def run(self, nodes):
        for node in nodes:
            kind, id = node["kind"], node["id"]
            finish = None
            if kind == "CALL":
                finish = self.invoke(node)
            elif kind == "DECISION":
                finish = self.run(node["then"] if self.condition(node["condition"]) else node["else"])
            elif kind == "END":
                assert node["result"]["callTrace"] == {
                    "mode": "REACHED_PREFIX", "rawEnvelopes": "PRESERVE", "aggregate": "BY_CALL_INSTANCE",
                }
                return id
            elif kind == "ACTION":
                args = self.value(node["with"])
                if node["action"] == "READ":
                    projected = self.read_wait_snapshot(id, args)
                else:
                    projected = project(id, args)
                self.scope["$steps"][id] = {"result": {
                    k: v for k, v in projected.items()
                    if k in node["result"] and id+"."+k not in self.fixture.get("missing", [])
                }}
            elif kind == "LOOP":
                assert node["mode"] == "SEQUENTIAL"
                snapshot = list(self.value(node["over"]))
                if not snapshot:
                    finish = self.run(node["onEmpty"])
                for index, item in enumerate(snapshot):
                    self.scope["$loop"][id] = {"item": item, "index": index}
                    self.iterations.append({"loopId": id, "index": index})
                    finish = self.run(node["body"])
                    self.iterations.pop()
                    if finish:
                        break
                    for child in walk(node["body"]):
                        self.scope["$calls"].pop(child["id"], None)
                        self.scope["$steps"].pop(child["id"], None)
                self.scope["$loop"].pop(id,None)
            else:
                raise AssertionError(kind)
            if finish:
                return finish
        return None


def main():
    doc = load(HERE / "behaviors.yaml")
    mapping = load(HERE / "operation-mapping.yaml")
    evidence = load(HERE / "evidence.yaml")
    pending = load(HERE / "pending.yaml")["pending"]
    acceptance = load(GT / "reviews/stage-5-acceptance.yaml")
    for name, hash_value in mapping["sourceBaselineSha256"].items():
        assert sha256((GT / name).read_bytes()).hexdigest() == hash_value, name
    accepted = {x["definitionId"] for x in acceptance["httpCalls"] if x["acceptance"] == "PASSED" or (x["acceptance"] == "LIMITED" and "lagre-tilbakekreving" in x["definitionId"])}
    endpoints = {}
    behavior_nodes = {}
    witness_counts = Counter()
    positive_trace_counts = {}
    positive_sequences = {}
    endpoint_use = set()
    for behavior in doc["behaviors"]:
        ids = {i["id"]: i["type"] for i in behavior["inputs"]}
        flow = behavior["flow"]
        expanded = list(walk(flow))
        named = {n["id"]: n for n in expanded}
        assert len(named) == len(expanded)
        behavior_nodes[behavior["id"]] = named
        for node in expanded:
            if node["kind"] == "END":
                assert node["result"]["callTrace"] == {
                    "mode": "REACHED_PREFIX", "rawEnvelopes": "PRESERVE", "aggregate": "BY_CALL_INSTANCE",
                }
            if node["kind"] != "CALL":
                continue
            if node["id"] in {"submit", "decide"}:
                actor = "caseworker" if node["id"] == "submit" else "approver"
                assert node["with"]["headers"]["Authorization"] == {"ref": "$behavior.inputs."+actor}
            endpoint = node["endpointRef"]
            endpoint_use.add(endpoint)
            assert endpoint in accepted
            if endpoint not in endpoints:
                endpoints[endpoint] = load(GT / "endpoint-facts/definitions" / (endpoint+".yaml"))
            endpoint_checks(node,endpoints[endpoint],ids,named)
        for reference in references(flow):
            parts = reference.split(".")
            if parts[0] == "$steps":
                assert parts[3] in named[parts[1]]["result"], reference
            elif parts[0] == "$calls":
                call = named[parts[1]]
                if parts[2] == "outputs":
                    assert parts[3] in {x["id"] for x in endpoints[call["endpointRef"]]["outputs"]}, reference
            elif parts[0] == "$behavior":
                assert parts[2] in ids, reference
            elif parts[0] == "$loop":
                assert named[parts[1]]["kind"] == "LOOP", reference
            else:
                raise AssertionError(reference)
        positive = 0
        for scenario in behavior["scenarios"]:
            expected = scenario["expected"]
            assert set(scenario["flowRefs"]) <= set(named)
            model = Replay({**expected["offlineFixture"], "runIdentity": behavior["id"]+"#"+scenario["id"]})
            terminal = model.run(flow)
            sequence = [x["callId"] for x in model.trace]
            assert (terminal, sequence) == (expected["terminal"],expected["httpCallSequence"]), (
                behavior["id"],scenario["id"],terminal,sequence)
            assert not (set(sequence) & set(expected["skippedCalls"]))
            witness_counts["all"] += 1
            if len(sequence) >= 2:
                witness_counts["atLeastTwo"] += 1
                if expected["caseType"] == "POSITIVE":
                    witness_counts["successfulAtLeastTwo"] += 1
                    positive += 1
                    positive_sequences.setdefault(behavior["id"], []).append(sequence)
            for ordinal, record in enumerate(model.trace):
                assert record["runId"] == model.run_identity and record["attemptOrdinal"] == ordinal
                assert record["route"] == named[record["callId"]]["route"]
                if "behandlingId" in record["with"]["path"]:
                    assert record["with"]["path"]["behandlingId"] == 101
            assert len({(x["callId"],tuple((i["loopId"],i["index"]) for i in x["iterations"]))
                        for x in model.trace}) == len(model.trace)
            if terminal == "PROPAGATE_FAILURE":
                assert model.trace[-1]["rawEnvelope"]["failures"]
                for raw in [e["rawEnvelope"] for e in model.trace[:-1]]:
                    assert raw["effectDisposition"], scenario["id"]
            if scenario["id"] == "secondEditRejected":
                assert [x["iterations"][0]["index"] for x in model.trace] == [0,1]
                assert [x["with"]["path"]["vilkaarId"] for x in model.trace] == [500,501]
            if scenario["id"] == "existingTestAuthorization":
                assert model.trace[0]["with"]["headers"]["Authorization"] == "fixture-system"
                assert model.trace[1]["with"]["headers"]["Authorization"] == "fixture-approver"
            if scenario["id"] == "caseIdFromResponse":
                confirmed_technical = Replay({"technicalAt": "createTreatment"})
                assert confirmed_technical.run(flow) == "PROPAGATE_FAILURE"
                first, second = [x["rawEnvelope"] for x in confirmed_technical.trace]
                assert first["effectDisposition"][0]["state"] == "RETAINED"
                assert second["http"]["status"] == "NOT_RETURNED" and second["failures"][0]["kind"] == "TECHNICAL"
                downstream_absent = Replay({"noEnvelopeAt": "createTreatment"})
                assert downstream_absent.run(flow) == "createTreatmentNoEnvelope"
                assert downstream_absent.trace[0]["rawEnvelope"] == model.trace[0]["rawEnvelope"]
                assert downstream_absent.trace[1]["rawEnvelope"] is None
                handled = Replay({"handledFailureAt": "getOrCreateCase"})
                assert handled.run(flow) == terminal
                assert handled.trace[0]["rawEnvelope"]["failures"][0]["propagation"] == "HANDLED"
                assert any(x["pointer"]=="/fagsakId" and x["value"]==211
                           for x in model.trace[1]["with"]["body"]["fields"])
            if scenario["id"] == "caseReferenceNotNumeric":
                alternate = Replay({"journalRawId": "9223372036854775808"})
                assert alternate.run(flow) == terminal
                assert len(alternate.trace) == 1
                rejected = Replay({"failureAt": "archiveIncoming", "journalRawId": "211"})
                assert rejected.run(flow) == "PROPAGATE_FAILURE"
                assert rejected.resolve("$calls.archiveIncoming.outputs.caseId") is ABSENT
                assert len(rejected.trace) == 1
        assert positive, behavior["id"]
        positive_trace_counts[behavior["id"]] = positive
    for x in evidence["acceptedRelations"]:
        nodes = behavior_nodes[x["behaviorRef"]]
        assert nodes[x["fromCall"]]["kind"] == nodes[x["toCall"]]["kind"] == "CALL"
        assert x["sourceEvidence"]
        source, target = x["fromCall"], x["toCall"]
        assert any(source in path and target in path and path.index(source) < path.index(target)
                   for path in positive_sequences[x["behaviorRef"]]), x["id"]
    def check_source_anchors(o):
        if isinstance(o, dict):
            if o.get("evidenceKind") in {"PINNED_SOURCE","EXISTING_TEST_SOURCE"}:
                p = ROOT/o["path"]
                assert p.is_file() and 0<o["lines"]["start"]<=o["lines"]["end"]<=len(p.read_text().splitlines()), o
            for x in o.values():
                check_source_anchors(x)
        elif isinstance(o,list):
            for x in o:
                check_source_anchors(x)
    check_source_anchors(evidence)
    check_source_anchors(pending)
    expected_counts = mapping["counts"]
    assert len(behavior_nodes) == expected_counts["multiCallBehaviors"]
    assert len(endpoint_use) == expected_counts["distinctHttpEndpoints"]
    assert len(mapping["oldBehaviors"]) == expected_counts["legacyBehaviorsMapped"] == 141
    assert len(mapping["candidateDispositions"]) == expected_counts["oldGoalsScreened"] == 62
    assert len(mapping["sourceInventory"]) == expected_counts["sourceInventoryScreened"] == 209
    assert len(pending) == len({i["id"] for i in pending}) == expected_counts["pendingRelationships"]
    baseline_candidates = load(GT / "behavior-candidates.yaml")
    legacy = load(GT / "assembled-behaviors/behaviors.yaml")
    assert {x["definitionId"] for x in mapping["sourceInventory"]} == {
        x["definition"]["id"] for x in baseline_candidates["inventory"]
    }
    assert {x["candidateId"] for x in mapping["candidateDispositions"]} == {x["id"] for x in baseline_candidates["candidates"]}
    assert {x["legacyBehavior"] for x in mapping["oldBehaviors"]} == {x["id"] for x in legacy["behaviors"]}
    for old_map in mapping["oldBehaviors"]:
        assert {old_map["legacyBehavior"]+"#"+i["callId"] for i in old_map["legacyHttpCalls"]} == {
            i["id"] for i in acceptance["httpCalls"] if i["id"].split("#")[0] == old_map["legacyBehavior"]
        }
    assert {x["id"] for x in evidence["priorRelations"]} == {x["id"] for x in acceptance["relationships"]}
    assert len(evidence["priorRelations"]) == len(acceptance["relationships"]) == 70
    assert len(evidence["acceptedRelations"]) == expected_counts["acceptedCrossRequestRelationships"]
    print(json.dumps(dict(status="PASS",counts=expected_counts,offlineWitnesses=witness_counts,
                          supportedSuccessTraces=positive_trace_counts),ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
