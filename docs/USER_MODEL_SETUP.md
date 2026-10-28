# User model setup

Normal users only configure the model that generates answers. No judge, reference answers or benchmark settings are required.

Add the settings from configs/user-model.env.example to the existing application .env (backend.app), alongside the existing database, dataset and embedding configuration:

```dotenv
LLM_PROVIDER=codex_cli
EXECUTION_CLI_MODEL=
CLI_LLM_TIMEOUT_SECONDS=600
```

Supported providers: openai_api (existing default), codex_cli, claude_cli. For Codex, run `codex login`; for Claude, run `claude auth login` using the relevant subscription account. CLI models are optional; empty values use the CLI default. Start backend.app through the existing launch procedure. Changing settings requires a server restart.

Other launchers must load/export execution settings and install the provider before importing upstream main. Existing API users retain their current key/model configuration. Embedding is configured separately and may still require an API key. Subscription model adapters are implemented but have not yet been validated with live end-to-end inference.

Research-only scoring configuration belongs in research/.env or the research process environment. The normal application does not invoke the scoring harness. See ../research/README.md for benchmark use.

## Research use

Research users must additionally configure execution and scoring providers separately; see [research setup and missing-configuration policy](../research/README.md#required-setup-and-missing-configuration-behavior). This requirement does not apply to ordinary conversations. Mandatory research preflight validation is documented policy and is not yet enforced: omitted settings currently retain API defaults.
