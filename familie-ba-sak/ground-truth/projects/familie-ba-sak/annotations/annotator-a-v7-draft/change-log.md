# Change log

Status: `ANNOTATOR_A_V7_DRAFT_PENDING_INDEPENDENT_REVIEW`

- Regenerated Operation (228), Mutation (368), and Interaction (283) Census twice; byte hashes were stable across runs.
- Built V7 only from the current `src` tree and the permitted Ground Truth specification, prompt, and tools; prior annotation directories were not used.
- Added 16 source-calibrated Behaviors with 16 Scenarios and 23 Transitions for the requested regression flows.
- Reconciled the Journalfør call chain from task `doTask` through `StegService` and the step implementation to both task persistence and the journal transport.
- Distinguished `IverksettMotOppdragTask.doTask` from `onCompletion` and retained their separate persistent-task outcomes.
- Recognized Kotlin implicit receivers (`apply`/`let`/`also`), JPA dirty checking, and repository-backed collection/entity changes.
- Merged wrapper and transport candidates by `semanticBoundaryKey`; all contributing scanner identities remain in `censusRefs`.
- Replaced provisional external target labels with source-declared service names or Kafka topic constants.
- Rewrote homogeneous adjudication/result prose after Validator template-similarity warnings.
- Converted non-calibrated production scope from premature `TECHNICAL_ONLY`/`EXCLUDED` claims to schema-valid `UNKNOWN_CONFIRMED`/`UNRESOLVED` records.
- Preserved every unresolved reachability, state-semantics, Interaction-usage, or Operation-scope decision in `review-queue.yaml` and kept all machine review states `UNREVIEWED`.
