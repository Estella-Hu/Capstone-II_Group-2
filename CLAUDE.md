# CLAUDE.md — Pneuma-Seeker Baseline Reproduction

> Chinese version: [docs/zh/CLAUDE.zh.md](docs/zh/CLAUDE.zh.md)

> This file is shared by Claude Code and the project members. Before starting any work, Claude Code reads this file and `PROGRESS.md`, then continues from the first unfinished step in `PROGRESS.md`.

---

## 1. Project Background (one paragraph)

We are a graduate capstone team, and our research question is: **can a user's long-term memory help Pneuma-Seeker infer the user's latent data needs faster?** Before adding our own memory method, we must first complete two things:

1. Reproduce the Pneuma-Seeker **baseline** (all memory turned off)
2. Reproduce its built-in **Knowledge Store** (called the Memory Layer in the code)

**The only goal of the current phase:** obtain trustworthy, reproducible baseline numbers and Knowledge Store behavior. **This phase does not implement our own memory method.**

References:
- [1] Pneuma Project, CIDR 2026, arXiv:2601.03618 (source of the simulated user and the convergence experiment)
- [2] Pneuma-Seeker, arXiv:2603.10747 (system architecture)
- Upstream code: https://github.com/TheDataStation/pneuma-seeker
- Dataset: KramaBench, https://github.com/mitdbg/Kramabench

---

## 2. Working Rules (Claude Code must follow)

0. **Explain first, then execute.** Before starting every step (including every subtask under each Step), you must first tell the human:
   - What this step does and why
   - Which commands will be run, or which files will be modified or created
   - Estimated time and API cost (if any)
   - Possible risks, or where the human's help is needed

   After explaining, **stop and wait for the human to explicitly reply "OK" or "continue"** (the human may confirm in English or Chinese, e.g. "OK", "continue", "可以", "继续"), and only then begin execution. After executing, briefly report the results, then move on to the explanation for the next step. Executing multiple steps back to back is not allowed.
1. **Do not modify upstream code unless this file explicitly allows it.** The only permitted change is the agent_learning switch in §7.3. Any modification to upstream must be saved as `patches/*.patch` and recorded in `PROGRESS.md`.
2. **Pin the upstream version.** Use commit `de2ef5c4eefba2658cb7960574c595b1a67db2d2` (2026-09-19). If an upgrade is needed, ask the human first.
3. **Control costs.** For any batch run of more than 10 questions, tell the human the "estimated number of calls and cost" before starting, and run only after getting confirmation. Do a trial run with archeology or 2 to 3 questions first.
4. **Never commit any secrets.** `.env` must be listed in `.gitignore`, and do not print API keys in logs.
5. **Every run must be traceable.** Each run produces `results/<run_id>/`, containing `config.json` (git commit, non-sensitive switches from .env, model, time), `raw.jsonl` (one line per question, saving the complete streamed response), `scores.csv`, and `summary.md`.
6. **Support resuming from checkpoints.** Batch scripts skip questions already completed in `raw.jsonl`.
7. **After completing each step, update `PROGRESS.md`**, stating what was done, what the result was, what problems were encountered, and what the next step is.
8. **When you reach a 🔶 checkpoint below, stop and wait for human confirmation.**
9. **Distinguish "verified" from "speculation".** When writing notes, any conclusion not confirmed by running the code or reading it must be tagged `(unverified)`.

---

## 3. Directory Structure

```
capstone/                      # our own repo
├── CLAUDE.md
├── PROGRESS.md                # progress log (maintained by Claude Code)
├── pneuma-seeker/             # upstream clone, pinned to the commit above, do not edit directly
├── patches/                   # minimal modifications to upstream
├── harness/
│   ├── client.py              # login, send chat, parse NDJSON, fetch state
│   ├── score.py               # scoring by answer_type
│   ├── run_single_turn.py     # single-turn baseline
│   ├── simulated_user.py      # simulated user
│   ├── run_multi_turn.py      # multi-turn convergence experiment
│   └── memory_tools.py        # clear, export, write memory_entries
├── configs/                   # .env templates (no secrets): baseline.env, ks_auto.env ...
├── results/<run_id>/
└── notes/
    └── knowledge_store_analysis.md
```

---

## 4. Key Facts Confirmed from the Upstream Code

(Source: reading the code at commit `de2ef5c`. Not yet verified by actually running it.)

