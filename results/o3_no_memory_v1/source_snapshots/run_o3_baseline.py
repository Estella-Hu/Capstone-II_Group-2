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

ROOT = Path(__file__).resolve().parents[2]
TEAM = ROOT / 'Capstone-II_Group-2'
UP = ROOT / 'pneuma-seeker-untouched'
OUT = TEAM / 'results/20261026_o3_original_no_memory_63'
PRIVATE = ROOT / 'output/pneuma-untouched'
LOG = PRIVATE / 'backend.log'
BASE = 'http://127.0.0.1:8000'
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
    if 'pneuma-seeker-untouched/.venv/bin/python -m uvicorn pneuma_seeker.main:app' not in cmd:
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
    cid = 'o3-63-' + q['id']
    payload = {'chat_id': cid, 'dataset_name': q['domain'], 'message': q['query'],
               'use_memory': False, 'plan_mode': False}
    write(folder / 'request.json', payload)
    rec = {'id': q['id'], 'domain': q['domain'], 'split': q['proposed_role'], 'chat_id': cid,
           'started_at_utc': now(), 'server_status': 'running', 'first_attempt_only': True,
           'finished': False, 'timeout_enforced': False, 'memory_before': memory_counts()}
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


def summarize(qs, phase, active=None):
    rows, verified = [], []
    tables = json.loads((OUT / 'dataset_tables.json').read_text())
    for q in qs:
        folder = OUT / 'evaluation' / q['id'] / 'attempt_1'
        if not (folder / 'score.json').exists():
            continue
        rec = json.loads((folder / 'attempt.json').read_text())
        sc = json.loads((folder / 'score.json').read_text())
        state = json.loads((folder / 'state.json').read_text()) if (folder / 'state.json').exists() else {}
        st = state.get('state') or {}
        src, unknown = source_tables(state.get('prov_steps'), set(tables[q['domain']]), q['domain'])
        retrieved = set((state.get('retrieved_tables') or {}).keys())
        recall, precision = recall_precision(q['data_sources'], src)
        row = dict(id=q['id'], domain=q['domain'], split=q['proposed_role'], answer_type=q['answer_type'],
                   correct=sc['correct'], extracted=sc.get('extracted'), gold=q['gold'], status=rec['server_status'],
                   elapsed_s=rec['elapsed_s'], timeout=rec['timeout_enforced'], error=rec.get('error', ''),
                   input_tokens=rec['usage'].get('input_tokens'), output_tokens=rec['usage'].get('output_tokens'),
                   t_recall=recall, t_precision=precision,
                   retrieved_recall=recall_precision(q['data_sources'], retrieved)[0],
                   source_tables=sorted(src), unknown_prov_steps=unknown, metrics=sc.get('metrics', {}))
        rows.append(row)
        if sc['correct'] and st:
            verified.append(dict(id=q['id'], domain=q['domain'], T=st.get('T'), S=st.get('S'),
                                 source_tables=sorted(src), prov_steps=state.get('prov_steps'),
                                 is_S_executed=st.get('is_S_executed')))
    write(OUT / 'scores.json', rows)
    if rows:
        with (OUT / 'scores.csv').open('w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (OUT / 'verified_states.jsonl').write_text(''.join(json.dumps(v, ensure_ascii=False)+'\n' for v in verified))
    write(OUT / 'evaluation_status.json', {'phase': phase, 'updated_at_utc': now(), 'planned': 63,
          'attempted': len(list(OUT.glob('evaluation/*/attempt_1/attempt.json'))), 'scored': len(rows),
          'completed': sum(r['status']=='completed' for r in rows), 'correct': sum(r['correct'] for r in rows),
          'timeouts': sum(r['timeout'] for r in rows), 'active_task': active})
    lines = ['# Original Pneuma-Seeker o3 — No Memory', '',
             'Model: o3-2025-04-16. Original backend on port 8000; original UI on port 3001.',
             'One original question per fresh session. No capstone prompt policy, answer guard or API adapter.',
             'First attempt only; 25-minute hard deadline; failures count incorrect.',
             'Scorer unchanged from prior experiments. These are strict team scores, not guaranteed identical to paper scoring.', '']
    for label, subset, n in [('All 63 questions', rows, 63), ('Fixed 43-question comparison', [r for r in rows if r['split']=='test'],43)]:
        total = sum(r['elapsed_s'] for r in subset)
        lines += ['## '+label, '', '| Metric | No Memory (o3) |', '|---|---|',
                  f'| Scored | {len(subset)}/{n} |',
                  f'| Correct answers | {sum(r["correct"] for r in subset)}/{len(subset)} |',
                  f'| Accuracy | {sum(r["correct"] for r in subset)/len(subset):.1%} |' if subset else '| Accuracy | Pending |']
        for d in ['legal','wildfire','environment']:
            ds=[r for r in subset if r['domain']==d]
            lines.append(f'| {d.title()} | {sum(r["correct"] for r in ds)}/{len(ds)} · {sum(r["correct"] for r in ds)/len(ds):.1%} |' if ds else f'| {d.title()} | Pending |')
        lines += [f'| Average time per question | {total/len(subset)/60:.2f} min |' if subset else '| Average time | Pending |',
                  f'| Total question processing time | {total/3600:.2f} h |',
                  f'| Timeouts | {sum(r["timeout"] for r in subset)} |',
                  f'| Failed/incomplete | {sum(r["status"]!="completed" for r in subset)} |',
                  f'| Mean source-table recall | {sum(r["t_recall"] for r in subset)/len(subset):.3f} |' if subset else '| Mean source-table recall | Pending |',
                  f'| Mean source-table precision | {sum(r["t_precision"] for r in subset)/len(subset):.3f} |' if subset else '| Mean source-table precision | Pending |', '']
    total_in=sum(r['input_tokens'] or 0 for r in rows);total_out=sum(r['output_tokens'] or 0 for r in rows)
    lines += [f'Component-log tokens: input {total_in:,}; output {total_out:,}.',
              f'Uncached rate estimate for logged agent tokens: ${(total_in*2+total_out*8)/1e6:.2f}.',
              'This estimate excludes grading and calls not captured by component logs; cache discounts and incomplete timeout usage are not reconciled. It is not an invoice.',
              'Total question time is the sum of per-question request durations; excludes setup and grading.',
              'Partial results are provisional until all 63 tasks have been scored.',
              'No Schema Memory experiment was run. Previous OpenAI 5 mini results are a separate protocol/model and must not be presented as an o3 memory comparison.', '',
              '## Per-question results', '', '| ID | Correct | Extracted | Gold | Minutes | Status |', '|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f'| {r["id"]} | {r["correct"]} | {str(r["extracted"]).replace("|","/")[:100]} | {str(r["gold"]).replace("|","/")[:100]} | {r["elapsed_s"]/60:.2f} | {r["status"]} |')
    (OUT / 'summary.md').write_text('\n'.join(lines)+'\n')
    return rows


def main():
    os.umask(0o077)
    OUT.mkdir(parents=True, exist_ok=True)
    lock=(OUT / '.worker.lock').open('a');fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    v=dotenv_values(UP / '.env')
    assert v['LLM_PATH']=='o3-2025-04-16'
    for key in ['ENABLE_MEMORY_LAYER','ENABLE_MEMORY_AUTO_EXTRACTION','ENABLE_WEB_SEARCH','ENABLE_WEB_CRAWL']:
        assert v.get(key,'false').lower()=='false'
    backend_pid();memory_counts()
    paths=subprocess.check_output(['git','-C',str(UP),'diff','--name-only'],text=True).splitlines()
    assert all('/indices/pneuma/' in p and p.endswith('.bin') for p in paths), paths
    manifest_path=TEAM/'results/prior-model-single-turn/manifest.json'
    manifest=json.loads(manifest_path.read_text());qs=manifest['questions'];assert len(qs)==63
    for d in ['legal','wildfire','environment']:
        source={q['id']:q for q in json.loads((UP/f'data_src/{d}/{d}_tabular.json').read_text())}
        for q in [q for q in qs if q['domain']==d]:
            assert q['query']==source[q['id']]['query'] and q['gold']==source[q['id']]['answer']
    if not (OUT/'config.json').exists():
        write(OUT/'manifest.json',manifest)
        snapshots={}
        for rel in ['requirements.txt','src/pneuma_seeker/shared/config.py','src/pneuma_seeker/main.py',
                    'src/pneuma_seeker/services/language_model/impl/openai_llm.py']:
            snapshots[rel]=digest(UP/rel)
        snapshots['harness/score.py']=digest(TEAM/'harness/score.py')
        snapshots['harness/lineage.py']=digest(TEAM/'harness/lineage.py')
        for d in ['legal','wildfire','environment']:
            path=UP/f'src/pneuma_seeker/services/db/datasets/{d}/{d}.db'
            snapshots[str(path.relative_to(UP))]=digest(path)
        write(OUT/'config.json',{'created_at_utc':now(),'model':v['LLM_PATH'],'upstream_commit':subprocess.check_output(['git','-C',str(UP),'rev-parse','HEAD'],text=True).strip(),
             'env_switches':{k:val for k,val in v.items() if k in ['LLM_PATH','USE_AZURE_LLM','USE_AZURE_EMBED_MODEL','ENABLE_MEMORY_LAYER','ENABLE_MEMORY_AUTO_EXTRACTION','ENABLE_WEB_SEARCH','ENABLE_WEB_CRAWL']},
             'deadline_s':DEADLINE,'original_code_no_runtime_patches':True,'single_turn_policy_added':False,
             'extract_model':EXTRACT_MODEL,'judge_model':JUDGE_MODEL,'hashes':snapshots,
             'manifest_sha256':digest(manifest_path),'invocation':'original /api/chat/ endpoint, serial, fresh chat_id per task',
             'warm_index_files':paths,'reasoning_effort':'not explicitly supplied; upstream/provider default',
             'estimated_cost_usd_range':[10,35],'pricing_source':'https://developers.openai.com/api/docs/models/o3'})
    client=Client(BASE,LOG)
    backup_and_clear(client)
    if not (OUT/'dataset_tables.json').exists():
        write(OUT/'dataset_tables.json',{d:client.dataset_tables(d) for d in ['legal','wildfire','environment']})
    order=list(qs);random.Random(42).shuffle(order)
    smoke=[next(q for q in qs if q['domain']==d) for d in ['legal','wildfire','environment']]
    order=smoke+[q for q in order if q not in smoke]
    write(OUT/'evaluation_order.json',[q['id'] for q in order])
    for i,q in enumerate(order,1):
        folder=OUT/'evaluation'/q['id']/'attempt_1'
        if (folder/'score.json').exists():
            continue
        summarize(qs,'running',q['id'])
        print(f'[{i}/63] {q["id"]} starting',flush=True)
        if not (folder/'attempt.json').exists():
            rec=run_question(client,q,folder)
        else:
            rec=json.loads((folder/'attempt.json').read_text())
        grade(q,folder)
        rows=summarize(qs,'running')
        print(f'[{i}/63] {q["id"]} {rec["server_status"]}, {rec["elapsed_s"]:.1f}s; scored={len(rows)}, correct={sum(r["correct"] for r in rows)}',flush=True)
    memory_counts()
    summarize(qs,'complete')
    print('COMPLETE: '+str(OUT/'summary.md'),flush=True)


if __name__=='__main__':
    try:
        main()
    except BaseException as exc:
        write(OUT/'attention_notice.json',{'time_utc':now(),'error':type(exc).__name__+': '+str(exc)})
        print('STOPPED:',type(exc).__name__,str(exc),flush=True)
        raise
