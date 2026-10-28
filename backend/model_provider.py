"""Install before importing upstream main; default leaves upstream untouched."""
import os


def install_model_provider():
    provider = os.getenv('LLM_PROVIDER', 'openai_api')
    if provider == 'openai_api':
        return
    if provider not in {'codex_cli', 'claude_cli'}:
        raise ValueError(f'Unsupported LLM_PROVIDER: {provider}')
    from backend.cli_llm import CLILLM
    from pneuma_seeker.services.language_model import model_factory
    from pneuma_seeker.services.core.api import language_model
    model_factory.get_llm = lambda config: CLILLM
    language_model.get_llm = model_factory.get_llm
