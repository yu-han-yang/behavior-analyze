# Source Semantic Graph V1 validation report

Date: 2026-09-10

Lifecycle: `PENDING_INDEPENDENT_REVIEW`

Construction isolation: `NOT_CONTAMINATED`. No Business Behavior artifact, annotation content, extraction skill, evaluated-system output, historical V1-V7 annotation, calibration-v3, or V8 artifact was read or used. Calibration-v2 was used only for defect reproduction and negative-regression design.

## Scope and computed statistics

The authoritative bundle covers exactly three pilot operations. Counts below are computed from the generated YAML, not hand-entered acceptance values.

| Pilot operation | Nodes | Edges | Conditions/branches | Reads | Writes | Interactions | Transaction regions | Loops | Paths | Unresolved candidates | Review items |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `BehandlingController#opprettBehandling` | 21 | 23 | 6 | 1 | 6 | 0 | 2 | 0 | 6 | 7 | 2 |
| `JournalførVedtaksbrevTask#doTask` | 19 | 23 | 6 | 1 | 3 | 2 | 2 | 2 | 10 | 3 | 2 |
| `OpprettOppgaveTask#doTask` | 15 | 15 | 3 | 1 | 2 | 1 | 1 | 0 | 4 | 0 | 2 |

The per-operation candidate counts are references and may share a source candidate across operations. The authoritative unique SOURCE→Graph census is: 51 total, 38 included, 3 excluded with a source reason, 10 unresolved in the review queue, and 0 omitted.

Shared-graph totals: 3 operations, 55 nodes, 61 edges, 15 conditions, 3 reads, 11 writes, 3 interactions, 5 transaction regions, 2 loops, 2 framework facts, 20 scenario paths, and 6 review items.

## Semantic gates

- Interaction identity duplicates: 0. The three authoritative interactions are `POST /arkiv/v4`, real recovery lookup `POST /journalpost`, and `POST /oppgave/opprett`. Wrapper and transport evidence are folded into the same callsite identity.
- Scenario-owned copied nodes, interactions, or transaction regions: 0.
- Branch edges without a condition reference: 0.
- Writes without pre-state proof: 0 of 11. Ten unique proof records cover all writes; a proof may be reused only where the same source read/value-flow establishes the same pre-state.
- Fake state continuity by copied `from`/`to`: 0. Path transitions reference authoritative writes and preserve aggregate plus instance-role identity.
- Singleton transaction regions: 0. Region node counts are 5, 16, 5, 14, and 15.
- Partial success is explicit: journal-loop prefix failures retain already durable remote effects; Oppgave remote success followed by local `DbOppgave` save failure is `PARTIAL_FAILURE` with `NO_LOCAL_CHANGE` and a durable remote effect.
- Loop coverage includes zero/first/middle/last partitions and source execution order for both journal recipients and distribution-task creation.

## Commands and results

All commands ran from the project root.

| Command | Exit | Result |
|---|---:|---|
| `PYTHONDONTWRITEBYTECODE=1 python3 ground-truth/tools/validate_source_semantic_graph_v1.py --project-root . --self-test` | 0 | Validator self-test passed: 0 errors, 0 warnings. |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest ground-truth/tools/tests/test_source_semantic_graph_v1.py` | 0 | 22 tests passed: 18 mandatory negative gates, 1 valid bundle case, and 3 real-source pilot regressions. |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest ground-truth/tools/tests/test_source_fact_cards.py ground-truth/tools/tests/test_source_fact_cards_v2.py ground-truth/tools/tests/test_generation_infrastructure.py` | 0 | Existing regression suite: 85 tests passed. |
| `PYTHONDONTWRITEBYTECODE=1 python3 ground-truth/tools/validate_source_semantic_graph_v1.py ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot --project-root . --mode author --json` | 0 | 0 errors, 0 warnings; census omission count 0. |
| `PYTHONDONTWRITEBYTECODE=1 python3 ground-truth/tools/validate_source_semantic_graph_v1.py ground-truth/projects/familie-ba-sak/source-oracle-v1-pilot --project-root . --mode release --json` | 1 | Expected rejection: lifecycle is not `INDEPENDENTLY_VERIFIED`, independent-review evidence is absent, and the review queue is non-empty. |

## Protected-file hash audit

Algorithm: SHA-256 over sorted `relativePath + NUL + fileSha256 + newline` entries. The exact eight-file V1/V2 set is enumerated in `source-scope.yaml`.

| Protected group | Files | Before | After | Result |
|---|---:|---|---|---|
| `src/` | 1532 | `3ac3aa95c947378a5ee3623610307950b465e60bab97c5fcfcc8e46b3f9fa4a7` | same | unchanged |
| `calibration-v2/` | 9 | `ff895a96d655984414d09add1657c5b85a69d3a1ff4ea0d3fbb83c73388f67c1` | same | unchanged |
| `annotations/` | 189 | `9e4284542918dc7e18618e1363a30068fb4d6c228f6007d246a884d0b79d49e8` | same | unchanged |
| existing V1/V2 schema, validator, and tests | 8 | `692e6073288aecb19f9161f675d8d29e9ae720efd82ade8311c06490d83771b7` | same | unchanged |

No protected file was modified, and no Git commit was created.

## Gate conclusion

Author mode is suitable for continued human review. Release mode correctly blocks publication. The bundle has zero census omissions and satisfies the technical pilot gates, but it is not release-approved and cannot authorize calibration-v3 or V8 generation.
