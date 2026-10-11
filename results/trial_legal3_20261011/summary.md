# trial_legal3_20261011

Single-turn baseline (use_memory=false, plan_mode=false). Model o4-mini, upstream commit `de2ef5c4`.

## Accuracy and T recall (by domain)

| Domain | Questions | Finished | Correct | Accuracy | T recall | T precision | Retrieval recall | Avg time (s) | Avg input tok | Avg output tok |
|---|---|---|---|---|---|---|---|---|---|---|
| legal | 3 | 3 | 3 | 100.0% | 1.000 | 1.000 | 1.000 | 132.8 | 65927 | 17268 |
| ALL | 3 | 3 | 3 | 100.0% | 1.000 | 1.000 | 1.000 | 132.8 | 65927 | 17268 |

Agent token total (log OVERALL, Conductor+Materializer): input 197,782, output 51,804. Excludes answer extraction, judge calls, and calls outside the log (unverified); the OpenAI dashboard reconciliation is authoritative.

## By answer_type

| answer_type | Questions | Correct |
|---|---|---|
| numeric_approximate | 1 | 1 |
| numeric_exact | 2 | 2 |

## Per question

| id | Correct? | Gold answer | Extracted answer | T recall | T precision | Time (s) |
|---|---|---|---|---|---|---|
| legal-easy-3 | ✅ | 13.1628 | 13.1628 | 1.0 | 1.0 | 130.33 |
| legal-easy-4 | ✅ | 2111635 | 2111635 | 1.0 | 1.0 | 163.27 |
| legal-easy-5 | ✅ | 5435 | 5435 | 1.0 | 1.0 | 104.81 |

Note: T recall = fraction of data_sources hit by the lineage source tables of the final (T,S); T precision = fraction of lineage source tables that belong to data_sources (over-retrieval lowers it). Lineage is recovered from prov_steps by harness/lineage.py (the keys of state.T are target tables named by the agent itself and cannot be compared directly); table names are normalized by the upstream rules, and `*` is a prefix match. Retrieval recall = fraction of data_sources that appear in retrieved_tables. Not compared with the paper's numbers (the paper uses o3, we use o4-mini; whether the paper reports single-turn numbers (unverified)).