### 4.1 Configuration
- Config class: `src/pneuma_seeker/shared/config.py`. The backend is started from the `src/pneuma_seeker/` directory and reads `../../.env`.
- ⚠️ `USE_AZURE_LLM` and `USE_AZURE_EMBED_MODEL` **default to `true` in the code**, and must be explicitly set to `false` in `.env`.
- The code default is `LLM_PATH=o3-2025-04-16`, while `.env.example` says `o4-mini`. **We use `o4-mini`.**
- `EMBED_MODEL_PATH` defaults to `text-embedding-3-small`. Building the index and querying must use the same embedding model.
- Other relevant switches: `MAX_CONDUCTOR_STEPS=10`, `MAX_MATERIALIZER_STEPS=10`, `ENABLE_PLAN_MODE=true`, `ENABLE_CONTEXT_EXTRACTION=true`.

### 4.2 API (all routes have the `/api` prefix)
- ⚠️ The `/index` written in quick_start.ipynb is outdated; **the correct address is `/api/index`**.
- `POST /api/auth/login`, request body `{"email","password"}`, returns `access_token`. Use `ADMIN_EMAIL` and `ADMIN_PASSWORD` from `.env`.
- `POST /api/index/`, request body `{"dataset_name", "connector_config": {"type":"csv","directory_path","metadata_path"}, "overwrite", "schema_summaries"}`. Index building runs asynchronously in the background; use `GET /api/index/{dataset_name}/latest` to check progress.
- `POST /api/chat/`, request body `{"chat_id","dataset_name","message","use_memory":bool,"plan_mode":bool}`, with `Authorization: Bearer <token>`.
  - Returns an **NDJSON stream** (`application/x-ndjson`), each line in the format `{"sender","text","time_stamp"}`.
  - `sender` takes the values `log`, `assistant` (the final reply), `plan`, `done`, `heartbeat`.
- `GET /api/chat/state/{chat_id}` returns the current (T, S): `T` (table_id → data preview), `S` (script), `is_S_executed`, and other fields.
- `GET /api/chat/e2e_script/{chat_id}` returns the complete Python script generated by the Materializer.
- `GET/POST/PATCH/DELETE /api/memory/entries` are used to create, read, update, and delete memory entries.

### 4.3 Questions
- Location: `data_src/{legal,wildfire,environment,archeology}/{name}_tabular.json`
- Counts: legal 28, wildfire 18, environment 17, archeology 12. **The formal experiments use only the first three domains, 63 questions in total; archeology is used only for smoke tests.**
- Each question contains the fields: `id`, `query`, `answer`, `answer_type`, `data_sources` (the source tables used by the ground-truth answer, which can serve as a reference for T\*).
- Distribution of `answer_type`: numeric_exact 38, string_exact 19, string_approximate 7, numeric_approximate 6, list_exact 5.

### 4.4 Data
- The `.db` files for legal and environment are already under `src/pneuma_seeker/services/db/datasets/`.
- **The wildfire CSVs are not in the repo**; they need to be downloaded from the Google Drive link in `data_src/README.md` (**done by the human**).
- Pre-built indices for each domain are under `retriever/impl/indices/pneuma/`. Whether they can be used directly has not been verified.

### 4.5 Memory Layer (a.k.a. the Knowledge Store)
- Code locations: `services/db/memory/manager.py`, `services/db/pneuma_db.py` (Memory Layer part), `routers/chat.py` (`_MEMORY_EXTRACTION_SYS_PROMPT`), `conductor/main.py`, `conductor/prompt_factory.py::get_memory_context_prompt`
- Storage: the Postgres `memory_entries` table. Types include `user_preference`, `tribal_knowledge`, `agent_learning`, `table_metadata`, `column_metadata`.
- Writing: after each conversation turn, if `ENABLE_MEMORY_AUTO_EXTRACTION=true`, an LLM extracts up to 3 notes in a **background daemon thread**. `local` is stored as `user_preference`, and `global` is stored as `tribal_knowledge` (requires the user to have a group_id).
- Retrieval: at the start of each turn, BM25 retrieval is run with the user's utterance, taking `MEMORY_RETRIEVAL_TOP_K` entries (default 20) each for preferences and tribal knowledge, which are then injected into the Conductor as a "Remembered Context" system message.
- ⚠️ **Confounder:** `ENABLE_MEMORY_LAYER=true` **also** turns on the `agent_learning` cache (`action_set/impl/context_extraction.py`). This cache stores "question → answer" per dataset, does not distinguish between users, and reuses an entry directly when BM25 similarity is ≥ 0.6. See §7.3 for how to handle it.

---

## 5. Step Checklist

### Step 0: Environment setup + smoke test
- [x] Clone upstream under `capstone/` and `git checkout de2ef5c4`
- [x] Create the conda environment `pneuma_seeker_v2` (python 3.12.12), then `pip install -r requirements.txt`
- [x] Run `docker compose up postgres -d`
- [x] Write `configs/baseline.env` and copy it to `pneuma-seeker/.env`. Contents:
  ```
  OPENAI_API_KEY=<human fills in>
  LLM_PATH=o4-mini
  USE_AZURE_LLM=false
  USE_AZURE_EMBED_MODEL=false
  POSTGRES_HOST=localhost
  ENABLE_WEB_SEARCH=false
  ENABLE_WEB_CRAWL=false
  ENABLE_MEMORY_LAYER=false
  ENABLE_MEMORY_AUTO_EXTRACTION=false
  ```
