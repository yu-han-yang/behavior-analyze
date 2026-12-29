# Semantic review — calibration-v2

Status: **CALIBRATION_V2_PENDING_INDEPENDENT_REVIEW**

This is an internal source counterexample review, not the independent review gate.

- Every one of the 12 scoped cards was checked for an omitted branch.
- Every one of the 20 Behavior targets includes at least one failure or no-change partition.
- The 9 structured loops retain zero, first, middle, last, and after-all failure positions; scenario coverage explicitly separates the effect-changing positions.
- Remote interactions distinguish attempt, recovery, completed irreversible effects, and later local rollback.
- Old, new, current, queued, and loop-item identities are separate instanceRef values.
- IverksettMotOppdrag and StatusFraOppdrag model doTask and onCompletion as causally linked but transactionally separate roots.
- Dynamic deadline/time/payment fields use valueFlow expressions; finite lifecycle states use source enum/boolean values.
- Synchronous continuation is traced through create-treatment, complaint reuse, finalization/SnikeIKøen, and shelving/Ferdigstill.
- The reason-only and deadline-and-reason-change hold successes were not generated: the sole source reason is AVVENTER_DOKUMENTASJON.

Conclusion: internal semantic counterexample review completed; independent source review is still required.
