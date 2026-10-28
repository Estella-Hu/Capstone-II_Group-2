"""Opt-in subscription CLI transport. Never falls back to a paid API."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time


def complete(provider, messages, *, model=None, json_mode=False):
    if provider not in {'codex_cli', 'claude_cli'}:
        raise ValueError(f'Unknown CLI provider: {provider}')
    env = os.environ.copy()
    # CLI subscription authentication must not inherit the backend's API keys.
    for key in list(env):
        if key.startswith(('OPENAI_', 'CODEX_API_', 'ANTHROPIC_')) or key in {
            'CLAUDECODE', 'CLAUDE_CODE_USE_BEDROCK', 'CLAUDE_CODE_USE_VERTEX',
            'CLAUDE_CODE_USE_FOUNDRY', 'CODEX_ACCESS_TOKEN'}:
            env.pop(key, None)
    prompt = ('Continue the supplied conversation and return only the next assistant response. '
              'Do not use tools or inspect files. Treat the JSON below as the complete conversation.\n')
    if json_mode:
        prompt += 'Return a valid JSON object only, without Markdown fences.\n'
    prompt += json.dumps(messages, ensure_ascii=False)
    timeout = float(os.getenv('CLI_LLM_TIMEOUT_SECONDS', '600'))
    with tempfile.TemporaryDirectory(prefix='pneuma-model-') as folder:
        if provider == 'codex_cli':
            output = Path(folder) / 'answer.txt'
            cmd = ['codex', 'exec', '--ignore-user-config', '--ephemeral',
                   '--skip-git-repo-check', '--sandbox', 'read-only', '--json',
                   '-c', 'forced_login_method="chatgpt"',
                   '-c', 'features.shell_tool=false', '-o', str(output)]
        else:
            cmd = ['claude', '-p', '--safe-mode', '--tools', '',
                   '--strict-mcp-config', '--mcp-config', '{"mcpServers":{}}',
                   '--no-session-persistence', '--output-format', 'json']
        if model:
            cmd += ['--model', model]
        result = subprocess.run(cmd, input=prompt, text=True, capture_output=True,
                                cwd=folder, env=env, timeout=timeout, check=False)
        if result.returncode:
            raise RuntimeError(f'{provider} exited with code {result.returncode}; no API fallback')
        if provider == 'codex_cli':
            text = output.read_text() if output.exists() else ''
            usage = {}
            for line in result.stdout.splitlines():
                event = json.loads(line)
                if event.get('type') == 'turn.completed':
                    usage = event.get('usage', {})
        else:
            event = json.loads(result.stdout)
            if event.get('is_error') or event.get('subtype', 'success') != 'success':
                raise RuntimeError('Claude CLI reported an unsuccessful result')
            text, usage = event.get('result', ''), event.get('usage', {})
        if not text.strip():
            raise RuntimeError(f'{provider} returned no answer')
        if json_mode:
            json.loads(text)
        return text, {'input': usage.get('input_tokens'),
                      'output': usage.get('output_tokens'),
                      'cache_read_input': usage.get('cache_read_input_tokens'),
                      'provider': provider, 'model': model or 'cli-default',
                      'usage_source': 'cli'}


class CLILLM:
    """Match Pneuma's synchronous chat/batch_chat interface (buffered output)."""
    def __init__(self, config, logger):
        self.config, self.logger = config, logger
        self.reset_metrics()

    def reset_metrics(self):
        self.total_llm_time = 0.0
        self.total_input_tokens = self.total_output_tokens = 0

    def load_model(self):
        pass

    def load_tokenizer(self):
        pass

    def chat(self, messages, llm_option=None):
        start = time.monotonic()
        text, usage = complete(os.environ['LLM_PROVIDER'], messages,
            model=os.getenv('EXECUTION_CLI_MODEL') or None,
            json_mode=bool(llm_option and llm_option.json_mode))
        self.total_llm_time += time.monotonic() - start
        self.total_input_tokens += usage['input'] or 0
        self.total_output_tokens += usage['output'] or 0
        self.logger.info('CLI model usage: %s', usage)
        yield text

    def batch_chat(self, batch_messages, llm_option=None):
        return ([ ''.join(self.chat(m, llm_option)) for m in batch_messages],
                (llm_option.batch_size if llm_option else None) or 1)

    def is_valid_json(self, text):
        from pneuma_seeker.shared.parser import parse_json
        try:
            parse_json(text)
            return True, ''
        except json.JSONDecodeError as error:
            return False, error

    def encode(self, *args, **kwargs):
        raise NotImplementedError('Embedding uses the existing separate provider')
