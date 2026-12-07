# o3 no-memory multi-turn v3

This is repetition 2 of the new No Memory comparison. Run the same 20 EVAL ladders in v1 order, with a fresh chat per question and one chat for all turns within each ladder. TRAIN is skipped.

Complete v2, reset the experiment memory, and place the new reset_receipt.json here. The runner verifies that the three memory tables are empty. Both repetitions use the local experiment PostgreSQL database, with separate filesystem workspaces and backends.

Run from the capstone root.

```bash
pneuma-seeker-untouched/.venv/bin/python Capstone-II_Group-2/results/o3_no_memory_multiturn_v3/start_backend.py
(
  umask 077
  pneuma-seeker-untouched/.venv/bin/python -u multiturn/run_no_memory.py --version 3 >> Capstone-II_Group-2/results/o3_no_memory_multiturn_v3/worker.log 2>&1
)
```

The v1 logger writes turn evidence under `evaluation/run_01/<question>/turn_NN/`, including request and stream, script and execution evidence, redacted backend log, memory checks, judge inputs and outputs, and the evaluation receipt. Run outputs include `scores.csv`, `raw.jsonl`, `pneuma_turns.jsonl`, `status.json`, `logging_audit.json`, and `completion_receipt.json`. Use the redacted turn logs for sharing.
