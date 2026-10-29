# Optional relevance gate for Schema Memory (item 1)

## Behavior

`schema_chat.retrieve()` still queries at most three candidates using PostgreSQL full-text search and `ts_rank`. Set `SCHEMA_MEMORY_MIN_SCORE` to a finite nonnegative number to keep only candidates whose score is greater than or equal to that value. Filtering happens before Conductor prompt construction, so zero to three records can be supplied. When none qualify, existing `format_context([])` returns an empty string and the agent proceeds without Schema Memory.

When the score gate is configured, the unscored recent-history fallback is disabled, including for expressions such as “last time” or “지난번”. Otherwise that fallback could reintroduce memories rejected by the gate. Leaving the setting unset or blank preserves existing retrieval and fallback behavior. Invalid values raise a configuration error when retrieval is invoked.

Example configuration (illustrative, not a recommended calibrated threshold):

```dotenv
SCHEMA_MEMORY_MIN_SCORE=0.03
```

Apply this to the backend environment or application .env and restart the server. Remove the setting to restore the existing behavior. No new index, embedding service, model call, table-overlap filter or prompt change is introduced. Existing user/domain/session/status scoping and ranking remain unchanged.

When request tracing is active, `execution_evidence.schema_relevance_filter` records the threshold, candidate IDs and scores, retained decisions, before/after counts and disabled-fallback flag. Existing memory snapshots contain only the supplied records. No filtering audit is added when the gate is disabled.

## Existing score analysis before choosing a threshold

Read-only analysis used the saved `evaluation/*/attempt_1/evidence.json` files and `paired_comparison.json` from the local run `20261027_o3_schema_memory_fixed43`. These raw artifacts are not included in this PR. All 43 questions received three scored records (129 total); none used unscored fallback.

| Domain | Questions | Records | Minimum score | Median score | Maximum score |
| --- | ---: | ---: | ---: | ---: | ---: |
| Environment | 12 | 36 | 0.01153192 | 0.024910011 | 0.06424827 |
| Legal | 19 | 57 | 0.015843831 | 0.03636292 | 0.0710211 |
| Wildfire | 12 | 36 | 0.0059384373 | 0.016267679 | 0.039033987 |

The three Legal questions that changed from correct without memory to incorrect with memory had these candidate scores, in retrieval order:

| Question | Scores |
| --- | --- |
| legal-easy-19 | 0.04586761, 0.04212884, 0.035996906 |
| legal-easy-4 | 0.04278182, 0.042431697, 0.040936213 |
| legal-hard-16 | 0.029071452, 0.025079304, 0.020800551 |

Offline sensitivity analysis only re-filters the saved candidates; it does not rerun the agent or predict accuracy:

| Illustrative minimum score | Retained records / 129 | Questions with zero records / 43 | Mean retained per question |
| --- | ---: | ---: | ---: |
| 0.02 | 96 | 6 | 2.233 |
| 0.03 | 53 | 18 | 1.233 |
| 0.04 | 28 | 29 | 0.651 |
| 0.05 | 15 | 34 | 0.349 |

These scores are lexical ranks, not semantic relevance probabilities, and their distributions differ by domain. In particular, a 0.04 threshold still retains all three candidates for legal-easy-4. The observations do not establish that memory caused the errors or that a higher threshold improves accuracy. No production threshold is selected or enabled by default. Calibrate on separately reviewed relevance examples and validate on held-out questions before adopting a value; do not tune against these evaluation outcomes and report the same outcomes as an independent test.

## Validation

Database-free tests execute the actual `retrieve()` function with a fake connection. They cover inclusive boundaries, rank preservation, zero qualifying records, prevention of fallback bypass, legacy behavior when disabled, invalid settings and audit output. No live model, database query, grading run or accuracy experiment is performed.