- [x] Run `python -m pytest tests/` and record the failing tests. Failures do not necessarily block later steps; record them first.
- [x] Start the backend from the `src/pneuma_seeker` directory: `fastapi dev main.py > main.out 2>&1`, and confirm `http://localhost:8000/docs` opens.
- [x] Build the index for archeology (or use the pre-built index), manually call `/api/chat/` with 1 question, and confirm you get the `assistant` reply and `/state`.
- **Done criterion:** 1 archeology question runs end to end; record the elapsed time and token usage.

### Step 1: Data and indices
- [x] 🔶 Ask the human to download the wildfire CSVs and place them in the correct location. Determine the correct location by referring to `ingest_csv.py` and the `docker-compose` mount paths.
- [x] Build indices for legal, environment, and wildfire (if the pre-built indices are usable, record "used pre-built index" and explain why).
- [x] Check that the table counts are correct with `GET /api/chat/dataset_tables/{name}`.
- **Done criterion:** Tables can be retrieved for all three domains.

### Step 2: Harness infrastructure
- [x] `harness/client.py`: handles login (caching the token), sending chat (parsing NDJSON, saving all lines, handling heartbeat and timeouts), calling `get_state`, and calling `get_e2e_script`.
- [x] Token and cost recording: prefer taking them from the backend logs; if unavailable, record the total elapsed time per question in the harness and reconcile against the OpenAI usage dashboard. The recording method must be written into the notes.
- [x] `harness/score.py`: reuses the official KramaBench scoring (commit b2e0d77); rules are in `notes/scoring.md`. The official numeric_exact tolerance is one in ten thousand; for numeric_approximate the official scoring is only a continuous score, so we use relative error ≤ 1% (confirmed by the human); string_approximate uses the official judge gpt-5-mini; the answer in the reply is extracted with gpt-4.1-mini, and the raw reply before extraction is saved for each question.
- [x] Write unit tests for `score.py`.
- **Done criterion:** Test `score.py` with 5 handwritten (reply, ground-truth answer) examples, all correct.

### Step 3: Single-turn baseline
- [x] `run_single_turn.py`: create a new `chat_id` for each question, send the complete `query` directly with `use_memory=false` and `plan_mode=false`, and wait for `done`. Then save the `assistant` text, `/state` (T and S), the e2e script, and the elapsed time.
- [x] First do a trial run of 3 questions on legal.
- [ ] 🔶 Report the estimated cost, and run all 63 questions only after getting confirmation.
- [ ] Outputs:
  - Accuracy per domain
  - Per-question **T recall**: how many of the tables in `data_sources` appear in the final T (confirmed: the keys of `state.T` are target tables named by the agent itself and cannot be compared directly; the source tables must be recovered by tracing lineage along `prov_steps`, implemented in `harness/lineage.py`: it handles four kinds of steps, namely projection / union (the regex needs to be expanded) / SQL (the source tables are in the dataset-prefixed identifiers in the SQL code) / join, as well as the case where "the output table has the same name as a source table"; then compare with `data_sources`, reporting both T recall and T precision)
  - Average elapsed time and cost
- [ ] **Save "verified states":** for questions answered correctly, store their (T, S) in `results/<run_id>/verified_states.jsonl`. Later experiments will use these as (T\*, S\*) and as historical memory.
- **Done criterion:** `summary.md` has a complete results table and is compared with the numbers reported in paper [2] (if the paper has corresponding numbers).

### Step 4: Multi-turn baseline (convergence experiment)
- [ ] 🔶 First confirm whether the human has obtained the simulated-user prompt from the CIDR paper [1] (it may need to be requested from the authors). If not yet, use the provisional version below for now, mark `sim_user_prompt_version=provisional` in `config.json`, and replace it later.
- [ ] Provisional simulated user: use an LLM playing a domain expert who knows the hidden full question `query`. In the first turn it gives only a vague request (without revealing specific values, years, or filter conditions), and afterwards, based on the system's replies, supplies only part of the information at a time. When the need is satisfied, it outputs the fixed marker `[SATISFIED]`.
- [ ] It is recommended that the simulated user use a **different model** from the agent, to avoid the two "colluding with themselves". This needs human confirmation.
- [ ] Convergence criterion (from the proposal): the answer executed by the system matches the ground-truth answer (judged using `score.py`), **and** the simulated user has output `[SATISFIED]`. Cap of 15 turns.
- [ ] Record for each turn: the user's utterance, the system's reply, and the snapshot of (T, S) at that time. These snapshots are later used to compute the first-turn schema F1.
- [ ] First do a trial run on 5 questions, and read the conversations manually to check whether the simulated user "leaks the question too fast" or "is never satisfied".
- [ ] 🔶 Run the full set only after confirmation.
- **Done criterion:** Have the convergence rate, the average number of turns to converge, and the per-turn T recall curve. Can be compared with the roughly 4 turns reported in paper [1].

