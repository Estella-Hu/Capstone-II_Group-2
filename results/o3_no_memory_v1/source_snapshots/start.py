"""Start untouched upstream processes; does not import or patch application code."""
import os
from pathlib import Path
import re
import subprocess
import sys
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = ROOT / 'pneuma-seeker-untouched'
OUT = Path(__file__).resolve().parent
mode = sys.argv[1] if len(sys.argv) > 1 else 'backend'
env = os.environ.copy()
config = (UPSTREAM / 'src/pneuma_seeker/shared/config.py').read_text()
for key in re.findall(r'getenv\("([A-Z_0-9]+)"', config):
    env.pop(key, None)
for key in ['OPENAI_BASE_URL', 'OPENAI_API_BASE', 'PYTHONPATH', 'PYTHONHOME', 'PGOPTIONS', 'NEXT_PUBLIC_PNEUMA_API_BASE']:
    env.pop(key, None)
env.update({k: v for k, v in dotenv_values(UPSTREAM / '.env').items() if v is not None})
env['PGSSLMODE'] = 'prefer'
if mode == 'backend':
    env['PYTHONPATH'] = os.pathsep.join([str(OUT), str(UPSTREAM / 'src')])
    entrypoint = env.get('EXPERIMENT_AGENT_ENTRYPOINT', 'pneuma_seeker.main:app')
    command = [str(UPSTREAM / '.venv/bin/python'), '-m', 'uvicorn', entrypoint, '--host', '127.0.0.1', '--port', '8000']
    cwd = UPSTREAM / 'src/pneuma_seeker'
elif mode == 'ui':
    env['NEXT_PUBLIC_PNEUMA_API_BASE'] = 'http://localhost:8000'
    command = ['npm', 'run', 'dev', '--', '--hostname', '127.0.0.1', '--port', '3001']
    cwd = UPSTREAM / 'pneuma-seeker-ui'
else:
    raise SystemExit('Expected backend or ui')
log = OUT / (mode + '.log')
log.touch(mode=0o600, exist_ok=True)
log.chmod(0o600)
with log.open('a') as stream:
    process = subprocess.Popen(command, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
(OUT / (mode + '.pid')).write_text(str(process.pid) + '\n')
print(mode, 'started with PID', process.pid)
