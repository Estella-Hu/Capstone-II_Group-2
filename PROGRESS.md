# PROGRESS.md

> Chinese version: [docs/zh/PROGRESS.zh.md](docs/zh/PROGRESS.zh.md)

Format:
```
## [YYYY-MM-DD] Step X.Y — <title>
- What was done:
- Results / numbers:
- Problems / deviations:
- Next:
- run_id:
```

---

## [2026-10-11] Step 0.0 — Repository skeleton
- What was done: Cloned the empty repo as capstone/; copied CLAUDE.md; created docs/ harness/ patches/ notes/ results/ configs/; wrote .gitignore (pneuma-seeker/ and .env are ignored; results/ is fully committed, including raw.jsonl), the configs/baseline.env template, and README.md
- Results / numbers: None
- Problems / deviations: None. Not yet committed / pushed
- Next: Step 0.1 clone upstream into pneuma-seeker/ and checkout de2ef5c4, create the conda environment
- run_id: none

## [2026-10-11] Step 0.1–0.3 — Upstream, environment, Postgres, pytest
- What was done: Cloned upstream and checked out de2ef5c4 (2026-09-19); created a clean conda environment pneuma_seeker_v2 (py3.12.12, pip install -r requirements.txt); the old environment pneuma_seeker was left untouched; additionally pip installed pytest (not in requirements); added ADMIN_EMAIL/ADMIN_PASSWORD/POSTGRES_* to configs/baseline.env (taken from .env.example); copied it to pneuma-seeker/.env (OPENAI_API_KEY to be filled in by the human); docker compose up postgres -d (healthy, 5432); ran pytest
- Results / numbers: pytest 565 passed / 13 failed (60s, tests use a mock model, no API cost). Log: notes/pytest_step0.log
- Problems / deviations: All 13 failures are in tests/routers/test_chat.py, all `relation "groups" does not exist` (the test DB has no groups table, suspected upstream test isolation issue (unverified)); they do not block later steps. Calling `conda` directly inside Claude Code gives permission denied, so /opt/anaconda3/bin/conda is used instead
- Next: Human fills in OPENAI_API_KEY; start the backend (Step 0.4), build the archeology index and run 1 question (Step 0.5)
- run_id: none

## [2026-10-11] Step 0.4–0.5 — Backend startup + archeology smoke test
- What was done: Started the backend in src/pneuma_seeker (fastapi dev, /docs=200, admin user and memory schema created automatically at startup); used the index prebuilt in the repo directly (not rebuilt); logged in; `/api/chat/dataset_tables/archeology` returned 5 tables; sent one /api/chat/ request for archeology-easy-8 (gold answer 52, numeric_exact) (use_memory=false, plan_mode=false); saved the NDJSON, /state, and e2e script to notes/smoke_test/
- Results / numbers: End-to-end works. Took 83s, 25 stream lines (log 22 / heartbeat 1 / assistant 1 / done 1). The Conductor's 10 steps total about 43k input + 9.9k output tokens (from the backend log `[STEP PROFILING]`, Conductor only, other components not included (unverified)), roughly $0.1 at o4-mini pricing. The answer was 758, **wrong** (gold answer 52); a single question is only a smoke test and does not represent baseline accuracy. The T recall in /state includes roman_cities, retrieved_tables contains all 5 tables, used_memory_entries is empty; the log confirms `Memory context: skipped (use_memory=False)`
- Problems / deviations: (1) `/api/index/archeology/latest` returns "no index metadata", but retrieval from the prebuilt index works normally, which shows the prebuilt index is usable (the metadata was just not registered). (2) The backend log prints the login token; main.out is already in .gitignore, but do not share it externally. (3) Table names in state are lowercase (e.g. roman_cities), while data_sources uses `roman_cities.csv`, so computing T recall requires a mapping (strip .csv, lowercase) (unverified whether this holds for all domains). (4) Token usage can be aggregated from STEP PROFILING in the log, and the harness can record it this way
- Next: Step 1 (download the wildfire CSVs, check table counts for legal/environment/wildfire)
- run_id: none (smoke test, not a formal run)

