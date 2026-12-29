# Annotator A validation report

Status: `ANNOTATOR_A_VERIFIED` (not final Gold).

## Required validator

Command:

```text
python3 ground-truth/tools/validate_ground_truth.py \
  ground-truth/projects/familie-ba-sak/annotations/annotator-a/behaviors
```

Result:

```text
Validation passed: 18 Ground Truth behavior file(s), 0 error(s).
```

## Counts

- Operations: 217
  - BEHAVIOR_TRIGGER: 96
  - SUPPORTING_OPERATION: 20
  - PURE_READ: 69
  - TECHNICAL_ONLY: 32
  - UNKNOWN_CONFIRMED: 0
- State mutations: 64
- Outbound interactions: 119
- Behaviors: 18
- Scenarios: 22
- Transitions: 31

## Checks

- State-continuity errors: 0
- Wildcard or unresolved states in behavior transitions: 0
- Missing scenario initial states: 0
- Missing scenario final states: 0
- Equal from/to pseudo-transitions: 0
- Behaviors without a real transition: 0
- Evidence paths outside `src/`: 0
- Missing evidence files: 0
- Missing evidence symbols in behavior and census files: 0
- Missing operation references: 0
- Forbidden evaluation-artifact references in behavior evidence: 0
- Unclassified or otherwise undisposed operation entries: 0
- Undisposed state-mutation entries: 0
- Undisposed interaction entries: 0

The behavior-format validator accepts `review.status: VERIFIED`; every behavior additionally carries `review.annotationStatus: ANNOTATOR_A_VERIFIED`. No behavior is marked `GOLD`.

## UNKNOWN and exclusions

Remote authoritative final states are `UNKNOWN` from this projects calling-side source and are not represented as transitions. Runtime activation of profile, feature-toggle, and scheduled branches is also `UNKNOWN` within the fixed-source boundary. Generic request-dependent updates whose concrete endpoints cannot be fixed from source were recorded in the state-mutation census and excluded from verified behavior transitions.

## Isolation attestation

Only the six permitted input locations and `src/` were read. No prohibited Business Behavior source, extraction material, historical prompt/report, prior generated result, or evaluation candidate was read or used.

