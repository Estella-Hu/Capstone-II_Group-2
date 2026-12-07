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

## Code used for the experiments

Each linked run has a `source_snapshots/` directory with the available Python source captured for that run. The archive includes the Pneuma adaptations for memory retrieval and prompt injection, memory admission, experiment tracing, and the launch and scoring scripts. `run_files/` preserves distinct copies found in the run directory or runtime directory. [Source hashes](paper-experiment-source-hashes.json) identify the local source and the shared copy.

For the multi-turn admission gate, see [the validator](o3_growing_memory_multiturn_v4/source_snapshots/schema_validation.py), [the Schema Memory save and retrieval implementation](o3_growing_memory_multiturn_v4/source_snapshots/schema_memory.py), and [the prompt integration](o3_growing_memory_multiturn_v4/source_snapshots/schema_chat.py). The save route records all validation decisions and admits only `PASS` records to memory.

The snapshots are historical source archives. Replaying them requires the Pneuma revision recorded in the run configuration, the original dependencies and input data, and fresh output paths. Home-directory paths and Korean retrieval aliases were removed from the shared copies. Provider model IDs removed from scoring code can be supplied through `EXPERIMENT_EXTRACT_MODEL` and `EXPERIMENT_JUDGE_MODEL`. Model-family compatibility and the older optional startup entry point use `EXPERIMENT_REASONING_MODEL_PREFIX` and `EXPERIMENT_AGENT_ENTRYPOINT` when needed.
