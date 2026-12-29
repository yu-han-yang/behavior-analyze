# Business Behavior DSL Validation

## Result

The generated model passes the skill validator with no remaining errors or warnings.

```text
$ python3 skills/extract-business-behavior-dsl/scripts/validate_dsl.py outputs/business-behavior-dsl/business-behavior.dsl.yaml
Validation complete: 0 error(s), 0 warning(s).
```

Validated artifact: `business-behavior.dsl.yaml`

Analyzed revision: `07df01fce9192507bb9114e052e086fd794a44dc`

## Model summary

| Element | Count |
|---|---:|
| Services | 13 (1 owned, 12 external) |
| Operations | 242 |
| HTTP operations | 183 |
| Durable task handlers | 35 |
| Scheduled jobs | 17 |
| Kafka consumer/producer operations | 7 |
| Contracts | 16 |
| Aggregates | 6 |
| Interactions | 14 |
| Business behaviors | 90 |
| Outcomes | 251 |
| Concrete business/partial-failure outcomes | 161 |
| Evidence records | 288 |
| Enabled standard profiles | 19 |
| Residual implemented-but-unmodeled concerns | 3 |
| Expected-but-not-implemented capabilities | 8 |

## Automated checks passed

- Every core/profile reference resolves and all checked IDs are unique.
- Every scenario entry resolves, every required node is reachable, and every edge stays inside its scenario.
- All 14 state-change nodes reference a declared aggregate and transition.
- Cross-service nodes reference declared interactions; each interaction has a resolved target operation or source-backed target hint.
- All 90 behaviors have a trigger, service/aggregate scope, at least one concrete outcome, evidence and calibrated confidence.
- All 161 business/partial-failure outcomes identify a failing node, source discriminator, violated rule and concrete condition.
- Every enabled profile has its required aspect section and matching `ENABLED` assessment.
- Every one of the 21 standard profiles has exactly one coverage decision: 19 `ENABLED`, 1 `UNKNOWN` (`quality`) and 1 `NOT_APPLICABLE` (`custom-entrypoints`).
- The Markdown gap report is generated from the same assessment data as the YAML model.
- Deferred-profile invariants are vacuously satisfied because no profile was marked `DEFERRED`; unavailable evidence is reported as `UNKNOWN` instead.

## Manual semantic checks

- The operation inventory includes Spring MVC, Kafka, `@Scheduled` and `TaskStepBeskrivelse` boundaries rather than limiting scope to REST controllers.
- `Fagsak` creation/reuse, `Behandling` creation/step progression, manual wait/resume, two-step decision, external task assignment/completion and statistics publication are connected to declared aggregate transitions.
- Twenty-seven behaviors include explicit cross-service interaction nodes; thirteen queued behaviors include explicit durable task-creation nodes.
- Reused path identities such as `behandlingId`, `fagsakId`, `oppgaveId`, `vedtakId` and child-resource IDs have behavior bindings when repeated across a composed required workflow.
- Accepted asynchronous work is distinguished from synchronous success. Administrative per-item continuation is represented with `PARTIAL_FAILURE`, batch item policy and residual state where source evidence records partial success.
- Existing unsupported capability findings are preserved under `unsupportedExpectedCapabilities`, not mislabeled as implemented DSL gaps.
- The three residual gaps were checked against every standard profile before proposing bounded extensions.

## Confidence summary

| Confidence | Behaviors | Interpretation |
|---|---:|---|
| HIGH | 5 | Key case creation, treatment creation, core decision flow, wait lifecycle and partial-success admin flow were directly traced in current source in addition to contract/inventory evidence. |
| MEDIUM | 85 | Current source/contract entrypoints and source-linked prior workflow analysis support the behavior, but exhaustive manual tracing of every internal branch or external target is unavailable in this snapshot. |
| LOW | 0 | No behavior is based only on unsupported naming or speculative documentation. |

Evidence is entirely marked `EXTRACTED`: 279 source records, 2 documentation records, 2 coverage records, 2 configuration records, and one each for contract, test and migration evidence. Four broad inventory/config evidence records are `MEDIUM`; the remaining 284 are `HIGH`.

## Coverage interpretation

The bundled JaCoCo report records 5,234 covered and 23,847 missed lines (17.998%), plus 178 covered and 10,924 missed branches (1.603%). These figures demonstrate partial application reach only. They do not prove context-valid success, required workflow completion, outcome assertions or failure-discriminator coverage. The generated EvoMaster tests frequently assert transport/framework failures, so the DSL correctly keeps workflow and outcome coverage claims at `PARTIAL`.

## Extraction limitations and unresolved evidence

- Build descriptors and dependency locks are absent, so dependency-provided/shared task-controller endpoints are retained with OpenAPI-only evidence where project source cannot be located.
- External service implementations and authoritative OpenAPI/AsyncAPI/message schemas are absent. External target operations, domain errors, idempotency and completion guarantees therefore remain unresolved.
- Deployment YAML for NAIS/Kubernetes/Helm/Terraform is absent. Environment resources are modeled from application configuration, while replicas, regions, gateways, routes and failover remain unknown.
- Live Unleash values and targeting exports are unavailable; flag definitions and affected branches are represented, but current rollout variants are unresolved.
- No authoritative privacy retention/residency/legal-hold policy or quality/SLO/performance/compliance artifact exists in the snapshot.
- The generated OpenAPI identifies itself only as `v0` and does not carry the analyzed Git revision. Source remains authoritative where it disagrees with the contract.
- Known source/contract drift from the prior audit remains visible: `GET /api/person` models `personIdentBody` in OpenAPI while source reads a header, and auxiliary `/api/task/*` routes lack project-owned controller source.
- `NOT_CREATED` is used as an explicit pre-creation pseudo-state for aggregate creation transitions because the supplied validator requires a non-null `from` field; it does not imply a persisted domain row.

## Residual semantic coverage

The standard DSL does not losslessly preserve three implemented project-specific semantic shapes:

1. Effective-dated timeline algebra and segment provenance (`x-timeline-algebra`).
2. Localized legal-document composition across periods, reasons, templates and recipients (`x-document-composition`).
3. Complete vendor-specific Prosesstask property/sequence/engine-state semantics (`x-prosesstask`).

The full source facts, impacts, priorities and recommended actions are in `business-behavior-gaps.md` and `modelAssessment.unmodeledContent`.
