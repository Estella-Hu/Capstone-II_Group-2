# Capstone II — Pneuma-Seeker Baseline Reproduction (Group 2)

> Chinese version: [docs/zh/README.zh.md](docs/zh/README.zh.md)

Research question: can a user's long-term memory help Pneuma-Seeker infer latent data needs faster. The current phase only reproduces the baseline and the Knowledge Store. See `CLAUDE.md`, `docs/`, `PROGRESS.md` for details.

## Preparing the upstream code (not inside this repo)
```bash
git clone https://github.com/TheDataStation/pneuma-seeker.git pneuma-seeker
cd pneuma-seeker && git checkout de2ef5c4eefba2658cb7960574c595b1a67db2d2
```
Then copy `configs/baseline.env` to `pneuma-seeker/.env` and fill in your own `OPENAI_API_KEY` (never commit it).

## Directories
- `harness/` experiment scripts　`patches/` patches to upstream　`configs/` env templates　`results/` results of each run　`notes/` analysis notes

## One-command rerun
To be added once the harness is complete.

## Shared PostgreSQL
See [the Neon setup guide](docs/NEON_SETUP.md) and [credential-free connection template](configs/neon.env.example). Keep database credentials in your local `.env` only.

## Schema Memory storage extension
See [Schema Memory setup and API](docs/SCHEMA_MEMORY.md). Run `python -m uvicorn backend.app:app --host 127.0.0.1 --port 8001` from this repository with the upstream dependencies installed and the local `.env` configured. The extension preserves upstream datasets and indices and adds user-scoped storage only.

### Experiment evidence logging

For automatic, owner-scoped PostgreSQL logging of every UI/API conversation,
memory snapshots, execution evidence, and separate experiment evaluations, see
[Experiment Logging](docs/EXPERIMENT_LOGGING.md). Logs are independent of Schema Memory.

## User setup and research setup

For ordinary conversations, configure only the execution provider using [User model setup](docs/USER_MODEL_SETUP.md). No scoring account or reference answers are required.

For benchmark runs, extraction, scoring and experiment reports, use the separate [Research workspace](research/README.md). Existing harness scripts and result locations remain compatible.
