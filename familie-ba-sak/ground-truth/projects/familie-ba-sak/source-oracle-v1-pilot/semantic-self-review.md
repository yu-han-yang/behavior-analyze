# Source Semantic Graph V1 self-refutation review

Date: 2026-09-10

This review was performed independently of merely accepting the validator result. It rechecked the shared graph, source evidence, generated paths, candidate census, transaction grouping, and review queue against the fifteen required questions.

1. **Does each Operation have exactly one shared execution graph?** Yes. There are three `operationGraphs`, one for each declared pilot root. All 20 paths reference those shared graph objects.
2. **Are any nodes, Interactions, or transaction regions Scenario-owned?** No. These records carry `operationRef`, never `scenarioRef`; paths contain references rather than copies.
3. **Does every branch edge have a source condition?** Yes. All branch edges reference one of 15 condition records. The independent count of conditionless branch edges is zero.
4. **Where does each write/transition pre-state come from?** Every one of 11 writes references at least one `preStateProof`. Proof kinds cover repository reads, entity construction/non-existence, source assignments, and value-flow from payload or remote response. Path transitions reference the write rather than inventing a separate pre-state.
5. **Is any continuity chain fabricated by copying `from`/`to`?** No. Continuity is checked by aggregate identity, instance role, state dimension, authoritative write reference, and source-backed value-flow. IDs alone do not establish continuity.
6. **Is every source Interaction represented once?** Yes. There are three unique callsite identities and zero duplicates. Client wrapper and HTTP transport are evidence for one Interaction, not two Interactions.
7. **Does Journal 409 recovery keep the real endpoint?** Yes. Recovery uses `POST /journalpost`; no `/journalpost-query` source fact exists.
8. **Are local Spring events distinct from cross-service Interactions?** Yes. Local application-event publication is modeled as a local framework/task-event effect, not as a remote Interaction.
9. **Are there singleton transaction segments?** No. The five regions contain 5, 16, 5, 14, and 15 nodes. `RETURN` and `THROW` are not transaction kinds. Runtime framework boundaries that source cannot prove remain unresolved.
10. **Is remote-success/local-failure modeled as non-rollbackable partial success?** Yes. The Oppgave local-save-failure path records durable remote `oppgaveId` creation, no local change, and `PARTIAL_FAILURE`. Journal prefix failures similarly retain earlier external effects.
11. **Do loop zero/first/middle/last partitions follow source order?** Yes. Journal recipients execute before distribution-task creation. Zero-item feasibility is explicit, and first/middle/last failure paths preserve the completed prefix for both modeled loops.
12. **Does the Review Queue contain every unprovable framework semantic?** Yes within the bounded scope. Six open items cover deep dynamic person-basis dispatch, transaction runtime behavior, external journal durability, task-framework completion, retry/idempotency, and remote-success/local-save partial success.
13. **Do author and release modes enforce the lifecycle correctly?** Yes. Author mode returns zero errors with a fully exposed queue. Release mode returns three blocking errors until independent verification exists and the queue is empty.
14. **Is there a gate beyond YAML self-consistency?** Yes. The validator re-enumerates bounded source candidates for the three exact roots and requires each candidate to be included, excluded with a source reason, or unresolved in the review queue. The computed omission count is zero.
15. **Is anything outside the three pilots claimed as covered?** No. Transitive methods are included only as evidence necessary for the three roots; the scope explicitly denies full-project enumeration and any calibration-v3 or V8 claim.

## Adversarial conclusion

No fixable violation remained after the review. The unresolved items are source/framework-evidence gaps rather than silently assumed facts, so they remain open and the lifecycle remains `PENDING_INDEPENDENT_REVIEW`. This self-review is not independent-review evidence and must not be used to enter `INDEPENDENTLY_VERIFIED`.
