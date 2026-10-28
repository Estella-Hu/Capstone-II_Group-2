import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from backend.cli_llm import complete
from harness import score


def test_codex_subscription_and_final_output(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'must-not-inherit')
    def run(cmd, **kwargs):
        assert 'OPENAI_API_KEY' not in kwargs['env']
        assert 'forced_login_method="chatgpt"' in cmd
        Path(cmd[cmd.index('-o') + 1]).write_text('{"answer":42}')
        return SimpleNamespace(returncode=0, stdout=json.dumps({
            'type': 'turn.completed', 'usage': {'input_tokens': 9, 'output_tokens': 3}}))
    with patch('backend.cli_llm.subprocess.run', side_effect=run):
        text, usage = complete('codex_cli', [], json_mode=True)
    assert json.loads(text)['answer'] == 42
    assert usage['input'] == 9


def test_claude_error_does_not_become_answer(monkeypatch):
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'must-not-inherit')
    def run(cmd, **kwargs):
        assert 'ANTHROPIC_API_KEY' not in kwargs['env']
        assert cmd[cmd.index('--tools')+1] == ''
        return SimpleNamespace(returncode=0, stdout='{"is_error":true,"result":"quota"}')
    with patch('backend.cli_llm.subprocess.run', side_effect=run):
        with pytest.raises(RuntimeError):
            complete('claude_cli', [])


def test_claude_scoring_never_uses_api(monkeypatch):
    monkeypatch.setenv('SCORING_PROVIDER', 'claude_cli')
    with patch.object(score, '_client', side_effect=AssertionError('API called')):
        with patch('backend.cli_llm.complete', return_value=('{"answer":42}', {'provider':'claude_cli'})):
            assert score.extract_answer('question', '42', 'number')[0] == 42
        with patch('backend.cli_llm.complete', return_value=('Yes', {'provider':'claude_cli'})):
            assert score.judge_paraphrase('a','a')[0] is True


def test_failed_cli_never_falls_back():
    with patch('backend.cli_llm.subprocess.run', return_value=SimpleNamespace(returncode=1)):
        with pytest.raises(RuntimeError):
            complete('codex_cli', [])


def test_research_config_is_separate_and_environment_wins(monkeypatch, tmp_path):
    config = tmp_path / 'research.env'
    config.write_text('SCORING_PROVIDER=claude_cli\nSCORING_CLI_MODEL=research-model\n')
    monkeypatch.delenv('SCORING_PROVIDER', raising=False)
    monkeypatch.delenv('SCORING_CLI_MODEL', raising=False)
    monkeypatch.setenv('RESEARCH_ENV_FILE', str(config))
    assert score._scoring_provider() == 'claude_cli'
    assert score._scoring_setting('SCORING_CLI_MODEL') == 'research-model'
    monkeypatch.setenv('SCORING_PROVIDER', 'openai_api')
    assert score._scoring_provider() == 'openai_api'


def test_no_research_config_preserves_api_default(monkeypatch, tmp_path):
    monkeypatch.delenv('SCORING_PROVIDER', raising=False)
    monkeypatch.setenv('RESEARCH_ENV_FILE', str(tmp_path / 'absent.env'))
    assert score._scoring_provider() == 'openai_api'


def test_execution_adapter_preserves_messages_and_accumulates_usage(monkeypatch):
    from backend.cli_llm import CLILLM
    monkeypatch.setenv('LLM_PROVIDER', 'codex_cli')
    monkeypatch.setenv('EXECUTION_CLI_MODEL', 'test-model')
    messages = [{'role': 'system', 'content': 'instructions'},
                {'role': 'user', 'content': 'question'}]
    logger = SimpleNamespace(info=lambda *args: None)
    model = CLILLM(SimpleNamespace(), logger)
    with patch('backend.cli_llm.complete', return_value=('answer', {'input': 10, 'output': 2})) as call:
        responses, size = model.batch_chat([messages, messages])
    assert responses == ['answer', 'answer'] and size == 1
    assert call.call_args.args == ('codex_cli', messages)
    assert call.call_args.kwargs['model'] == 'test-model'
    assert model.total_input_tokens == 20 and model.total_output_tokens == 4
    model.reset_metrics()
    assert model.total_input_tokens == 0


def test_default_provider_does_not_import_upstream(monkeypatch):
    from backend.model_provider import install_model_provider
    monkeypatch.delenv('LLM_PROVIDER', raising=False)
    with patch.dict('sys.modules', {'pneuma_seeker': None}):
        install_model_provider()


def test_invalid_execution_provider_fails(monkeypatch):
    from backend.model_provider import install_model_provider
    monkeypatch.setenv('LLM_PROVIDER', 'typo')
    with pytest.raises(ValueError, match='Unsupported LLM_PROVIDER'):
        install_model_provider()
