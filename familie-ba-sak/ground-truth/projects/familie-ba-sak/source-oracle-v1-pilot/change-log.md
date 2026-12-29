# Source Semantic Graph V1 pilot change log

Date: 2026-09-10

## Added specification

- `ground-truth/spec/source-semantic-graph-design-v1.md`: dependency direction, identity rules, graph/path separation, transaction, loop, interaction, census, lifecycle, and review model.
- `ground-truth/spec/source-semantic-graph-format-v1.yaml`: executable V1 field contract and lifecycle state machine.

## Added implementation and tests

- `ground-truth/tools/build_source_semantic_graph_v1.py`: bounded candidate extraction and deterministic construction of the three-pilot bundle.
- `ground-truth/tools/validate_source_semantic_graph_v1.py`: Graph→Source and Source→Graph closure, stable identity, path adjacency, pre-state, interaction, loop, transaction, census, review-queue, and author/release validation.
- `ground-truth/tools/tests/test_source_semantic_graph_v1.py`: 18 required negative cases, a valid fixture, and three source-level pilot regressions.

## Added pilot artifacts

- `source-scope.yaml`: exact roots, exclusions, isolation statement, lifecycle, and before/after protected hashes.
- `extracted-source-facts.yaml`: 51 bounded source candidates generated from source snippets.
- `manual-adjudications.yaml`: explicit disposition for every candidate.
- `source-semantic-graph.yaml`: authoritative merged graph for exactly three operations.
- `scenario-paths.yaml`: 20 paths projected by reference from the shared graph.
- `review-queue.yaml`: six unresolved source/framework questions.
- `validation-report.md`: computed counts, semantic gates, commands, results, and hash audit.
- `semantic-self-review.md`: required fifteen-question adversarial audit.
- `change-log.md`: this change inventory.

## Deliberately unchanged and not produced

- No file under `src/`, `calibration-v2/`, `annotations/`, or the existing V1/V2 schema-validator-test set was modified.
- No existing V1/V2 artifact was overwritten.
- No Business Behavior, full calibration-v3, or V8 artifact was generated.
- No Git commit was created.

## Lifecycle

The bundle is intentionally `PENDING_INDEPENDENT_REVIEW`. Open questions were retained rather than promoted to source-proven facts.
