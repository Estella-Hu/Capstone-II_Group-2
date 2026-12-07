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

### Memory behavior by condition

| Condition | Memory behavior during evaluation |
| --- | --- |
| Session-only, single-turn and multi-turn | Each task starts in a fresh chat. Multi-turn tasks retain the current chat history across follow-ups. Cross-session Schema Memory reads and writes are disabled. |
| Fixed Schema Memory, single-turn | The runner reads from 20 reviewed histories. The memory corpus stays fixed across the 43 evaluation tasks in each repetition. |
| Growing Schema Memory, single-turn | The runner starts from the reviewed 20-history corpus and can save a newly executed analysis before scoring the answer. It uses the execution-based save path. |
| Validated Growing Memory, multi-turn | Each repetition starts with an empty Schema Memory store. The runner builds memory on 12 training tasks, then continues reading and writing during evaluation on 20 separate tasks. Only records that pass the admission review enter the retrievable memory store. |

The generic Knowledge Store was disabled for these comparisons. The multi-turn admission review checks analysis evidence, independently of evaluation scoring. It receives the current conversation, script, schema and execution evidence. Gold answers and later prompts are outside the review input.

### Where validation runs

| Component | Paper implementation |
| --- | --- |
| Experiment startup | [`start_backend.py`](o3_growing_memory_multiturn_v4/source_snapshots/start_backend.py) sets up the experiment runtime, model and database. [`observed_growing_memory.py`](o3_growing_memory_multiturn_v4/source_snapshots/observed_growing_memory.py) attaches the Schema Memory and tracing routes to the upstream app. |
| Save and review records | [`schema_memory.py`](o3_growing_memory_multiturn_v4/source_snapshots/schema_memory.py) handles the save routes and associates the candidate with evidence for the current analysis. It records each verdict in `schema_validation_reviews` and inserts a memory row only on `PASS`. |
| Admission decision | [`schema_validation.py`](o3_growing_memory_multiturn_v4/source_snapshots/schema_validation.py) checks intent, population, filters, joins, aggregation, units, execution and answer evidence through the configured Claude CLI. |
| Retrieval and prompt | [`schema_chat.py`](o3_growing_memory_multiturn_v4/source_snapshots/schema_chat.py) retrieves up to three eligible records through PostgreSQL full-text search, scoped to the same user and domain and a different session. It supplies those records in the analysis prompt. |
| Runner | [`run_growing_memory_v2.py`](o3_growing_memory_multiturn_v4/source_snapshots/run_growing_memory_v2.py) drives training and evaluation, requests memory saves and records their outcomes separately from task scores. |

### Relationship to the application backend

The [application's Schema Memory module](../backend/schema_memory.py) provides authenticated storage and checks that an analysis was executed before a save from chat. Its save routes currently write entries without the experiment's admission review. The table above points to the versions of the backend modules captured for the paper. Starting the application through `backend.app:app` uses the modules in `backend/`.

To integrate the multi-turn behavior into the application, add the validator under `backend/` and connect it to both save routes, so direct saves and saves from chat apply the same admission rule. Add the review table and validation fields, connect completed-turn execution evidence and the validator runtime, and define how existing unreviewed memories retain their status. Update retrieval to admit only eligible `PASS` records when the gate is enabled. Test all three decisions, evidence that changes during review, and the treatment of existing records. The application backend has its own [setup and API documentation](../docs/SCHEMA_MEMORY.md).

### Reusing the snapshots

The source archive documents the implementation used in the experiments. Historical launchers refer to the original workspace layout and require the pinned upstream revision, Python and database dependencies, input datasets, and run-specific manifests and memory inputs. The result folders publish score tables, selected settings, metrics and available source snapshots. Full local runtime state, including private data and temporary execution artifacts, is outside the archive.

Home-directory paths and Korean retrieval aliases were removed from the shared copies. Provider model IDs removed from scoring code can be supplied through `EXPERIMENT_EXTRACT_MODEL` and `EXPERIMENT_JUDGE_MODEL`. Model-family compatibility and the older optional startup entry point use `EXPERIMENT_REASONING_MODEL_PREFIX` and `EXPERIMENT_AGENT_ENTRYPOINT` when needed.
