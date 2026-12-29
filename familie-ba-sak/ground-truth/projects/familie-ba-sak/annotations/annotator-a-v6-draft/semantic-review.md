# Semantic self-review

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
