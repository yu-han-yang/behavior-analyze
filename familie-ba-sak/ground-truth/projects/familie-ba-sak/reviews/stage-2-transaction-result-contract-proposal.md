# Stage 2 proposal: returning a value from a transaction block

Date: 2026-10-30  
Status: proposal only; the active DSL contract remains frozen at v0.2.6.

## Observed gap

The current `TRANSACTION` form declares its manager, propagation, scope, begin/commit/rollback behavior and body, but has no result channel. In `task.satsendring`, `AutovedtakSatsendringService.kjørBehandling(dto)` returns a `SatsendringSvar` through a transactional service call. After that call returns, `SatsendringTask.doTask` writes `resultat.melding` to `task.metadata["resultat"]`. The Endpoint definition therefore needs the service's normal return value after the actual transaction exits.

The current definition also has multiple service branches that return distinct `SatsendringSvar` values. Those branch values still require ordinary, source-backed result bindings inside the transaction body; a transaction-level result cannot bypass missing branch merges or suppress source failures.

## Possible contract shape

Consider an optional typed `TRANSACTION.result` mapping from a value already declared by the normally completed body. Make it available only after the transaction exits normally. A commit failure yields no result and propagates as a failure. The mapping must not read an unselected branch, change rollback rules, or claim a commit merely because the body returned.

## Affected definition

- `endpoint-facts/continuations/task.satsendring.yaml`

The definition stays `IN_PROGRESS` until its descendant result branches, inputs, effects and failure prefixes are reconciled. No DSL contract or runtime behavior was changed by this proposal.

## Source basis

- `src/main/kotlin/no/nav/familie/ba/sak/task/SatsendringTask.kt`, `SatsendringTask.doTask`, lines 21–27 and DTO lines 32–38.
- `src/main/kotlin/no/nav/familie/ba/sak/kjerne/autovedtak/satsendring/AutovedtakSatsendringService.kt`, `kjørBehandling`, lines 59–152.
- `dsl-contract.md`, TRANSACTION fields and transaction exit rules, lines 130–146.
