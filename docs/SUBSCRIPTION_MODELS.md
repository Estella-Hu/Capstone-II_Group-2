# Codex execution and Claude scoring

Existing API behavior remains the default. No upstream source or active .env is changed.

Normal users only need an execution provider; see [User model setup](USER_MODEL_SETUP.md).
Research setup lives in [research/README.md](../research/README.md).
Use the separate user and research configuration examples.

1. Run `codex login` and `claude auth login` interactively with your subscription accounts. Check `codex login status` and `claude auth status` before running an experiment.
2. Use research/configs/codex-claude.env.example in separate research shells as described in research/README.md. Scoring settings read exported variables or research/.env (override path with RESEARCH_ENV_FILE), never the normal application's .env.
3. Start the existing backend through backend.app with its usual upstream path setup. External launchers that import upstream directly must call backend.model_provider.install_model_provider() before importing upstream main.
4. Run the existing harness. Execution uses Codex; answer extraction and semantic paraphrase judgment use Claude. Numeric and list scoring remain deterministic. Remove settings or set both providers to openai_api to restore existing behavior.

Pin EXECUTION_CLI_MODEL and SCORING_CLI_MODEL when publishing results; empty values use each CLI default. Record provider, actual model, CLI version, login type and settings in the run config. Claude scoring changes the judge relative to historical official gpt-5-mini scoring; report this explicitly and do not combine results as if the judges were identical.

The adapter uses a fresh temporary directory and session for every call, passes the complete application conversation over stdin, disables Claude tools/MCP/customizations and requests read-only Codex execution with shell disabled. CLI system instructions still differ from direct API instructions. Codex CLI is not a raw model API. JSON output is validated. Streaming is buffered to one response. Temperature, seed and max_new_tokens are not reproduced by this transport. CLI failures and timeout propagate, with no API fallback. No retries are made automatically.

API keys/provider overrides are removed from child environments; Codex is forced to ChatGPT login. Claude uses its saved login (or explicitly supplied CLAUDE_CODE_OAUTH_TOKEN), with safe mode enabled. Verify account billing status: a saved Console/gateway login is not necessarily a subscription login. No credential files are read or copied by this adapter.

Embedding remains the existing separate implementation and may still use paid OpenAI API calls. Embedding model changes require a matching rebuilt index. Missing CLI token usage is returned as null in scorer metadata; legacy upstream cumulative counters use zero when unavailable. Cached tokens are separate and are not API cost estimates.

Validation: mocked subprocess tests only; no live subscription inference or full end-to-end experiment has been verified.
