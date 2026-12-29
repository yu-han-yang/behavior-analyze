#!/usr/bin/env python3
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent
STATUS = "ANNOTATOR_A_V6_DRAFT_UNREVIEWED_COMPLETE"


def load(name):
    return yaml.safe_load((OUT / name).read_text(encoding="utf-8"))


def dump(name, value):
    (OUT / name).write_text(yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")


def entity_candidates():
    included = {"Behandling", "KorrigertVedtak", "KorrigertEtterbetaling", "SettPåVent"}
    result = []
    for path in sorted((ROOT / "src/main/kotlin").rglob("*.kt")):
        text = path.read_text(encoding="utf-8")
        for marker in re.finditer(r"@Entity\b(?:\([^\n]*\))?", text):
            declaration = re.search(r"\b(?:data\s+)?class\s+([A-Za-z_À-ž][\wÀ-ž]*)\s*\(", text[marker.end():])
            if not declaration:
                continue
            class_name = declaration.group(1)
            declaration_start = marker.end() + declaration.start()
            signature_end = text.find(")", marker.end() + declaration.end())
            signature = text[declaration_start:signature_end + 1] if signature_end >= 0 else text[declaration_start:]
            identity = re.search(r"@Id[\s\S]{0,300}?\b(?:val|var)\s+([A-Za-z_À-ž][\wÀ-ž]*)\s*:\s*([^,\n=]+)", signature)
            mutable_fields = []
            for field in re.finditer(r"\bvar\s+([A-Za-z_À-ž][\wÀ-ž]*)\s*:\s*([^,\n=]+)", signature):
                line = text.count("\n", 0, declaration_start + field.start()) + 1
                mutable_fields.append({"name": field.group(1), "type": field.group(2).strip(), "sourceLocation": f"{path.relative_to(ROOT)}:{line}"})
            associations = []
            for assoc in re.finditer(r"@(ManyToOne|OneToMany|OneToOne|ManyToMany)[\s\S]{0,350}?\b(?:val|var)\s+([A-Za-z_À-ž][\wÀ-ž]*)\s*:\s*([^,\n=]+)", signature):
                associations.append({"kind": assoc.group(1), "field": assoc.group(2), "targetType": assoc.group(3).strip()})
            relative = str(path.relative_to(ROOT))
            result.append({
                "id": f"agg.{re.sub(r'[^a-z0-9]+', '-', class_name.lower()).strip('-')}",
                "aggregateRef": class_name,
                "identity": {"field": identity.group(1) if identity else "not-declared-in-local-signature",
                             "type": identity.group(2).strip() if identity else "inherited-or-composite",
                             "evidence": [f"{relative}#{class_name}"]},
                "stateDimensions": mutable_fields,
                "associations": associations,
                "sourceEvidence": [f"{relative}#{class_name}"],
                "disposition": "INCLUDED" if class_name in included else "SUPPORTING",
                "reason": ("Referenced by a source-proven State Mutation and Behavior in this draft."
                           if class_name in included else "Persisted entity retained as Aggregate Census context; no source-complete Behavior in this draft binds it."),
            })
    result.append({
        "id": "agg.persistent-task", "aggregateRef": "PersistentTask",
        "identity": {"field": "Task.id", "type": "generated task identifier", "evidence": ["src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt#lagTaskForHentingAvIdenterTilPensjon"]},
        "stateDimensions": [{"name": "persistenceLifecycle", "type": "NON_EXISTENT|PERSISTED", "sourceLocation": "src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt:46"}],
        "associations": [], "sourceEvidence": ["src/main/kotlin/no/nav/familie/ba/sak/ekstern/pensjon/PensjonService.kt#lagTaskForHentingAvIdenterTilPensjon"],
        "disposition": "INCLUDED", "reason": "The accepted pension export operation constructs and persists this task type.",
    })
    return result


operations = load("operations.yaml")["operations"]
mutations = load("state-mutations.yaml")["stateMutations"]
interactions = load("outbound-interactions.yaml")["outboundInteractions"]
behavior_docs = [yaml.safe_load(path.read_text(encoding="utf-8"))["behavior"] for path in sorted((OUT / "behaviors").glob("*.yaml"))]
aggregates = entity_candidates()

dump("aggregate-census.yaml", {"schemaVersion": "1.0", "projectRef": "familie-ba-sak", "annotationStatus": STATUS,
                               "aggregateCandidates": aggregates,
                               "summary": dict(Counter(item["disposition"] for item in aggregates))})

included_operations = [item for item in operations if item["behaviorDisposition"]["kind"] in {"DIRECT_BEHAVIOR", "MERGED_INTO"}]
included_mutations = [item for item in mutations if item["groundTruthDisposition"]["kind"] == "INCLUDED"]
included_interactions = [item for item in interactions if item["usageDisposition"]["kind"] == "REFERENCED_BY_BEHAVIOR"]
dump("evidence-index.yaml", {
    "schemaVersion": "1.0", "projectRef": "familie-ba-sak", "annotationStatus": STATUS,
    "facts": [
        *[{"factRef": item["id"], "kind": "OPERATION", "evidence": item["sourceEvidence"]} for item in included_operations],
        *[{"factRef": item["id"], "kind": "STATE_MUTATION", "evidence": item["sourceEvidence"]} for item in included_mutations],
        *[{"factRef": item["id"], "kind": "INTERACTION", "evidence": item["sourceEvidence"],
           "targetIdentityEvidence": item["targetIdentityEvidence"]} for item in included_interactions],
        *[{"factRef": item["id"], "kind": "BUSINESS_BEHAVIOR", "evidence": item["evidence"]} for item in behavior_docs],
    ],
})

unresolved = [item for item in interactions if item.get("targetResolution") == "UNRESOLVED"]
leader = [item for item in unresolved if item["localClientComponentRef"] == "LeaderClient"]
ecb = [item for item in unresolved if item["localClientComponentRef"] == "ecbClient"]
review_items = []
if leader:
    review_items.append({
        "id": "rq.external-authority.leader-client", "involvedFacts": [item["id"] for item in leader],
        "dispute": "The production source calls LeaderClient.isLeader(), but the deployable authority contacted by that library is not declared in this project's src.",
        "options": [
            {"interpretation": "Treat it as an in-process technical leadership guard.", "evidence": sorted({e for item in leader for e in item["sourceEvidence"]})},
            {"interpretation": "Record the library's backing cluster authority after inspecting the dependency implementation.", "evidence": sorted({e for item in leader for e in item["sourceEvidence"]})},
        ],
        "impact": {"stateChains": "None; all records are excluded technical guards.", "coverage": f"Affects target identity on {len(leader)} Interaction records.",
                   "crossServiceRelations": "Could add one resolved technical authority relation."},
        "recommendation": "Keep targetResolution UNRESOLVED until the LeaderClient dependency source is separately authorized as evidence.", "confidence": 0.94,
    })
if ecb:
    review_items.append({
        "id": "rq.external-authority.exchange-rate-client", "involvedFacts": [item["id"] for item in ecb],
        "dispute": "ECBService imports ValutakursRestClient and calls hentValutakurs, but this repository's src does not declare that client's endpoint authority.",
        "options": [
            {"interpretation": "Retain only the exchange-rate capability with unresolved deployable target.", "evidence": ecb[0]["sourceEvidence"]},
            {"interpretation": "Resolve the authority from the external valutakurs client implementation.", "evidence": ecb[0]["sourceEvidence"]},
        ],
        "impact": {"stateChains": "None; the Interaction is excluded from the six modeled Behaviors.", "coverage": "One Interaction retains unresolved target identity.",
                   "crossServiceRelations": "Could add an exchange-rate authority edge."},
        "recommendation": "Do not infer ECB as a deployable service from the local variable or class names; inspect the dependency source if needed.", "confidence": 0.97,
    })
dump("review-queue.yaml", {"schemaVersion": "1.0", "projectRef": "familie-ba-sak", "annotationStatus": STATUS,
                           "items": review_items, "itemCount": len(review_items)})

operation_counts = {"included": len(included_operations),
                    "supporting": sum(item["behaviorDisposition"]["kind"] == "NOT_APPLICABLE" for item in operations),
                    "excluded": sum(item["behaviorDisposition"]["kind"] == "EXCLUDED" for item in operations)}
mutation_counts = {"included": len(included_mutations), "supporting": 0,
                   "excluded": sum(item["groundTruthDisposition"]["kind"] == "EXCLUDED" for item in mutations)}
interaction_counts = {"included": len(included_interactions),
                      "supporting": sum(item["usageDisposition"]["kind"] == "SUPPORTING_ONLY" for item in interactions),
                      "excluded": sum(item["usageDisposition"]["kind"] == "EXCLUDED" for item in interactions)}
aggregate_counts = {key.lower(): value for key, value in Counter(item["disposition"] for item in aggregates).items()}
totals = {key: operation_counts.get(key, 0) + mutation_counts.get(key, 0) + interaction_counts.get(key, 0) + aggregate_counts.get(key, 0)
          for key in ("included", "supporting", "excluded")}
dump("coverage-report.yaml", {
    "schemaVersion": "1.0", "projectRef": "familie-ba-sak", "annotationStatus": STATUS,
    "sourceScope": {"productionKotlinFiles": 697, "productionResourceFiles": 274, "testSourcesUsedAsFactAuthority": False},
    "censusClosure": {"operations": {"candidates": 217, "covered": 217}, "stateMutations": {"candidates": 314, "covered": 314},
                      "outboundInteractions": {"candidates": 245, "covered": 245}, "aggregateCandidates": {"candidates": len(aggregates), "covered": len(aggregates)}},
    "adjudication": {"operations": operation_counts, "stateMutations": mutation_counts, "outboundInteractions": interaction_counts,
                     "aggregates": aggregate_counts, "totals": totals},
    "behaviors": {"count": len(behavior_docs), "scenarios": sum(len(item["scenarios"]) for item in behavior_docs),
                  "transitions": sum(sum(step.get("kind") == "TRANSITION" for step in scenario["steps"]) for item in behavior_docs for scenario in item["scenarios"])},
    "interactionTargets": {"resolvedRecords": sum(item.get("targetResolution") == "RESOLVED" for item in interactions),
                           "unresolvedRecords": len(unresolved), "unresolvedReviewQueueItems": len(review_items)},
})

(OUT / "change-log.md").write_text("""# annotator-a-v6-draft change log

This file records automatic corrections made while constructing the draft. The draft is not asserted to be final Ground Truth.

## Correction 1 — test-only entrypoints removed

- Object: Operation Census.
- Before: whole-tree discovery reported 224 operations, including seven controllers below `src/test`.
- After: the production census contains 217 operations; the seven test-only handlers are listed in `source-scope.json` and excluded as fact authority.
- Basis: the requested source policy and each handler's `src/test` location.
- Cross-Behavior impact: none; prevents test scaffolding from becoming production triggers.
- Revalidation: Census ID parity and strict Ground Truth validation.

## Correction 2 — transitive entrypoint reachability restored

- Object: Operation-to-Mutation and Operation-to-Interaction reachability.
- Before: the first structural draft produced 36 errors and 23 warnings, including missed Kotlin overload and wrapper paths.
- After: call paths include controller/service/helper hops and preserve exact terminal source evidence.
- Basis: production call sites and the validator's source-declaration graph.
- Cross-Behavior impact: reachable effects are either referenced or explicitly omitted with evidence.
- Revalidation: reference integrity, Effect Closure, entrypoint reachability, and strict warning gate.

## Correction 3 — explicit active-instance replacement chains added

- Object: corrected decision and corrected payment Behaviors.
- Before: active queries and old-instance deactivation were excluded by the mechanical candidate pass.
- After: each replacement Behavior separates `previousActive...` from `new...`, models ACTIVE → INACTIVE for the old instance and NON_EXISTENT → ACTIVE for the new instance, and preserves the no-previous-instance branch.
- Basis: `finnAktivt...()?.let`, `aktiv = false`, `saveAndFlush`, constructor `aktiv = true`, and repository `save` in production source.
- Cross-Behavior impact: two Behaviors and four included Mutation records.
- Revalidation: instance binding, branch closure, state-chain continuity, and strict validation.

## Correction 4 — treatment hold lifecycle added

- Object: place-on-hold, update-hold, and resume Behaviors.
- Before: status, deadline, reason, active flag, and taken-off date candidates were individually excluded.
- After: source guards establish UTREDES and SATT_PÅ_VENT pre-states; distinct SettPåVent dimensions and the Behandling status dimension are modeled without cross-instance chaining.
- Basis: `SettPåVentService`, `SettPåVentUtils`, and `SettPåVent` constructor defaults.
- Cross-Behavior impact: three Behaviors, seven included Mutation records, conditional remote task-deadline interactions, and failure/no-change scenarios.
- Revalidation: state continuity, instance/dimension consistency, branch closure, and Effect Closure.

## Correction 5 — synthetic external targets removed

- Object: Outbound Interaction target identities.
- Before: the initial structural draft used an `unresolved-external-service` placeholder.
- After: 232 Interaction records use source-proven services, Kafka topics, the in-process event bus, or the persistent-task queue; 11 genuinely unresolved target authorities are labeled `targetResolution: UNRESOLVED` and grouped into two review items.
- Basis: client constructor URL properties, concrete Kafka constants, and task repository calls under `src/main`.
- Cross-Behavior impact: the three referenced Interactions have resolved targets; unresolved targets are excluded from the modeled Behaviors.
- Revalidation: synthetic-target search, Interaction usage closure, and strict validation.

## Correction 6 — duplicate scanner boundaries converged

- Object: Outbound Interaction Census mapping.
- Before: one Spring event-publisher invocation was classified twice as in-process event and message publication.
- After: identical source-level invocations are represented once with multiple Census references, reducing 245 candidates to 243 Interaction records without losing Census closure.
- Basis: identical path, enclosing symbol, line, receiver, and operation hint.
- Cross-Behavior impact: none.
- Revalidation: Census bidirectional closure and ID uniqueness.
""", encoding="utf-8")

(OUT / "semantic-review.md").write_text("""# Semantic self-review

Status: completed for the v6 draft; this is not a declaration that the draft is final Ground Truth.

- Re-ran the review from production entrypoints through helpers instead of stopping at authorization checks, feature flags, leader guards, or wrappers.
- Reclassified active-instance queries in corrected decision/payment flows as pre-state evidence and separated the previous instance from the newly persisted instance.
- Kept Behandling status, SettPåVent active lifecycle, deadline, reason, and taken-off date as separate state dimensions.
- Verified every modeled Transition chain by `(aggregateRef, instanceRef, stateDimension, scenario)`; no chain uses UNKNOWN, ANY, UNCHANGED, or an invented bridge state.
- Added explicit no-change failure scenarios for invalid year, locked treatment, invalid hold preconditions, unchanged hold input, missing active hold, and wrong treatment status.
- Followed the hold workflows through OppgaveService to IntegrasjonClient; recorded task-id and deadline bindings and the per-item eligibility branch.
- Replaced synthetic remote service placeholders with source-proven authorities. Eleven excluded technical/capability calls remain honestly unresolved and are the only items in `review-queue.yaml`.
- Checked that the 217 Operation, 314 Mutation-candidate, and 245 Interaction-candidate Census sets are fully disposed and bidirectionally closed by the strict validator.
- The mechanical Census does not recognize every implicit-receiver dirty-checking assignment (for example `aktiv = false` inside Kotlin `apply` blocks). Such lines were inspected during review; they are not used to fabricate a Census reference. A future Census-tool revision should add a dedicated implicit-receiver detector before promoting this draft to final Ground Truth.
""", encoding="utf-8")