## [2026-10-11] Step 1.1 — legal / environment table check
- What was done: Used `/api/chat/dataset_tables/{name}` to check table counts, and matched each question's `data_sources` against the table names in the database one by one
- Results / numbers: legal has 144 tables (matches the data_src CSV count), environment has 36 (matches). All source tables referenced by every question in both domains can be matched (legal has 7 wildcard references). Full verification that the prebuilt index is usable for these two domains has to wait for actual retrieval in Step 3 (unverified)
- Problems / deviations: **Table name mapping rule (must be used when computing T recall):** lowercase, replace non-alphanumeric characters (including `-`, spaces, commas) with `_` and collapse consecutive underscores, strip `.csv`; a `*` in `data_sources` (e.g. `state_msa_fraud_and_other_data_*`) means prefix-matching a group of tables. wildfire: `/api/chat/dataset_tables/wildfire` returns "Access to dataset 'wildfire' is not permitted", and services/db/datasets/wildfire contains only metadata.csv, indicating the CSVs have not been ingested yet
- Next: Human downloads the wildfire CSVs; confirm the placement path and ingestion method (read ingest_csv.py)
- run_id: none

## [2026-10-11] Step 1.2 — wildfire data ingestion
- What was done: Human downloaded the wildfire zip from Google Drive (98MB, 22 files); extracted to the scratchpad and checked that metadata.csv / wildfire_tabular.json match the repo; copied the 20 CSVs to pneuma-seeker/data_src/wildfire/dataset/; harness/ingest_dataset.py (a copy of upstream ingest_csv.py with only DATASET_NAME changed into a command-line argument; upstream untouched) generated wildfire.db (184MB), placed in services/db/datasets/wildfire/
- Results / numbers: 20 tables, row counts match the CSVs table by table (including weatherevents_jan2016_dec2022 with 8,627,181 rows). Database build took about 10 seconds. No backend restart needed; `/api/chat/dataset_tables/wildfire` now returns 20 tables. All question data_sources can be matched
- Problems / deviations: The table-name normalization rule follows clean_column_table_name in ingest_csv.py (including handling of parentheses, $, %, #), which is more complete than what was recorded in Step 1.1; T recall computation will reuse this function throughout. Whether the prebuilt wildfire index can retrieve the correct tables is still (unverified) and needs Step 3 to verify
- Next: Step 1.3 verify retrieval for the three domains (is the prebuilt index usable)
- run_id: none

## [2026-10-11] Step 1.3 — Retrieval check (prebuilt index)
- What was done: Wrote harness/check_retrieval.py, which calls /api/chat/retrieve_tables (top_k=10) with the original question, 5 questions each for legal / environment / wildfire
- Results / numbers: legal 5/5, wildfire 9/9, environment 20/34 (3/5 questions fully hit). The environment misses stem from a single question needing 22 tables while top_k=10 (a structural limit), not from index failure. Conclusion: the prebuilt index is usable and will not be rebuilt. See notes/retrieval_check.md for details
- Problems / deviations: Each retrieval includes 1 entity-extraction LLM call (TABLE_RETRIEVE_ENABLE_ENTITIES_RELEVANCE_BOOSTER defaults to true), about 4s/question; total cost is very small (not reconciled against the OpenAI dashboard). This check uses the original question, which is not the same as retrieval after the Conductor's rewriting in a real run
- Next: Step 1 complete. Move to Step 2 (harness: client.py, score.py). First check whether KramaBench has an official scoring script
- run_id: none

## [2026-10-11] Step 2 — Harness infrastructure (client.py / score.py)
- What was done: Found and reused the official KramaBench scoring code (commit b2e0d77, shallow-cloned to the scratchpad, read-only); wrote harness/score.py (official Success/F1/Precision/Recall/RAE/MAE/MSE copied verbatim + the official paraphrase judge prompt; we added answer extraction and the 1% threshold for numeric_approximate), harness/test_score.py (10 tests), harness/client.py (login caching, sending chat and parsing NDJSON, get_state, get_e2e_script, dataset_tables, per-component token aggregation from the log), notes/scoring.md
- Results / numbers: pytest 10 passed (mock, no API cost). Verified with real calls: both gpt-5-mini and gpt-4.1-mini work; the extractor extracted 758 from the smoke-test reply (does not match gold 52, scored wrong, as expected); the judge, list, and percentage extraction work normally. The client successfully fetched state / e2e / table list for the existing smoke chat
- Problems / deviations: (1) Correction: the log has one OVERALL line each for the Conductor and Materializer, totaling 43,082 / 9,857 (my earlier statement that "43k is double counted" was wrong). The OpenAI dashboard at the time showed only 37,912 input (= Conductor); whether the Materializer is counted, and whether other calls (e.g. Context Extraction) appear in the log, are (unverified) and need further reconciliation. (2) The e2e_script endpoint returns a plain-text script rather than JSON (handled); the smoke script contains a line `pd.read_csv(r"archeology."roman_cities"")` that does not look like a valid path, suggesting the script is for display rather than directly runnable (unverified). (3) The client.chat() real-time NDJSON parsing will only be verified in real runs in Step 3; for now the format has been confirmed only against saved streams. (4) The official repo has no LICENSE file; the metric logic was copied and the source is noted
- Next: Step 3 single-turn baseline (run_single_turn.py). First a trial run of 3 legal questions, 🔶 report the cost before running all 63 questions
- run_id: none

## [2026-10-11] Step 3.1 — Single-turn baseline script + legal 3-question trial
- What was done: Wrote harness/run_single_turn.py (new chat_id per question; use_memory=false, plan_mode=false; raw.jsonl resume from checkpoint; config.json; scores.csv; summary.md; verified_states.jsonl; --rescore re-scores only). Trial run on the first 3 legal questions
- Results / numbers: 3/3 correct (legal-easy-3/4/5, all easy questions); T recall 1.0, retrieval recall 1.0. Average time 132.8s/question (104–163s). Log tokens: input 197,782 / output 51,804 (3 questions total, about 66k/17k per question on average). At o4-mini pricing ($1.1/$4.4 per million, (unverified), defer to the official price list) about $0.45, about $0.15/question. run_id: trial_legal3_20261011
- Problems / deviations: **T recall definition corrected** — the first computation gave 0.0 because the keys of state.T are target tables named by the agent itself (e.g. identity_theft_reports_by_year), not source tables. Changed to take the lineage source tables from the ID rows of prov_steps and compare them with data_sources (re-scored with --rescore). Key point: the 3 legal questions are only easy questions and cannot be extrapolated to the full set. Running all 63 questions serially would take about 2.3 hours (at 133s/question)
- Next: 🔶 Report the cost and duration of the full 63 questions, and run only after the human confirms
- run_id: trial_legal3_20261011

## [2026-10-11] Step 3.2 — environment single-turn baseline (17 questions)
- What was done: Ran all 17 environment questions serially (use_memory=false, plan_mode=false, o4-mini). During the run, found and corrected the T recall definition twice: (1) state.T holds target tables named by the agent and cannot be compared directly; (2) prov_steps has four kinds of steps (projection/union/SQL/join), the source of a union is a regex, the from list in an SQL title is unreliable (it contains CTE aliases and dataset names), and the output table often has the same name as a source table. Newly wrote harness/lineage.py to parse lineage, and added T precision; re-scored with --rescore (agent not called again)
- Results / numbers: Accuracy 11/17 = 64.7% (numeric_exact 6/10, string_exact 4/5, list_exact 1/1, string_approximate 0/1); T recall 0.880, T precision 0.877, retrieval recall 0.945; average time 207.6s/question (82–518s); agent tokens total input 2,361,851 / output 496,275 (average 139k / 29k per question). At $1.1/$4.4 per million, about $4.8, about $0.28/question (higher than the 3 easy legal questions; hard questions cost more). run_id: baseline_single_turn_environment_20261011
- Problems / deviations: (1) Spot check of the 6 wrong questions: answer extraction was correct in all, the system itself answered wrongly (e.g. easy-1 4.801 vs 4.796; hard-16 75 vs 60). (2) environment-hard-19: the question wording is ambiguous ("different or the same … answer True/False"); the system judged the years to be inconsistent and answered True, gold answer is False; needs manual review, may be a benchmark issue. (3) environment-hard-17 has 23 lineage source tables while the gold needs only 2; the system over-retrieves, and T precision reflects this. (4) hard-7 produced no (T,S) (T is empty), answer 4.45 vs 10.87. (5) Dashboard reconciliation is still not done (the total should be about 240k input already, plus this run's 2.36M)
- Next: 🔶 Report to the human, and after confirmation run wildfire (18 questions), and finally the remaining 25 legal questions
- run_id: baseline_single_turn_environment_20261011

## [2026-10-11] Pre-push — English primary docs + Chinese copies
- What was done: Made English the primary language of the repo for teammates. `CLAUDE.md`, `PROGRESS.md`, `README.md`, `notes/*.md` are now English; the Chinese originals are kept in `docs/zh/` (`*.zh.md`). All comments, docstrings, messages and report text in `harness/*.py`, `configs/baseline.env`, `.gitignore` translated to English. Added `--resummary` to `harness/run_single_turn.py` to regenerate `summary.md` from `scores.csv` + `config.json` without any LLM/backend call; used it to regenerate the English summaries of the two existing runs and translated the `note` in their `config.json`.
- Results / numbers: no Chinese left outside `docs/zh/` (checked by grep). `harness/test_score.py`: 10 passed. For every harness file, the code is identical to the pre-translation version once docstrings/comments are ignored, and every non-Chinese string literal (regexes, JSON keys, CSV columns, prompts) is unchanged (checked via AST). Regenerated summaries show the same numbers as before (environment 11/17 = 64.7%).
- Problems / deviations: translation was done by sub-agents and then independently verified as above. `docs/zh/` copies are snapshots; from now on both versions of `PROGRESS.md` are updated together. Not yet pushed.
- Next: commit and push after the human reviews the file list; then run wildfire (18 questions, est. $3–5), then the remaining 25 legal questions.
- run_id: none

## [2026-10-11] Shared Neon PostgreSQL connection
- What was done: Configured local ignored environment files for the shared Neon database; added an English credential-free connection template and setup guide.
- Results / numbers: Read-only authentication and SELECT 1 succeeded; client-side TLS verified using psycopg. No schema or data was changed.
- Problems / deviations: Application startup and schema initialization were not tested. Credentials are excluded from tracked files.
- Next: Verify backend startup against Neon before implementing Schema Memory.
- run_id: none

## [2026-10-11] Neon application bootstrap and Schema Memory storage
- What was done: Added an additive backend entry point reusing the pinned upstream app and a separate schema_memories table with authenticated create/list/delete routes. Kept upstream source, dataset databases, and prebuilt indices unchanged. Local startup uses a private admin password rather than the baseline example password.
- Results / numbers: Full app startup and admin login succeeded against Neon. Existing Knowledge Store create/list/delete and Schema Memory JSON round trips passed. Cross-user listing/deletion, unauthenticated writes, ownership spoofing, and pagination validation were checked. Live integration tests: 2 passed; existing scoring tests: 10 passed. HTTP health, login, schema-memory listing, and logout passed on port 8001. Five application tables confirmed. Temporary test users and memory records were cleaned up.
- Problems / deviations: Upstream logs bearer tokens; runtime logs remain local and ignored, and logging was suppressed during authenticated integration tests. The local environment reuses existing installed packages; baseline experiment dependency parity was not verified. No LLM calls, benchmark reruns, embeddings, retrieval, or Conductor injection were performed. Schema Memory entries are caller-reviewed states; this API does not certify convergence.
- Next: Add history ingestion and user/domain-scoped retrieval, then connect retrieved Schema Memory to the Conductor and UI under a separate experimental condition.
- run_id: temporary-connectivity-test (test records removed)

## [2026-10-11] Isolate OpenAI settings and verify a real analysis
- What was done: Fixed the team launcher to prioritize the local .env over inherited agent settings and select the explicit OPENAI_BASE_URL, defaulting to the official API. Added an explicit official endpoint to the baseline template and an opt-in regression check of the instantiated model client.
- Root cause: The desktop environment exported a local model proxy. For the actual Conductor prompt, that proxy returned native tool_calls with empty text; Pneuma expects JSON/text and does not execute those injected tools. Direct official API authentication and a small JSON completion succeeded with the locally configured key.
- Results / numbers: Restarted the backend and used a fresh environment session with use_memory=False and plan_mode=False. The original single-turn question completed in 159.85 seconds, retrieved water_body_testing_2013, but returned an unsupported 4.082% with is_S_executed=False. An explicit follow-up requesting all rows and violation=True, with actual script execution, completed in 27.72 seconds: 15,388 samples, 738 violations, 4.796%; is_S_executed=True, one provenance step. Independent read-only SQL matched 4.796%. Regression/storage/scoring tests: 13 passed.
- Problems / deviations: The original single-turn answer remains incorrect; the successful follow-up is NOT a passing single-turn baseline. The launcher fix resolves endpoint/credential interference, not the upstream agent's tendency to answer without execution. Model calls were made for diagnostics and this analysis. Full responses and scripts are retained only under ignored .local/, with credentials excluded from tracked files. Existing dataset databases were unchanged and retrieval indices were not rebuilt. Chroma query-time persistence changed two local binary index files (data_level0.bin and length.bin); these runtime writes were not committed. Upstream source code remains unchanged.
- Next: Use explicit execution requests during development; separately evaluate an execution-evidence guard before saving analysis states as trusted Schema Memory.
- run_id: local-environment-2013-endpoint-fix (fresh session plus one explicit follow-up)

## [2026-10-11] Schema Memory UI implementation and CPU limit
- What was done: Added the team UI under ui/, separate Knowledge Store and Schema Memory controls, reviewed-analysis saving, source-session display, and an opt-in text-retrieval chat route. Added user/domain-scoped PostgreSQL text search and request-local Conductor context. Fixed saving internal Table objects by extracting column structure from their DataFrames.
- Results / numbers: Before the interruption, the UI production build and 50 targeted UI tests passed; 14 backend/scoring tests passed, including scoped retrieval and streamed context on/off. A real save exposed a Table serialization bug, which was corrected and covered by an additional test. The full UI suite initially had three outdated port expectations, which were updated. Final reruns and the real Schema Memory analysis were interrupted; no completed memory-enabled analysis result was retained.
- Problems / deviations: The user reported 99% CPU. The current process inspection found no running project UI/backend/test processes. No attribution of the earlier CPU spike is confirmed. Added one-thread limits for native Python numeric libraries and one Next build worker; these are parallelism limits, not a hard CPU percentage cap. Kept servers stopped and did not repeat model calls or builds after that report.
- Next: Finish the low-parallelism final checks and the UI save/recall smoke test before treating this feature as fully verified.
- run_id: none (incomplete Schema Memory smoke test)

## [2026-10-11] Schema Memory recall and grounded response verification
- What was done: Completed local UI recall testing with a user-reviewed 2013 environment history. Added a final-response guard that uses the actual successful execution preview when generated prose introduces unsupported numeric values. The guard applies equally to memory-on and memory-off requests and makes no additional model calls.
- Results: The supplied-memory event identified the stored source session. Execution logs and independent CSV counting confirmed 15,388 samples, 738 violations, and 4.796%. The user observed an off-condition clarification request and an on-condition computed answer for a reference to the previous scope. Final checks passed: 422 UI tests, TypeScript type checking, and 10 live backend/response-guard tests. Staged changes passed credential scanning.
- Limitations: This is one development comparison, not aggregate evidence of improved accuracy. The numeric guard is conservative and does not certify scope, semantic correctness, or invented nonnumeric claims.
- Next: Repeat fresh-chat comparisons with held-out tasks and user-defined scopes, keeping response safeguards constant across experimental conditions.

## [2026-10-18] Opt-in experiment evidence logging
- Added `experiment_runs`, `experiment_turns`, and `experiment_evaluations` to the existing PostgreSQL database using additive startup migrations.
- Added authenticated run creation, bounded multi-turn experiment chat, owner-scoped evidence retrieval/JSONL export, and append-only evaluation records.
- Captured selected memory snapshots before execution, actual memory prompt construction, per-turn action inputs/results/errors, planning transcripts, and final T/S/provenance when available. No automatic misuse or convergence verdict is inferred from retrieval or successful execution.
- Preserved failed/empty/disconnected turns, separated ordinary chat and experimental namespaces, and excluded experiment tables from memory retrieval.
- Extended the Python client with explicit experiment support; full multi-turn simulation and an experiment UI are not included.
- Validation: 21 distinct tests passed across the audit, trace, client, and numeric-guard suites; affected disconnect/error paths were rerun after cleanup changes. Live tests used temporary database records and mocked model execution, with no paid inference. Staged credentials scanning passed. See docs/EXPERIMENT_LOGGING.md for evidence limits, reproducibility controls and usage.

## [2026-10-18] Universal conversation logging, separate from Schema Memory
- Corrected logging scope: every authenticated UI/direct API conversation now uses the same audit capture, including memory off, plan replies and errors; formal experiments remain optional metadata.
- Renamed the existing experiment turn table to `conversation_turns` in place and made run/task IDs optional, preserving existing turn IDs and evaluation FKs. Added owner-scoped listing, evidence retrieval and JSONL export for general conversations.
- Moved PostgreSQL connection setup into an independent shared database module. Memory storage and audit storage are separate; neither chat-log rows nor evaluations are included in memory retrieval.
- Existing unrelated local UI changes are intentionally excluded from this branch commit.
- Validation: 27 distinct tests passed across the existing audit/trace/guard/client checks and new UI/API, plan-response, owner-export and migration checks. No paid model calls were made.
