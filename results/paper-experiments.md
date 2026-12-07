# Paper experiment results

The tables link to the specific runs used in the paper.

| Experiment | Condition | Repetition 1 | Repetition 2 | Repetition 3 | Total |
| --- | --- | --- | --- | --- | --- |
| Multi-turn | Session-only | [12/20](o3_no_memory_multiturn_v1/) | [13/20](o3_no_memory_multiturn_v2/) | [13/20](o3_no_memory_multiturn_v3/) | 38/60 |
| Multi-turn | Validated Growing Memory | [15/20](o3_growing_memory_multiturn_v2/) | [13/20](o3_growing_memory_multiturn_v3/) | [17/20](o3_growing_memory_multiturn_v4/) | 45/60 |
| Single-turn | Session-only | [23/43](o3_no_memory_v1/) | [26/43](o3_no_memory_v2/) | [21/43](o3_no_memory_v3/) | 70/129 |
| Single-turn | Fixed Schema Memory | [22/43](o3_schema_memory_fixed20_v1/) | [22/43](o3_schema_memory_fixed20_v2/run_01/) | [24/43](o3_schema_memory_fixed20_v3/) | 68/129 |
| Single-turn | Growing Schema Memory | [24/43](o3_schema_memory_growing20_v1/) | [22/43](o3_schema_memory_growing20_v2/) | [20/43](o3_schema_memory_growing20_v3/) | 66/129 |

The single-turn No Memory v1 score table is filtered to its 43 test questions. The 20 history-stage questions were outside the paper comparison.

Score tables preserve the recorded task-level judgments and omit response text, diagnostic errors, and session identifiers. Configuration files retain the settings relevant to the reported comparison.
