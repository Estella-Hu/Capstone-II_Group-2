"""First-attempt evaluation through the original backend used by localhost:3001.

No application imports or runtime patches. Grading reuses the existing scorer.
"""
import csv
import fcntl
import hashlib
import json
import os
from pathlib import Path
import random
import re
import signal
import subprocess
import sys
import tarfile
import threading
import time
from datetime import datetime, timezone

import psycopg
import requests
from dotenv import dotenv_values

ROOT = Path('.')
TEAM = ROOT / 'Capstone-II_Group-2'
UP = ROOT / 'pneuma-seeker-untouched'
OUT = Path(__file__).resolve().parent
PRIVATE = OUT
LOG = PRIVATE / 'backend.log'
BASE = 'http://127.0.0.1:8002'
DEADLINE = 1500
sys.path.insert(0, str(TEAM / 'harness'))
from client import PneumaClient
from score import score_item, EXTRACT_MODEL, JUDGE_MODEL
from run_single_turn import recall_precision
from lineage import source_tables


def now():
    return datetime.now(timezone.utc).isoformat()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str) + '\n')
    tmp.replace(path)


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


class Client(PneumaClient):
    def _login(self):
        v = dotenv_values(UP / '.env')
        r = requests.post(BASE + '/api/auth/login', timeout=30,
                          json={'email': v['ADMIN_EMAIL'], 'password': v['ADMIN_PASSWORD']})
        r.raise_for_status()
        self._token = r.json()['access_token']
        return self._token


def memory_counts():
    v = dotenv_values(UP / '.env')
    with psycopg.connect(host=v['POSTGRES_HOST'], port=v['POSTGRES_PORT'],
                          dbname=v['POSTGRES_DB'], user=v['POSTGRES_USER'],
                          password=v['POSTGRES_PASSWORD'], connect_timeout=10) as c:
        n = c.execute('SELECT count(*) FROM memory_entries').fetchone()[0]
    if n:
        raise RuntimeError('Original Knowledge Store is nonempty')
    return {'memory_entries': n, 'schema_memory_code_loaded': False}


def backend_pid():
    pid = int((PRIVATE / 'backend.pid').read_text())
    cmd = subprocess.check_output(['ps', '-p', str(pid), '-o', 'command='], text=True)
    if 'pneuma-seeker-untouched/.venv/bin/python -m uvicorn observed_no_memory:app' not in cmd:
        raise RuntimeError('Backend is not the expected original process')
    return pid


def restart():
    subprocess.run([sys.executable, str(PRIVATE / 'start.py'), 'backend'], check=True)
    for _ in range(120):
        try:
            if requests.get(BASE + '/', timeout=1).ok:
                backend_pid()
                return
        except requests.RequestException:
            pass
        time.sleep(.5)
    raise RuntimeError('Backend did not restart within 60 seconds')


def backup_and_clear(client):
    receipt = OUT / 'chat_cleanup.json'
    if receipt.exists():
        return
    backup = PRIVATE / 'pre_o3_63_backup'
    backup.mkdir(exist_ok=True)
    chats = []
    offset = 0
    while True:
        data = client._get('/api/chat/sessions', params={'limit': 100, 'offset': offset})
        chats.extend(data['chats'])
        if not data.get('has_more'):
            break
        offset = data['next_offset']
    write(backup / 'session_list.json', chats)
    workspaces = UP / 'src/pneuma_seeker/services/db/workspaces'
    with tarfile.open(backup / 'workspace_backup.tar.gz', 'w:gz') as archive:
        for folder in workspaces.iterdir():
            if folder.is_dir() and re.fullmatch(r'[a-f0-9-]{36}', folder.name):
                archive.add(folder, arcname=folder.name)
    deleted = []
    for chat in chats:
        cid = chat['chat_id']
        write(backup / (cid + '.json'), client._get('/api/chat/chat/' + cid + '/history'))
        r = requests.delete(BASE + '/api/chat/' + cid, headers=client._headers(), timeout=30)
        r.raise_for_status()
        deleted.append(cid)
    remaining = client._get('/api/chat/sessions', params={'limit': 100})['chats']
    if remaining:
        raise RuntimeError('Chat cleanup incomplete')
    write(receipt, {'time_utc': now(), 'before': len(chats), 'deleted': deleted,
                    'after': len(remaining), 'backup': str(backup)})