### Step 5: Reproduce the Knowledge Store (Memory Layer)
- [ ] Write `notes/knowledge_store_analysis.md`, explaining: what it stores, when it writes, how it retrieves, how it is injected into the prompt, which configuration options exist, and whether it is consistent with the description in §4.5, with the relevant code line numbers attached.
- [ ] Apply the patch in §7.3 so that the agent_learning cache can be turned off separately.
- [ ] `memory_tools.py`: implement three functions — clear the `memory_entries` table (called before each experiment run), export all current entries as jsonl, and bulk-write via `POST /api/memory/entries`.
- [ ] 🔶 Check whether the admin user has a `group_id`. If not, `tribal_knowledge` will not be written. It may be necessary to create a group via `/api/auth/groups` and assign the user to it.
- [ ] **Automatic population (condition B-auto):** set `ENABLE_MEMORY_LAYER=true`, `ENABLE_MEMORY_AUTO_EXTRACTION=true`, `ENABLE_AGENT_LEARNING_CACHE=false`. Replay the historical questions (the specific history/test split is decided by the human; start by taking half of each domain). **After each turn, wait for the background extraction to finish**: poll the entry count of `memory_entries` until it stops changing, or wait a fixed N seconds. Then export all entries and manually inspect their quality.
- [ ] **Manual population (condition B-manual, optional):** write hand-authored notes with `POST /api/memory/entries`; this approach is fully controllable and reproducible.
- [ ] Search the backend log `main.out` for `Memory context: found N relevant entries` to confirm that retrieval really happens, and count how many entries were injected per question.
- [ ] Run the test questions with `use_memory=true` and `false` respectively (single-turn first), and compare accuracy and T recall.
- **Done criterion:** The Knowledge Store can be populated stably and retrieved, and there is a small-scale A vs B comparison table. If stable population cannot be achieved, record the reason. As agreed in the proposal, in that case condition B can be downgraded to optional.

---

## 6. PROGRESS.md Format

```
## [YYYY-MM-DD] Step X.Y — <title>
- What was done:
- Results / numbers:
- Problems / deviations:
- Next step:
- run_id:
```

---

## 7. Known Pitfalls and How to Handle Them

### 7.1 Environment
- If Postgres is already running on the local machine, `docker compose` will conflict with it on port 5432. You can stop the local Postgres, or change the port and update `.env` accordingly.
- Index building is subject to OpenAI rate limits and is slow (the official note says about 4 minutes per dataset, using o3); this is normal.

### 7.2 Experiment contamination
- Use a new `chat_id` for every run. The server has a session cache (`SESSION_MANAGER_MAX_SESSIONS`).
- **`memory_entries` must be cleared between two runs** (unless the run is meant to test memory).
- During baseline runs, `ENABLE_MEMORY_LAYER` must be `false`. This way the agent_learning cache is also off.

### 7.3 agent_learning isolation patch (the only permitted upstream modification)
- Add `ENABLE_AGENT_LEARNING_CACHE` to `config.py` (default `true`, preserving the original upstream behavior).
- In `context_extraction.py` around line 99, change the condition to: `if dataset_name and self.config.ENABLE_MEMORY_LAYER and self.config.ENABLE_AGENT_LEARNING_CACHE:`
- Save it as `patches/001-agent-learning-flag.patch`. All condition B runs must set `ENABLE_AGENT_LEARNING_CACHE=false`, and this must be stated in the report.

### 7.4 Automatic memory extraction is asynchronous
- Extraction runs in a daemon thread and does not block the reply from returning. When replaying history, you must wait for extraction to finish before continuing; otherwise the memory will be incomplete.

---

## 8. Final Deliverables of This Phase

- [ ] Single-turn baseline results in `results/` (three domains, including accuracy, T recall, elapsed time, cost)
- [ ] `verified_states.jsonl` (verified (T\*, S\*))
- [ ] Multi-turn baseline results (convergence rate, number of turns to converge)
- [ ] `notes/knowledge_store_analysis.md` and the A vs B comparison table
- [ ] A reproducible harness (the README states that a single command can rerun it)
- [ ] `PROGRESS.md` fully records all steps
