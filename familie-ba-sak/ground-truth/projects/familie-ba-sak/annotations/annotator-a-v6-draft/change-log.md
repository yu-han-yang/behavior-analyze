# annotator-a-v6-draft change log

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
