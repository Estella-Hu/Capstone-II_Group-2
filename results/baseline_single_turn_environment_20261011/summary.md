# baseline_single_turn_environment_20261011

Single-turn baseline (use_memory=false, plan_mode=false). Model o4-mini, upstream commit `de2ef5c4`.

## Accuracy and T recall (by domain)

| Domain | Questions | Finished | Correct | Accuracy | T recall | T precision | Retrieval recall | Avg time (s) | Avg input tok | Avg output tok |
|---|---|---|---|---|---|---|---|---|---|---|
| environment | 17 | 17 | 11 | 64.7% | 0.880 | 0.877 | 0.945 | 207.6 | 138932 | 29193 |
| ALL | 17 | 17 | 11 | 64.7% | 0.880 | 0.877 | 0.945 | 207.6 | 138932 | 29193 |

Agent token total (log OVERALL, Conductor+Materializer): input 2,361,851, output 496,275. Excludes answer extraction, judge calls, and calls outside the log (unverified); the OpenAI dashboard reconciliation is authoritative.

## By answer_type

| answer_type | Questions | Correct |
|---|---|---|
| list_exact | 1 | 1 |
| numeric_exact | 10 | 6 |
| string_approximate | 1 | 0 |
| string_exact | 5 | 4 |

## Per question

| id | Correct? | Gold answer | Extracted answer | T recall | T precision | Time (s) |
|---|---|---|---|---|---|---|
| environment-easy-1 | ❌ | 4.796 | 4.801 | 1.0 | 1.0 | 172.19 |
| environment-easy-2 | ✅ | [2003, 2011, 2015, 2018, 2020, 2021, 202 | [2003, 2011, 2015, 2018, 2020, 2021, 202 | 1.0 | 1.0 | 146.99 |
| environment-easy-3 | ✅ | 268 | 268 | 1.0 | 1.0 | 143.0 |
| environment-easy-4 | ✅ | 86 | 86 | 1.0 | 1.0 | 233.93 |
| environment-easy-5 | ✅ | Ashburnham | Ashburnham | 1.0 | 1.0 | 91.25 |
| environment-easy-6 | ✅ | 5.14 | 5.14 | 1.0 | 0.9545 | 161.62 |
| environment-hard-7 | ❌ | 10.87 | 4.45 | 0.0 | 0.0 | 82.33 |
| environment-hard-10 | ❌ | 0.206 | 0.24 | 0.3333 | 1.0 | 164.82 |
| environment-hard-11 | ✅ | 0.37 | 0.37 | 1.0 | 1.0 | 103.28 |
| environment-hard-13 | ✅ | 11 | 11 | 1.0 | 1.0 | 118.89 |
| environment-hard-14 | ✅ | Marine | Marine | 1.0 | 0.875 | 517.56 |
| environment-hard-15 | ✅ | Damon Pond Beach (DCR) | Damon Pond Beach (DCR) | 1.0 | 1.0 | 131.07 |
| environment-hard-16 | ❌ | 60 | 75 | 1.0 | 1.0 | 189.66 |
| environment-hard-17 | ✅ | 47.37 | 47.37 | 1.0 | 0.087 | 348.69 |
| environment-hard-18 | ❌ | True | False | 0.625 | 1.0 | 322.7 |
| environment-hard-19 | ❌ | False | True | 1.0 | 1.0 | 271.24 |
| environment-hard-20 | ✅ | ['Bucks Creek', 'Pleasant Street', 'Fore | ['Bucks Creek', 'Pleasant Street', 'Fore | 1.0 | 1.0 | 330.22 |

Note: T recall = fraction of data_sources hit by the lineage source tables of the final (T,S); T precision = fraction of lineage source tables that belong to data_sources (over-retrieval lowers it). Lineage is recovered from prov_steps by harness/lineage.py (the keys of state.T are target tables named by the agent itself and cannot be compared directly); table names are normalized by the upstream rules, and `*` is a prefix match. Retrieval recall = fraction of data_sources that appear in retrieved_tables. Not compared with the paper's numbers (the paper uses o3, we use o4-mini; whether the paper reports single-turn numbers (unverified)).
