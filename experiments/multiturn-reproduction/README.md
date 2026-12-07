# Pneuma multi-turn experiment

This archive contains the six runs behind the reported comparison between session-only conversation history and Validated Growing Memory. Each run evaluates the same 20 tasks. Growing Memory also runs 12 training tasks to build the initial memory corpus for that repetition.

| Repetition | Session-only result folder | Growing Memory result folder |
| --- | --- | --- |
| 1 | `o3_no_memory_multiturn_v1` | `o3_growing_memory_multiturn_v2` |
| 2 | `o3_no_memory_multiturn_v2` | `o3_growing_memory_multiturn_v3` |
| 3 | `o3_no_memory_multiturn_v3` | `o3_growing_memory_multiturn_v4` |

The [per-run summary](results-by-run.csv) gives 38/60 solved attempts for session-only and 45/60 for Growing Memory. Each run directory under [results](Capstone-II_Group-2/results) contains the original score table, setup and execution order, launcher and runtime sources, and archived source snapshots. Each `turn-evidence.tar.gz` contains the recorded prompts, responses, execution evidence, and judgments for that run. This comparison used variant C for Growing Memory. The C2 pilot is outside the scope of this archive.

## Reading or replaying the artifacts

- The [runbook](multiturn/EXPERIMENT_RUNBOOK.md) describes the first pair of runs. The [repeat-run notes](multiturn/GROWING_MEMORY_V3_V4.md) describe the subsequent Growing Memory runs.
- [The evaluation set](multiturn/eval_set.json) contains the TRAIN and EVAL prompt ladders. The [source manifest](multiturn/reference/pinned_tree.json) identifies KramaBench blobs from commit `b2e0d77540263f8b6119f977fe79a8c4386b5a02`. The data preparation script reconstructs the DuckDB inputs from those sources and the upstream Pneuma datasets. Each run's `config.json` records the original database hashes. Prepared databases can have different binary hashes after reconstruction, so also compare the table audit and data provenance.
- For replay, make a separate working copy of this archive and clone [Pneuma Seeker](https://github.com/TheDataStation/pneuma-seeker) beside `multiturn/` as `pneuma-seeker-untouched/` at commit `de2ef5c4eefba2658cb7960574c595b1a67db2d2`. Set up its Python environment, the corresponding Claude CLI version from the run config, and a dedicated PostgreSQL database with local credentials. The historical launchers use fixed run paths and database settings. Set distinct output paths, ports, and database names before rerunning. Use fresh output directories so the runners start from empty state.
- The archive's nested `Capstone-II_Group-2/` contains the shared backend snapshots and supporting modules from repository commit `7dcc000`. Use the run-specific `source_snapshots/` as the reference when a working script differs from the version captured during the run.

## Shared records

Personal paths and credential values are redacted. The archive records original file hashes where available for provenance, and a sanitized file can differ from its original hash. Scratch databases, repeated per-turn database snapshots, host-specific binaries, and private process logs are kept outside the archive. Per-run memory checkpoints and per-turn evidence are included.
