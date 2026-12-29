# Source Fact Card calibration report

Status: `CALIBRATION_VALIDATED_NOT_GROUND_TRUTH`

Source revision: `07df01fce9192507bb9114e052e086fd794a44dc`

## Result

V7 cannot enter the Review Queue adjudication stage. This round did not generate a full V8 and did not modify the V7 annotation batch. It introduced a source-first calibration layer that must be satisfied before facts are assembled into Ground Truth 2.4 records.

The calibration set contains:

- 5 Aggregate calibrations with source-backed identity, state dimensions, and finite domain values;
- 9 bounded Source Fact Cards;
- 14 independently assembled Behavior targets (related operations may share a fact card but cannot share a Behavior boundary);
- 66 source-anchored branch facts;
- 50 observable effects;
- 60 required Scenario partitions: 32 success, 11 business failure, 6 no-op, 4 technical failure, 3 recovery, and 4 partial failure partitions.

The cards cover the named regression areas: treatment creation/reuse/refusal, complaint reassessment, treatment-theme Oppgave patching, hold placement/update/resume including scheduler entry, Oppdrag task lifecycle, two-phase decision-letter journaling, finalization, shelving, and optional previous corrected-decision/payment instances.

## Source findings that change the independent-review wording

Three review hints must not be promoted as written:

1. Journal ordering is a two-phase loop, not a per-recipient interleaving. `JournalførVedtaksbrev.utførStegOgAngiNeste` journals every recipient and fills `journalposterTilDistribusjon` at lines 74–87, then calls `lagTaskForÅDistribuereVedtaksbrev` at line 89. The second method creates the corresponding distribution tasks at lines 99–126. V7 is still wrong because it places tasks before the journal interaction, but the correct source order is “all journal calls, then all task writes.”

2. The no-payment-period Oppdrag path skips only the remote Oppdrag call. `ØkonomiService.iverksettOppdrag` returns at lines 80–85, while `IverksettMotOppdrag.utførStegOgAngiNeste` can still create an Infotrygd task and returns the next step at lines 66–79. It is an interaction no-op, not necessarily a complete Behavior no-op.

3. The current `SettPåVentÅrsak` domain contains only `AVVENTER_DOKUMENTASJON`. Consequently, a valid current-source request cannot produce “reason only” or “deadline and reason” changes. `oppdaterSettBehandlingPåVent` supports those comparisons structurally, but the current enum domain makes them unreachable; a successful update requires a changed deadline. The equal deadline/reason combination is rejected.

## Confirmed source facts

- Treatment creation has separate missing-case failure, new creation, old-active deactivation, early-step reuse/reset, late-step refusal, Infotrygd refusal, optional application info, Vedtak creation, statistics event, log, and optional exact `opprettOppgaveTask` effects.
- Complaint reassessment refuses an open treatment and the absence of a decided treatment separately; creation exceptions are caught and returned as `IkkeOpprettet(FEIL, message)`.
- Treatment-theme updates reach `OppgaveService.patchOppgaverForBehandling`; each open task is read and either remotely patched or locally marked finished. The Kotlin trailing lambda is part of the call path.
- Hold placement validates existing hold, deadline, status, and active flag before local writes. Placement/update/resume patch Gosys deadlines per eligible task. Their remote-success/local-rollback paths are three separate partial-failure partitions, not one merged lifecycle scenario.
- `IverksettMotOppdragTask.doTask` reaches `familie-oppdrag POST /oppdrag`; HTTP 409 is recovered, other exceptions propagate, and the Infotrygd task is conditional. The no-payment-period path is split into successful variants with and without that optional local task; only the remote Oppdrag interaction is skipped. `onCompletion` is a success-contingent lifecycle continuation that creates exact `statusFraOppdrag` and `sendMeldingOmOpphørTilBisys` tasks.
- Journal HTTP 409 resolves an existing journalpost by external reference. Non-409 errors propagate. Remote journal success followed by local task persistence failure is a partial failure.
- Finalization includes status validation, optional zero-payment benefit-period derivation, Fagsak `LØPENDE`/`AVSLUTTET`, shelved-instance deactivation, previous decided-treatment reactivation, Behandling `AVSLUTTET`, and final step state.
- Shelving includes already-ended and deadline early returns, withdrawn-application letter, per-task finish/unlink loops, reason-to-result mapping, shelve-step collection mutation, optional migration-info delete, and synchronous finalization.
- Saving corrected decisions/payments splits previous-active-present from absent. The explicit deactivate endpoints return null and make no state change when no active instance exists; `apply` mutations rely on transactional JPA dirty checking.

## Process fixes

The calibration validator now rejects:

- missing or non-resolvable source symbols and call edges;
- branch expressions that do not occur at their claimed source lines;
- uncovered branches or effects referenced by no assembly partition;
- missing, duplicated, or cross-assigned Scenario ownership between independently invokable Behavior targets;
- relational/wildcard state placeholders such as `CURRENT_FRIST → REQUESTED_FRIST`, including disguised `CONCRETE_*`, `SOURCE_*`, `DERIVED_*`, and `*_OR_*` labels;
- dynamic mutation values unless both sides are expressions found in the cited mutation source;
- task types not backed by the exact `TASK_STEP_TYPE` literal;
- generic locally observable results such as “call succeeds/fails”;
- Aggregate domain values not declared in the cited source type.

The conservative Kotlin source model was repaired for three V7-relevant gaps:

- trailing-lambda calls such as `patchOppgaverForBehandling(...) { ... }`;
- chained-property assignments such as `val behandling = vedtakService.hent(...).behandling`;
- comments after a trailing argument, which previously became a synthetic positional argument and broke same-class call resolution.

Regression tests pin these paths from `BehandlingController.endreBehandlingstema` to `OppgaveService.patchOppgave`, and from `JournalførVedtaksbrevTask.doTask` to both the step method and journal client.

## Validation evidence

`validate_source_fact_cards.py` result:

```text
Source Fact Card validation: 0 errors, 0 warnings
```

Source Fact Card test suite:

```text
Ran 11 tests
OK
```

Combined Source Fact Card and conservative source-model regression suite:

```text
Ran 24 tests
OK
```

The current V7 strict Ground Truth validation was also rerun:

```text
Validation failed: 552 error(s), 0 warning(s).
behaviors: 16
scenarios: 16
scenarioKinds:
  MAIN: 16
```

The earlier independent review reported 547 strict errors. The current count is 552 under the present validator; this is a validator-version/result difference, not evidence that V7 became more complete.

## Promotion gate

These cards are deliberately marked `NOT_GROUND_TRUTH`. Before a V8 candidate or human Review Queue can be produced, the remaining census must be processed through the same source-first layer, every card must be mapped to formal Operation/Mutation/Interaction/Aggregate/Behavior 2.4 records, all finite state partitions must be expanded to concrete states, and strict validation must pass without `--allow-unresolved`.
