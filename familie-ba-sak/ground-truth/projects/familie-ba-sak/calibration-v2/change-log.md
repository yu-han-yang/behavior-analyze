# calibration-v2 change log

Status: **CALIBRATION_V2_PENDING_INDEPENDENT_REVIEW**

## Initial construction

- Built 12 source-only cards in the prescribed controlled scope.
- Split Journal POST from conflict recovery query; split the two statistics publisher operations by correlation.
- Split doTask from onCompletion for both Oppdrag task lifecycles.
- Distinguished repository save, saveAndFlush, delete, `apply { aktiv = false }`, and dirty checking for corrected records.
- Added explicit partial-failure partitions for remote success followed by local failure.
- Added structured loop facts for theme patch, hold/resume, journal phases, auto-resume, and shelving.

## Automatic correction ledger

- Strict validation pass 1: corrected Task-type evidence from a constant reference to the source string declaration for `statusFraOppdrag`.
- Strict validation pass 1: changed the shelving deadline-guard path from NO_OP to successful early return because it performs an observable remote Oppgave read.
- Semantic counterexample pass: added concrete Scenario loop bindings for zero/first/middle/after-all progress.
- Independent artifact audit: added a concrete LAST_ITEM failure binding after confirming two prior remote task updates remain non-rollbackable.
- Semantic counterexample pass: linked the Journal 409 POST to its distinct recovery query Interaction and marked conflict attempts as creating no new remote effect.
- Impact: effect signatures were regenerated; no new Cartesian product was introduced and no controlled flow was added.
- Verification after correction: strict validator, fail-on-warnings validator, V2 tests, V1 tests, generation-infrastructure tests, Python syntax, and YAML parsing.

No previous calibration or annotator artifact was used as input.
