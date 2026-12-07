# Growing memory multi-turn experiment

User-approved protocol: empty all prior long-term memory, play all 12 TRAIN ladders to the end once (122 user prompts), then evaluate 20 EVAL ladders once (at most 204 prompts), retaining memory writes throughout. No three-run repetition and no restoration of previous curated memories.

Pneuma uses the same `o3-2025-04-16`, pinned domain databases, question order, user ladders, output limit (2500 in Materializer), deadline, judge extraction prompt and deterministic matcher as the completed no-memory baseline. The complete domain data lake is accessible.

Schema memory variant C retrieves up to three same-domain, other-session validated records. The built-in Knowledge Store and automatic extraction remain disabled. Existing local Claude admission validation (`claude-sonnet-4-6`) reviews server-owned user conversation, source and execution evidence before every eligible save. PASS candidates enter schema memory; FAIL and PENDING candidates remain in the separate validation audit table. Saving occurs before answer grading and receives no gold answer or future rung. Save intent summaries use only the current user prompt. Multiple eligible turns may produce validated memories; retrieval excludes the current session. TRAIN and EVAL both use this policy, with no freeze between phases.

Judge extraction is a separate fresh local Claude invocation, without memory, tools or session persistence. CLI default temperature is recorded because API temperature=0 is unavailable. The validator has tools disabled and no API fallback. Successful execution alone is not sufficient for admission.

Confirmed model output-limit failures are recorded as nonconverged rungs, without retry or cap change, and execution continues at the next rung in the same conversation. Other infrastructure failures stop for inspection.

`reset_receipt.json` and `backups/pre_growing/` verify the empty starting state. Existing no-memory result files, conversation logs and evaluations remain preserved. Separate workspace directory: `capstone/multiturn/workspaces_growing_v2`; backend port 8005.

`injection/run_01/` stores all TRAIN turn records; `evaluation/run_01/` stores EVAL turn records. Each includes complete streamed events, requests, response, state, script, history, execution and prompt evidence, redacted backend logs, usage, memory before/after snapshots, retrieval operations, memory save request/response, Claude verdict and evidence when eligible, judge request/response and deterministic verdict, PostgreSQL evaluation receipt, and errors. Failed or pending admission does not count as a failed agent answer. No-memory results are the comparison reference.

Start from the capstone workspace root:

```bash
pneuma-seeker-untouched/.venv/bin/python Capstone-II_Group-2/results/o3_growing_memory_multiturn_v2/start_backend.py
pneuma-seeker-untouched/.venv/bin/python multiturn/launch_growing_memory.py
```

The launcher resumes existing completed turns and validation receipts. It does not reset memories or retry failed agent turns. Private backend logs are not sharing copies; use per-turn redacted logs. Source/result previews and component usage accounting are bounded; provider private reasoning is unavailable.


Version 2 starts from zero after a separate v1 recovery check. Validator schema-admission-v2 accepts strict JSON or a single JSON code fence without relaxing the verdict schema, logs raw verdicts and technical stages, and directly executes current S for server-owned script/schema/conversation-bound evidence. Technical validator errors stop the run. Zero admitted memories at the end of TRAIN prohibits EVAL. v1 remains an invalid diagnostic run and is never merged into these results.

2026-11-11 recovery. After the turn 7 save returned 409, the runner resumes from the completed agent response. It requests Claude validation of server-recorded output for the latest completed turn, checking the script and target schema metadata. Missing matching evidence is logged as skipped storage and the response is still graded. The earlier code snapshots and original 409 are in recovery/turn07.

2026-11-11 validation recovery. Claude returned PENDING for a single check, which accepts UNKNOWN for unresolved evidence. The parser normalizes this synonym at the check level before strict validation. Unparseable verdicts are logged as skipped storage and grading continues. The environment-easy-1 turn 10 response is reused from disk, with the original failed save record archived in recovery/verdict_parse.

Authorized credit retry: environment-easy-5 rung 2. The original failed turn and files are retained. The same user prompt remains in chat history and is sent again; server turn numbers are offset by one for this ladder.

Authorized EVAL credit retry: environment-easy-3 rung 2. The failed request remains in chat history and the original logs are in recovery/credit_balance_retry_eval_01. Server turn numbers are offset by one from this rung.

Second authorized EVAL credit retry: after a successful o3 billing probe, resumed environment-easy-3 rung 2. Both failed requests are preserved in chat history and their artifacts are under recovery. Server turn numbers are offset by two from this rung.
The runner now reads the recorded server turn offset separately from the backend log byte offset. The prior runner snapshot and startup check are preserved in recovery/credit_balance_retry_eval_02.
