# Validation report — calibration-v2

Status: **CALIBRATION_V2_PENDING_INDEPENDENT_REVIEW**

## Result

- V2 validator `--strict`: 0 errors, 0 warnings, 0 unresolved.
- V2 validator `--fail-on-warnings`: 0 errors, 0 warnings.
- V2 tests: 61 passed.
- Original Source Fact Card tests: 11 passed.
- Generation infrastructure tests: 13 passed.
- Total automated tests: 85 passed.
- Python AST/syntax check: passed.
- YAML parse check: passed for all 5 YAML outputs.
- ID, reference, source-evidence, transaction coverage, state-chain continuity, and Scenario effect-signature checks: passed through the strict V2 validator.

## Artifact counts

- sourceFactCards: 12
- behaviorTargets: 20
- scenarios: 106
- scenarioCategories: {'ALTERNATIVE': 14, 'BUSINESS_FAILURE': 15, 'EARLY_RETURN': 1, 'MAIN': 28, 'NO_OP': 6, 'NO_REMOTE': 1, 'PARTIAL_FAILURE': 14, 'RECOVERY': 3, 'RETRY': 1, 'TECHNICAL_FAILURE': 23}
- aggregates: 13
- aggregateReads: 13
- aggregateWrites: 87
- interactions: 107
- transactionSegments: 320
- loops: 9
- reviewQueue: 0

## Gate

This is not Ground Truth and does not authorize full V8 generation. Independent source review remains required.
