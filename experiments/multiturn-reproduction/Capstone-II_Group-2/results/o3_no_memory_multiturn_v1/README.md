# o3 no-memory multi-turn baseline

This directory contains the new prompt-ladder experiment, separate from all prior single-turn results.

- Agent: existing Pneuma, `o3-2025-04-16`; memory and additional Claude clarification disabled.
- Judge: README extraction prompt with local Claude Code `claude-sonnet-4-6`, then the original deterministic matcher. Fresh nonpersistent CLI invocation per judgement; safe mode, tools and MCP disabled. CLI cannot explicitly set API temperature=0; this deviation is recorded in config.json.
- Workload: 20 EVAL questions, 1 repetition, same session within a ladder and fresh session per question/repetition.
- Full domain data: archaeology 5 tables; environment 36 tables and a beach-list text file (37 raw files).
- Pinned raw source commit: `b2e0d77540263f8b6119f977fe79a8c4386b5a02`.
- Isolated source databases: `capstone/multiturn/datasets`; workspaces: `capstone/multiturn/workspaces`.
- The existing converted climate data rounded values and produced 37.87% for hard-2. The isolated databases retain original Excel precision and reproduce 37.95%. The run manifest accepts 37.95% only; original evaluation source files are preserved.
- Prior test chats and PostgreSQL experiment/memory rows were backed up and reset with user authorization. Existing results files were preserved. See `backups/pre_multiturn/cleanup_receipt.json`.

From the capstone workspace root:

```bash
pneuma-seeker-untouched/.venv/bin/python Capstone-II_Group-2/results/o3_no_memory_multiturn_v1/start_backend.py
pneuma-seeker-untouched/.venv/bin/python multiturn/run_no_memory.py
```

For an initial subset, use `--runs 1 --limit 2`; rerunning the full command resumes completed turns without new agent calls. A failed/interrupted agent turn stops for inspection. Judge failures preserve the completed agent answer so it can be judged without resending the user turn.

Each `evaluation/run_NN/<question>/turn_NN/` stores the request, complete response stream, assistant answer, state, conversation history, generated script, executed result when applicable, execution/prompt evidence, redacted backend log, component token usage, memory absence checks, judge request/response, deterministic score, and PostgreSQL evaluation receipt.

Root outputs: `config.json`, `manifest.json`, `evaluation_order.json`, `raw.jsonl`, `pneuma_turns.jsonl`, `scores.csv`, `summary.json`, `summary.md`, `status.json`, `logging_audit.json`, and source snapshots. Raw private backend logs can contain authentication traces and are not for sharing. Per-turn redacted logs are the review copies.

The maximum is 204 user turns over 20 question runs, with one judge extraction per reached turn. The agent can make multiple model/tool calls in each turn. Report censored runs and success rates separately from average turns. Execution previews and component token accounting are bounded; provider private reasoning is unavailable.

User-authorized error handling: a confirmed model output-token-limit error counts as a failed nonconverged rung. Preserve all error evidence, skip judge model call, do not retry, and continue the next ladder prompt in the same session. Output limit remains 2500. Other infrastructure failures still stop execution. `execution_error_turns` is reported separately from wrong committed answers.