def stage_stats(offset):
    with LOG.open('rb') as f:
        f.seek(offset)
        text = f.read().decode(errors='replace')
    times = re.findall(r'\[(Conductor|Materializer)\] \[OVERALL PROFILING\] Total Time taken: ([\d.]+)s \(CPU: ([\d.]+)s, LLM: ([\d.]+)s\)', text)
    steps = re.findall(r'\[Conductor\] \[STEP PROFILING\] Time taken: ([\d.]+)s \(CPU: ([\d.]+)s, LLM: ([\d.]+)s\)', text)
    safe = re.sub(r'(Validating token: )\S+', r'\1[REDACTED]', text)
    safe = re.sub(r'(?i)(Bearer\s+)\S+', r'\1[REDACTED]', safe)
    return {'overall': [{'component': c, 'total_s': float(t), 'cpu_s': float(p), 'llm_s': float(l)} for c,t,p,l in times],
            'conductor_steps': [{'total_s': float(t), 'cpu_s': float(p), 'llm_s': float(l)} for t,p,l in steps]}, safe


def run_question(client, q, folder):
    folder.mkdir(parents=True, exist_ok=True)
    cid = 'o3-nomemory-v3-' + q['id']
    retry_path = folder / 'retry_authorization.json'
    if retry_path.exists():
        retry = json.loads(retry_path.read_text())
        assert retry['question_id'] == q['id'] and retry['reason'] == 'credit_balance_exhausted'
        cid = retry['chat_id']
    payload = {'chat_id': cid, 'dataset_name': q['domain'], 'message': q['query'],
               'use_memory': False, 'plan_mode': False}
    write(folder / 'request.json', payload)
    rec = {'id': q['id'], 'domain': q['domain'], 'split': q['proposed_role'], 'chat_id': cid,
           'started_at_utc': now(), 'server_status': 'running', 'first_attempt_only': True,
           'finished': False, 'timeout_enforced': False, 'memory_before': memory_counts()}
    if retry_path.exists():
        rec.update(first_attempt_only=False, attempt_number=retry['attempt_number'], retry_reason='credit_balance_exhausted', prior_attempt_archive=retry['prior_attempt_archive'])
    write(folder / 'attempt.json', rec)
    pid = backend_pid()
    expired = threading.Event()
    def cancel():
        expired.set()
        try:
            os.killpg(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    timer = threading.Timer(DEADLINE, cancel)
    timer.daemon = True
    events = []
    offset = client._log_offset()
    start = time.monotonic()
    timer.start()
    try:
        with requests.post(BASE + '/api/chat/', json=payload, headers=client._headers(),
                           stream=True, timeout=(30, DEADLINE + 30)) as response:
            response.raise_for_status()
            with (folder / 'stream.jsonl').open('w') as stream:
                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        continue
                    event = json.loads(line)
                    events.append(event)
                    stream.write(json.dumps(event, ensure_ascii=False) + '\n')
                    stream.flush()
                    if event.get('sender') == 'done':
                        rec['finished'] = True
        if not rec['finished']:
            rec['error'] = 'Stream ended without done'
    except Exception as exc:
        rec['error'] = type(exc).__name__ + ': ' + str(exc)
    finally:
        timer.cancel()
        rec['elapsed_s'] = round(time.monotonic() - start, 3)
        rec['ended_at_utc'] = now()
        rec['timeout_enforced'] = expired.is_set()
        rec['usage'] = client.usage_since(offset, wait_s=2)
        rec['profiling'], safe_log = stage_stats(offset)
        (folder / 'backend.redacted.log').write_text(safe_log)
    answers = [e.get('text', '') for e in events if e.get('sender') == 'assistant']
    rec['assistant_text'] = answers[-1] if answers else ''
    if not rec['assistant_text'].strip():
        rec['error'] = rec.get('error') or 'No assistant answer'
    if expired.is_set():
        rec['error'] = 'Hard deadline: 1500 seconds; local backend process group terminated'
    rec['server_status'] = 'timeout' if expired.is_set() else ('failed' if rec.get('error') else 'completed')
    if not expired.is_set():
        try:
            write(folder / 'state.json', client.get_state(cid))
            (folder / 'e2e_script.txt').write_text(client.get_e2e_script(cid))
        except Exception as exc:
            rec['state_error'] = type(exc).__name__ + ': ' + str(exc)
    rec['memory_after'] = memory_counts()
    write(folder / 'attempt.json', rec)
    with (OUT / 'raw.jsonl').open('a') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if expired.is_set():
        restart()
        client._token = None
    return rec


def grade(q, folder):
    path = folder / 'score.json'
    if path.exists():
        return json.loads(path.read_text())
    rec = json.loads((folder / 'attempt.json').read_text())
    if rec['server_status'] == 'running':
        raise RuntimeError('Interrupted first attempt requires inspection; not automatically repeated')
    if rec['server_status'] != 'completed':
        sc = {'correct': False, 'extracted': None, 'metrics': {}, 'error': rec.get('error')}
    else:
        sc = score_item(dict(q, answer=q['gold']), rec['assistant_text'])
    write(path, sc)
    return sc

