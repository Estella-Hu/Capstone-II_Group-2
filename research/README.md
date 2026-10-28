# Research workspace

This optional workspace configures benchmark execution and evaluation. Ordinary users do not need to set it up. Shared model adapters stay in backend/; existing experiment programs stay in harness/ and historical results stay in results/ so old commands and records remain usable.

| Concern | Normal app | Research |
| --- | --- | --- |
| Answer generation | Execution provider | Same execution provider |
| Answer extraction and semantic judge | Not used | Separate scoring provider |
| Reference answers and accuracy | Not used | Existing benchmark harness |
| Conversation history | Existing application storage | Existing evidence plus results/<run_id>/ |

## Required setup and missing-configuration behavior

New research users must configure an execution provider and a scoring provider separately before running an experiment. Normal application users do not need research configuration or a scoring account.

Research execution policy:

- Explicitly set LLM_PROVIDER and SCORING_PROVIDER in the research environment.
- Authenticate each selected CLI with the intended subscription account. API providers require their corresponding credentials instead.
- Before starting a research run, check that both providers and their required credentials/login are available.
- If a required provider setting is missing, stop the research run and explain how to configure research/.env. Example: `Research scoring provider is missing. Set SCORING_PROVIDER in research/.env.`
- If authentication is missing, identify which provider requires login and provide its login command.
- If a configured provider fails, report the failure; do not automatically switch to a different provider or paid API.
- Record actual execution/scoring providers and models in the run evidence.

**Implementation status:** the mandatory preflight checks described above are the intended research policy, not yet an enforced research entrypoint. Currently, missing LLM_PROVIDER or SCORING_PROVIDER preserves the existing OpenAI API default; omission alone does not raise a configuration error. Do not interpret a successful startup as confirmation that subscription providers were selected. Explicitly configure and verify both providers before running. Existing CLI call failures already raise errors without API fallback. Strict preflight enforcement remains to be implemented.

## Codex execution + Claude evaluation

Authenticate with `codex login` and `claude auth login` using subscription accounts. Verify with `codex login status` and `claude auth status`.

From the repository root, create a separate local research configuration (do not overwrite an existing one):

```bash
cp -n research/configs/codex-claude.env.example research/.env
```

Edit research/.env to pin the intended EXECUTION_CLI_MODEL and SCORING_CLI_MODEL. In BOTH the research server shell and the harness shell, load the configuration:

```bash
set -a
source research/.env
set +a
```

Use a separate application .env, server port and results run ID for research. Configure the existing database, dataset and upstream path settings as usual. Add the research execution settings (LLM_PROVIDER, EXECUTION_CLI_MODEL) to that server's application .env, then start `python -m uvicorn backend.app:app --host 127.0.0.1 --port 8001` from the repository root. backend.app loads application .env with override=True, so conflicting execution settings there take precedence over exported settings. The research scoring settings remain in research/.env. Do not change the normal user's server configuration to start a research run.
Run the existing harness against the research server, specifying a new run ID and its supported server URL option. Check the chosen harness's `--help`; this folder does not automatically launch experiments or move results. For the existing baseline harness, for example, run `python harness/run_single_turn.py --help` before choosing the run arguments. Use a single-question trial before batch runs.

Scoring reads exported SCORING_PROVIDER / SCORING_CLI_MODEL first, then research/.env. RESEARCH_ENV_FILE can select a different scoring configuration file; it does not load execution settings into the backend. With neither setting present, scoring preserves the existing OpenAI API default. Normal application .env is still used for API credentials when the API scorer is selected, but not for selecting a research judge.

Record execution provider/model, scoring provider/model, CLI versions, authentication type, dataset/history freeze and source revision in each run config. Existing harness metadata may still contain historical API model constants, so audit that metadata before publishing CLI results. Claude judge results differ from historical GPT judge results and must be labeled separately. No automatic API fallback is implemented.

Embedding remains separately configured and may use a paid API. CLI adapters buffer responses and do not reproduce API temperature/seed/token limits. See [transport details](../docs/SUBSCRIPTION_MODELS.md). Live subscription inference and end-to-end experiments remain unverified; only mocked tests have run.
