# Semantic review

Status: `ANNOTATOR_A_V7_DRAFT_PENDING_INDEPENDENT_REVIEW`

## Independent reverse checks

- Census determinism: two clean generations produced the same SHA-256 values: Operation `bd9d365748e2c97223b052017b0df5975f2d833d3706642048f27adf288025c8`, Mutation `b9006dca5df92b47290f788ecde127b894220f7798798fea3b2148a535a9869f`, Interaction `2924c3997ca49afe81732c4bb463de092a8826e72ba81044e9579ccd330fb8a7`.
- Census disposition: all 228 Operations, 368 Mutation candidates, and 283 Interaction candidates are covered. The 283 Interaction candidates converge to 121 semantic Interaction records.
- Identity: no duplicate Operation, Mutation, Interaction, Behavior, or Scenario identifiers; no duplicate semantic Interaction identity was found.
- State: every Scenario was replayed by `(aggregateRef, instanceRef, stateDimension)` and remained formally continuous. Creation uses `NON_EXISTENT`; the remaining state values are source enums, booleans, lifecycle values, or guarded conditions.
- Kotlin/JPA: the reverse review explicitly checked implicit `apply` receiver assignments for corrected decisions/payments, `also` persistence on treatment creation, and transaction-backed dirty checking where no explicit save follows the assignment.
- Tasks: `doTask` and `onCompletion` are separate entry points. The Journalfør path includes its wrapper/service/step dispatch, while Iverksett retains both conditional work in `doTask` and follow-up task creation in `onCompletion`.
- Interactions: wrapper and concrete transport observations are consolidated and retain multiple `censusRefs`; source constants resolve Kafka destinations. No placeholder target or generic success/failure template remains.
- Correlation: bindings are emitted only where request construction exposes an identifier assignment; otherwise `NO_EXPLICIT_BINDING` records the inspected request evidence.
- Exclusions: the negative classification text cites the candidate symbol, expression, and evidence. It does not use “not referenced by this Behavior” or scanner-result circularity as the exclusion reason.
- Review state: all records remain `UNREVIEWED`. The queue contains 160 unresolved Operation scopes, 276 source-reachable Mutation semantics plus 71 no-entry Mutation candidates, and 111 source-reachable Interaction usages plus 4 no-entry Interaction groups.

## Regression-flow correspondence

| Requested flow | Behavior coverage |
| --- | --- |
| Create Behandling | `create-treatment` and complaint-specific creation in `create-complaint-reassessment` |
| Klage Revurdering | `create-complaint-reassessment` |
| SettPåVent | `place-treatment-on-hold`, `update-treatment-hold`, `resume-treatment` |
| KorrigertVedtak / KorrigertEtterbetaling | save and deactivate Behaviors for each aggregate |
| Brevmottaker save/delete | `add-letter-recipient`, `remove-letter-recipient` |
| IverksettMotOppdragTask | `implement-decision-against-oppdrag`, `enqueue-post-oppdrag-follow-up` |
| JournalførVedtaksbrevTask | `journal-decision-letter` |
| FerdigstillBehandlingTask | `finalize-treatment` |
| HenleggBehandlingTask | `shelve-treatment` |

## Counterexamples and residual uncertainty

- A generic treatment status assignment appears in two source-proven semantic transitions; therefore 368 Mutation Census candidates map to 369 annotation records without duplicating a record id.
- 71 Mutation candidates and 4 Interaction groups have no proven Operation path in the conservative dispatch model. They are excluded from Behavior claims and explicitly queued; no absence-of-path result is promoted to a business fact.
- The remaining non-calibrated candidates with proven caller paths are `UNRESOLVED`, not silently converted into exclusions.
- Cross-service records assert only the local request/result observation. No remote authoritative state transition is inferred.
- This artifact is a machine-produced draft pending independent review, not final Ground Truth.
