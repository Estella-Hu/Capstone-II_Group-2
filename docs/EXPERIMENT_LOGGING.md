# Experiment audit logging

This feature records evidence for correctness, convergence, and memory-misuse
assessment. It does **not** automatically judge intent, correctness, convergence,
or whether a memory caused an error. Lifecycle `converged_count` is unrelated.

## Storage and scope

The existing PostgreSQL database receives three additive tables at backend startup:

| Table | Contents |
| --- | --- |
| `experiment_runs` | Owner, condition, domain, turn cap, requested settings, actual server configuration, source hashes, timestamp |
| `experiment_turns` | Question, task/session/turn IDs, final answer, streamed events, memory snapshots, execution evidence, status, errors, timestamps |
| `experiment_evaluations` | Append-only correctness/convergence/misuse assessments, evaluator/version, rationale, structured evidence and metrics |

Ordinary UI chat is **not** logged into these tables. Use the opt-in experiment
endpoint below for **all** trial conditions, including memory off. No trial is
silently sampled out based on success. A question is committed before retrieval
or model execution. The experiment tables are never queried by Schema Memory.

Snapshots retain the retrieved record's question, intent, T, truncated S (the same
12,000-character limit used by the prompt), definitions, source, rank, score and
fallback indicator. `intended_schema_context` is selected before execution;
`schema_context` is captured only when the Conductor builds that prompt. This
separates selection from prompt construction. Neither proves model adoption.
Knowledge Store entries and its formatted context are captured when its prompt is
built. Later memory updates, lifecycle compression or deletion do not rewrite
these snapshots. Redaction removes configured secrets, bearer tokens and common
credential formats; this is not a general-purpose personal-data anonymizer.

Execution hooks capture PythonExecutor and QueryExecutor action inputs, success
or error, and bounded result previews (20 rows, returned-frame row count and truncation
flag). Python input contains SQL embedded in that code; this does not claim to
trace every nested database call individually. Planning transcripts, final T/S,
retrieved tables, and provenance are retained when available. Session state can
contain earlier work; `executions` is the per-turn evidence. The upstream executor may already limit its returned frame, so full result cardinality
is explicitly unknown. Full result tables are not copied. Completion means an assistant answer arrived without a recognized
stream error, **not** that it was correct or that a calculation ran.

## API

All endpoints require the existing bearer authentication. User IDs are obtained
from authentication, never trusted from a request body. Other owners receive 404.
Dataset access is checked on creation and execution. Experiment conditions are
assigned by the run and cannot be overridden per turn.

- `POST /api/experiments/runs`: `{ "condition": "schema_memory", "domain": "environment", "max_turns": 15, "settings": { "prompt_version": "v1" } }`
- `POST /api/experiments/runs/{run_id}/chat`: `{ "task_id": "q1", "message": "Use the same scope as last time." }`
- `GET /api/experiments/runs/{run_id}`: run metadata and all turn identifiers/statuses.
- `GET /api/experiments/turns/{turn_id}`: evidence and assessment history.
- `POST /api/experiments/turns/{turn_id}/evaluations`: append an assessment.
- `GET /api/experiments/runs/{run_id}/export`: owner-scoped JSONL export, one typed record per line.

Conditions: `no_memory`, `knowledge_store`, `schema_memory`, `both`.
Knowledge conditions are rejected with 409 if the backend disables Knowledge Store;
the endpoint never silently substitutes another condition or changes global switches.

The first NDJSON event has sender `experiment` and contains `run_id`, `turn_id`,
`chat_id`, and `turn_number`. Use the returned `chat_id` for the next turn of the
same task. Omit it to start a fresh task session. Existing UI sessions cannot be
used: experimental chats have a run-specific namespace. A session cannot change
task IDs; only one turn can run at a time, with the run's cap enforced per session.
Plan-only requests are not supported in the experiment endpoint.

Example assessment:

```json
{
  "correct": false,
  "converged": false,
  "misuse": "scope_violation",
  "evaluator": "human-review",
  "evaluator_version": "rubric-v1",
  "rationale": "The request specified Marine only, but execution included Fresh.",
  "evidence": {
    "request_quote": "Marine only",
    "memory_ids": ["<memory UUID>"],
    "execution_index": 0,
    "off_condition_turn_id": "<comparison turn UUID>"
  },
  "metrics": {}
}
```

Allowed misuse labels: `not_assessed`, `none`, `irrelevant_retrieval`,
`scope_violation`, `uncertain`. A scope violation does not by itself establish
memory causation. Compare against memory off and record supporting evidence.
Assessments are optional and append-only; null correctness/convergence means
unknown, not false. Running turns cannot be assessed.

## Python client

```python
from harness.client import PneumaClient

client = PneumaClient(base_url="http://localhost:8001")
run = client.create_experiment("schema_memory", "environment", max_turns=15,
                               settings={"prompt_version": "v1", "seed": 42})
first = client.chat("environment", "Use the same scope as last time.",
                    experiment_run_id=run["run_id"], task_id="q1")
evidence = client.experiment_turn(first["experiment_turn_id"])
# Further turns: pass chat_id=first["chat_id"], the same run ID and task ID.
```

Credentials come from the ignored team `.env`, with the original upstream `.env`
as a fallback; tokens stay in process memory. Clients must drain the entire
response even after an upstream `done` event so evidence finalization completes.
The existing single-turn runner does not automatically opt into logging; use the
client's explicit experiment arguments. A full simulated-user 15-turn evaluation
runner and automatic misuse judge remain future work.

## Failures, reproducibility, and limits

- Events are checkpointed before forwarding; final snapshots are committed at
  stream end. Logging failure stops the trial instead of silently dropping evidence.
- Empty replies and stream exceptions are failed trials. Client disconnects are
  interrupted. Background upstream work may continue after disconnect: never
  treat its unfinished state as a valid result; start a fresh experimental session.
- Process death may leave a durable `running` row and partial events. Such rows
  require explicit review, not automatic success labeling. There is no recovery
  scheduler in this version.
- Snapshot memory is committed before model processing; schema retrieval failures
  preserve the question and error. Database failure before insertion cannot be
  logged to that same unavailable database.
- Settings are recorded, not frozen. Keep model, prompts, histories, token budgets,
  auto extraction, and lifecycle policy fixed externally for controlled comparisons.
- Synchronous evidence writes introduce logging latency. All conditions must use
  the same logger; do not interpret request wall time as pure model latency.
- No paid model call or background experiment is started by creating a run.
- No automatic data retention/deletion policy or experiment UI is included.
- Export JSONL when a durable external artifact is needed; keep it private.

Tests: `pytest tests/test_experiment_trace.py tests/test_experiment_client.py`.
Set `RUN_NEON_TESTS=1` for `tests/test_experiment_logging_live.py`: these create
only temporary users/runs, mock model execution, and clean up their own records.
