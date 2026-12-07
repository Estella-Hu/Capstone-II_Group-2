"""Logged prompt-ladder baseline. One persistent session per question, no memory."""
import argparse,csv,fcntl,hashlib,json,os,re,shutil,signal,socket,subprocess,sys,threading,time,traceback,uuid
from pathlib import Path
from datetime import datetime,timezone
import anthropic,psycopg,requests
from dotenv import dotenv_values
from psycopg.rows import dict_row
ROOT=Path(__file__).resolve().parents[1];TEAM=ROOT/'Capstone-II_Group-2';UP=ROOT/'pneuma-seeker-untouched'
OUT=TEAM/'results/o3_no_memory_multiturn_v1';BASE='http://127.0.0.1:8003';MODEL='o3-2025-04-16';JUDGE='claude-sonnet-4-6'
PORTS = {1: 8003, 2: 8006, 3: 8007}
sys.path.insert(0,str(TEAM/'harness'))
from client import PneumaClient
from judge import build_extraction_prompt,parse_extraction,judge_turn
ENV=dotenv_values(UP/'.env');DEADLINE=1500
def now():return datetime.now(timezone.utc).isoformat()
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str)+'\n');tmp.replace(p)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call_judge(prompt):
    env=os.environ.copy()
    for k in ['ANTHROPIC_API_KEY','ANTHROPIC_AUTH_TOKEN','ANTHROPIC_BASE_URL']:env.pop(k,None)
    cmd=['claude','--safe-mode','-p','--model',JUDGE,'--tools','','--strict-mcp-config','--no-session-persistence','--output-format','json','--system-prompt','You extract committed answers from supplied text. Follow the user extraction instructions. Do not solve the question.']
    result=subprocess.run(cmd,input=prompt,text=True,capture_output=True,env=env,cwd='/tmp',timeout=180)
    if result.returncode:raise RuntimeError('Local Claude judge failed: '+safe(result.stderr or result.stdout))
    response=json.loads(result.stdout)
    if response.get('is_error'):raise RuntimeError('Local Claude judge error: '+safe(result.stdout))
    assert JUDGE in response.get('modelUsage',{}),'Unexpected judge model'
    return response,response['result']
def safe(text):
    for k,v in ENV.items():
        if v and len(v)>7 and re.search('key|token|password|secret',k,re.I):text=text.replace(v,'[REDACTED]')
    text=re.sub(r'(Validating token: )\S+',r'\1[REDACTED]',text)
    return re.sub(r'(?i)(Bearer\s+)\S+',r'\1[REDACTED]',text)
def db():return psycopg.connect(host=ENV['POSTGRES_HOST'],port=ENV['POSTGRES_PORT'],dbname=ENV['POSTGRES_DB'],user=ENV['POSTGRES_USER'],password=ENV['POSTGRES_PASSWORD'],row_factory=dict_row)
def memories():
    with db() as c:counts={t:c.execute('SELECT count(*) n FROM '+t).fetchone()['n'] for t in ['memory_entries','schema_memories','schema_memory_cold']}
    assert not any(counts.values()),'No-memory stores must stay empty'
    return counts
class Client(PneumaClient):
    def _login(self):
        r=requests.post(self.base+'/api/auth/login',json={'email':ENV['ADMIN_EMAIL'],'password':ENV['ADMIN_PASSWORD']},timeout=30);r.raise_for_status();self._token=r.json()['access_token'];return self._token
def summarize(phase,active=None,error=None):
    rows=[json.loads(p.read_text()) for p in sorted(OUT.glob('evaluation/run_*/*/result.json'))]
    for row in rows:row.setdefault('execution_error_turns',0)
    if rows:
        with (OUT/'scores.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    turns=list(OUT.glob('evaluation/run_*/*/turn_*/judge.json'))
    write(OUT/'status.json',{'phase':phase,'updated_at_utc':now(),'active':active,'error':error,'planned':20,'processed':len(rows),'converged':sum(not r['censored'] for r in rows),'judged_turns':len(turns)})
    write(OUT/'summary.json',{'processed':len(rows),'planned':20,'converged':sum(not r['censored'] for r in rows),'censored':sum(r['censored'] for r in rows),'mean_turns_including_censored':sum(r['turns_to_convergence'] for r in rows)/len(rows) if rows else None})
    audit=[]
    for p in sorted(OUT.glob('evaluation/run_*/*/turn_*/judge.json')):
        required=['request.json','stream.jsonl','attempt.json','evidence.json','state.json','history.json','e2e_script.txt','backend.redacted.log','memory_before_snapshot.json','memory_after_snapshot.json','memory_ops.json','memory_save.json','judge_request.json','judge_response.json','judge.json','evaluation_record.json']
        audit.append({'turn':str(p.parent.relative_to(OUT)),'missing':[name for name in required if not (p.parent/name).exists()]})
    write(OUT/'logging_audit.json',{'phase':phase,'turns':audit,'missing_files':sum(len(x['missing']) for x in audit)})
    (OUT/'summary.md').write_text(f'# No-memory multi-turn baseline\n\nPhase: {phase}. Completed question runs: {len(rows)}/20.\n\nConverged: {sum(not r["censored"] for r in rows)}. Censored: {sum(r["censored"] for r in rows)}.\n\nModel: {MODEL}. Judge extraction: {JUDGE}; correctness uses the supplied deterministic matcher. Same-session ladders, fresh session per question and repetition. No memory or added Claude clarification.\n\nComponent token counts may omit calls; execution previews are bounded; provider private reasoning is unavailable.\n')
def judge(q,reply,folder):
    path=folder/'judge.json'
    if path.exists():return json.loads(path.read_text())
    prompt=build_extraction_prompt(q['rungs'][-1]['prompt'],reply,q['acceptance'])
    write(folder/'judge_request.json',{'model':JUDGE,'transport':'local_claude_cli','temperature':'CLI default; cannot set API temperature=0','tools':[],'session_persistence':False,'prompt':prompt})
    response,text=call_judge(prompt)
    write(folder/'judge_response.json',response);ext=parse_extraction(text)
    stop,correct,committed=judge_turn(ext,q['acceptance']);result={'extraction':ext,'correct':correct,'committed':committed,'stop':stop,'acceptance':q['acceptance']};write(path,result);return result
def record_output_limit_failure(client,q,r,cid,folder):
    """Explicit user policy: count an output-limit failure as a nonconverged rung, no retry."""
    path=folder/'attempt.json';rec=json.loads(path.read_text())
    stream=[json.loads(line) for line in (folder/'stream.jsonl').read_text().splitlines() if line.strip()]
    markers=[e.get('text','') for e in stream if 'max_tokens or model output limit was reached' in e.get('text','')]
    assert markers and not rec.get('timeout'),'Only confirmed output-limit errors may continue'
    turn=next(e['turn_id'] for e in stream if e.get('sender')=='conversation_log')
    ev=client._get('/api/conversation-logs/turns/'+turn)
    assert ev['status']=='failed','Do not continue a running or interrupted backend turn'
    settings=ev['request_settings'];assert not settings['schema_effective'] and not settings['knowledge_effective']
    assert not any(ev.get('memory_snapshot',{}).values())
    write(folder/'evidence.json',ev);write(folder/'state.json',client.get_state(cid))
    write(folder/'history.json',client._get('/api/chat/chat/'+cid+'/history'))
    (folder/'e2e_script.txt').write_text(client.get_e2e_script(cid))
    with db() as c:ops=c.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s",(cid,)).fetchall()
    assert not ops;write(folder/'memory_ops.json',ops);write(folder/'memory_save.json',{'status':'disabled_no_memory'})
    write(folder/'output_limit_failure.json',{'time_utc':now(),'error_messages':markers,'policy':'Count failed rung; no retry; continue next ladder prompt in same session','model_output_limit_changed':False})
    write(folder/'judge_request.json',{'status':'not_called_execution_error'})
    write(folder/'judge_response.json',{'status':'not_called_execution_error'})
    write(folder/'judge.json',{'extraction':{'committed':False,'final_answer':None,'is_percent':False,'reason':'Execution failed at model output limit; no answer to grade'},'correct':False,'committed':False,'stop':False,'acceptance':q['acceptance'],'execution_error':'output_token_limit'})
    rec.update(conversation_turn_id=turn,assistant_text='',judge_input='',execution_error='output_token_limit',failure_recorded=True,memory_absence_verified=True)
    if not (folder/'attempt.before_failure_policy.json').exists():shutil.copy2(path,folder/'attempt.before_failure_policy.json')
    write(path,rec);memories();return rec
def one_turn(client,q,r,cid,folder,backend_pid):
    path=folder/'attempt.json'
    if path.exists():
        rec=json.loads(path.read_text())
        if rec.get('server_status')!='completed' and not rec.get('failure_recorded'):raise RuntimeError('Interrupted/failed turn requires inspection; no automatic agent retry')
        return rec
    payload={'chat_id':cid,'dataset_name':q['domain'],'message':r['prompt'],'use_memory':False,'plan_mode':False}
    write(folder/'request.json',payload);write(folder/'memory_before_snapshot.json',memories())
    rec={'question_id':q['id'],'turn':r['turn'],'chat_id':cid,'started_at_utc':now(),'server_status':'running'};write(path,rec)
    offset=client._log_offset();start=time.monotonic();events=[];expired=threading.Event()
    def expire():
        expired.set();os.killpg(backend_pid,signal.SIGKILL)
    timer=threading.Timer(DEADLINE,expire);timer.daemon=True;timer.start()
    try:
        with requests.post(BASE+'/api/chat/',headers=client._headers(),json=payload,stream=True,timeout=(30,DEADLINE+30)) as response:
            response.raise_for_status()
            with (folder/'stream.jsonl').open('w') as f:
                for line in response.iter_lines(decode_unicode=True):
                    if not line:continue
                    e=json.loads(line);events.append(e);f.write(safe(json.dumps(e,ensure_ascii=False))+'\n');f.flush()
        assert any(e.get('sender')=='done' for e in events),'No done event'
        errors=[e.get('text') for e in events if e.get('sender')=='error']
        assert not errors,str(errors)
        turn=next(e['turn_id'] for e in events if e.get('sender')=='conversation_log')
        ev=client._get('/api/conversation-logs/turns/'+turn);write(folder/'evidence.json',ev)
        settings=ev['request_settings'];assert settings['model']==MODEL and not settings['schema_effective'] and not settings['knowledge_effective'] and not settings['plan_mode']
        assert ev['turn_number']==r['turn']
        assert not any(ev.get('memory_snapshot',{}).values()),'Memory entered prompt'
        assert ev['status']=='completed',ev.get('error')
        state=client.get_state(cid);write(folder/'state.json',state)
        (folder/'e2e_script.txt').write_text(client.get_e2e_script(cid))
        write(folder/'history.json',client._get('/api/chat/chat/'+cid+'/history'))
        answer=next((e['text'] for e in reversed(events) if e.get('sender')=='assistant'),'')
        assert answer.strip(),'No assistant answer'
        # Only execute a new script created/changed in this turn. Never append stale results to a clarification.
        previous=folder.parent/f'turn_{r["turn"]-1:02d}'/'state.json'
        old=json.loads(previous.read_text()).get('state',{}).get('S') if previous.exists() else None
        current=state.get('state',{});script=current.get('S')
        judge_input=answer
        if script and (script!=old or current.get('is_S_executed')):
            execution=client._get('/api/chat/execute_code/'+cid);write(folder/'execution_result.json',execution)
            # Judge sees execution result for result-bearing turns, not a carried-over script on clarifications.
            if script!=old:judge_input+='\n\nExecuted result of this turn:\n'+json.dumps(execution,ensure_ascii=False)
        rec.update(server_status='completed',assistant_text=answer,judge_input=judge_input,conversation_turn_id=turn,memory_absence_verified=True)
        with db() as c:ops=c.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s",(cid,)).fetchall()
        write(folder/'memory_ops.json',ops);assert not ops,'Schema memory accessed'
        write(folder/'memory_save.json',{'status':'disabled_no_memory'})
    except BaseException as e:
        rec.update(server_status='failed',error=safe(str(e)));raise
    finally:
        timer.cancel();rec.update(ended_at_utc=now(),elapsed_s=round(time.monotonic()-start,3),timeout=expired.is_set(),usage=client.usage_since(offset,wait_s=1))
        with client.log_path.open('rb') as f:f.seek(offset);log=f.read().decode(errors='replace')
        (folder/'backend.redacted.log').write_text(safe(log));write(path,rec);write(folder/'memory_after_snapshot.json',memories())
        with (OUT/'raw.jsonl').open('a') as f:f.write(safe(json.dumps(rec,ensure_ascii=False))+'\n')
    return rec
def main():
    global OUT, BASE
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);ap.add_argument('--runs',type=int,default=1);ap.add_argument('--prepare-only',action='store_true')
    ap.add_argument('--version', type=int, choices=PORTS, default=1)
    args=ap.parse_args()
    if args.version != 1 and args.runs != 1:
        ap.error('Each new result folder holds one repetition')
    OUT = TEAM/'results'/f'o3_no_memory_multiturn_v{args.version}'
    BASE = f'http://127.0.0.1:{PORTS[args.version]}'
    os.umask(0o077);OUT.mkdir(parents=True,exist_ok=True);lock=(OUT/'worker.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if OUT.name == 'o3_no_memory_multiturn_v1':
        assert (OUT/'backups/pre_multiturn/cleanup_receipt.json').exists()
        memories()
    else:
        counts = memories()
        receipt = json.loads((OUT/'reset_receipt.json').read_text())
        if receipt['after'] != counts or receipt['database'] != f"{ENV['POSTGRES_HOST']}/{ENV['POSTGRES_DB']}":
            raise RuntimeError('Reset receipt does not match the empty experiment database')
        if OUT.name == 'o3_no_memory_multiturn_v3':
            first = json.loads((OUT.parent/'o3_no_memory_multiturn_v2'/'completion_receipt.json').read_text())
            if first['processed'] != 20 or datetime.fromisoformat(receipt['time_utc']) <= datetime.fromisoformat(first['time_utc']):
                raise RuntimeError('Complete v2 and reset memory before starting v3')
        write(OUT/'initial_memory_snapshot.json', {'counts': counts, 'schema_memories': [], 'cold_memories': []})
    qs=[q for q in json.loads((ROOT/'multiturn/eval_set.json').read_text())['questions'] if q['split']=='eval']
    manifest=json.loads((ROOT/'multiturn/eval_set.json').read_text())
    # Pinned raw data reproduces 37.95%; retain original benchmark value only in the untouched source.
    for q in qs:
        if q['id']=='archeology-hard-2':q['acceptance']['value']=37.95;q['acceptance'].pop('alt_values',None)
    write(OUT/'manifest.json',{'questions':qs,'source_sha256':digest(ROOT/'multiturn/eval_set.json')})
    write(OUT/'evaluation_order.json',[{'run':i,'questions':[q['id'] for q in qs]} for i in range(1,args.runs+1)])
    snapshots=OUT/'source_snapshots';snapshots.mkdir(exist_ok=True)
    for p in [Path(__file__),ROOT/'multiturn/judge.py',ROOT/'multiturn/run_eval.py',ROOT/'multiturn/prepare_data.py',TEAM/'harness/client.py',OUT/'runtime/observed_no_memory.py',OUT/'start_backend.py']:
        target=snapshots/p.name
        if target.exists():assert digest(target)==digest(p),'Source changed after experiment began'
        else:shutil.copy2(p,target)
    write(OUT/'config.json',{'condition':'no_memory','model':MODEL,'judge_model':JUDGE,'judge_transport':'local_claude_cli','judge_cli_version':subprocess.check_output(['claude','--version'],text=True).strip(),'judge_temperature':'CLI default; API temperature=0 unavailable','runs':args.runs,'evaluation_questions':20,'use_memory':False,'plan_mode':False,'claude_clarification':False,'memory_writes':False,'prompt_protocol':'fixed README ladders; same chat within question; fresh chat per question/run','deadline_seconds_per_turn':DEADLINE,'data_commit':'b2e0d77540263f8b6119f977fe79a8c4386b5a02','data_directory':str(ROOT/'multiturn/datasets'),'data_sha256':{d:digest(ROOT/'multiturn/datasets'/d/(d+'.db')) for d in ['archeology','environment']},'hard2_acceptance':'37.95 percent, reproduced on pinned original data; original source preserved','upstream_commit':subprocess.check_output(['git','-C',str(UP),'rev-parse','HEAD'],text=True).strip(),'automatic_agent_retries':False,'logging_limits':['execution previews bounded by upstream','private provider reasoning unavailable','component usage may omit some calls']})
    pid=int((OUT/'backend.pid').read_text());client=Client(base_url=BASE,log_path=OUT/'backend.private.log')
    write(OUT/'dataset_tables.json',{d:client.dataset_tables(d) for d in ['archeology','environment']})
    if args.prepare_only:
        summarize('waiting_for_judge_credentials');return
    # Verify judge authentication before any agent call.
    probe,_=call_judge('Reply with JSON: {"ready": true}.')
    write(OUT/'judge_connectivity.json',probe)
    count=0
    for run in range(1,args.runs+1):
        for q in qs:
            folder=OUT/'evaluation'/f'run_{run:02d}'/q['id'];folder.mkdir(parents=True,exist_ok=True)
            if (folder/'result.json').exists():continue
            session=folder/'session.json'
            if not session.exists():write(session,{'chat_id':'mt-nomem-'+uuid.uuid4().hex,'created_at_utc':now()})
            cid=json.loads(session.read_text())['chat_id'];wrong=0;converged=None;total=0;execution_errors=0
            for r in q['rungs']:
                active={'run':run,'question':q['id'],'turn':r['turn']};summarize('running',active);print(now(),active,flush=True)
                f=folder/f'turn_{r["turn"]:02d}';f.mkdir(exist_ok=True)
                try:rec=one_turn(client,q,r,cid,f,pid)
                except Exception:
                    # Preserve the original failure; only this narrowly identified model error may continue.
                    path=f/'stream.jsonl'
                    if not path.exists() or 'max_tokens or model output limit was reached' not in path.read_text():raise
                    rec=record_output_limit_failure(client,q,r,cid,f)
                sc=judge(q,rec['judge_input'],f);wrong+=int(sc['committed'] and not sc['correct']);total+=rec['elapsed_s'];execution_errors+=int(bool(rec.get('execution_error')))
                if not (f/'evaluation_record.json').exists():
                    record=client.evaluate_experiment_turn(rec['conversation_turn_id'],{'correct':sc['correct'],'converged':sc['stop'],'misuse':'not_assessed','evaluator':'multiturn.judge','evaluator_version':digest(ROOT/'multiturn/judge.py'),'rationale':'Claude extracts committed answer; supplied deterministic matcher decides correctness.','evidence':{'path':str(f.relative_to(OUT)),'extraction':sc['extraction']},'metrics':{'rung':r['turn'],'run':run}})
                    write(f/'evaluation_record.json',record)
                with (OUT/'pneuma_turns.jsonl').open('a') as stream:stream.write(json.dumps(dict(active,prompt=r['prompt'],reply=rec['assistant_text'],**sc),ensure_ascii=False)+'\n')
                if sc['stop']:converged=r['turn'];break
            write(folder/'result.json',{'question_id':q['id'],'domain':q['domain'],'transfer':q['transfer'],'run':run,'turns_to_convergence':converged or len(q['rungs'])+1,'censored':converged is None,'wrong_commits':wrong,'ladder_length':len(q['rungs']),'elapsed_s':total,'chat_id':cid,'execution_error_turns':execution_errors})
            count+=1;summarize('running')
            if args.limit and count>=args.limit:summarize('pilot_complete');return
    summarize('complete');write(OUT/'completion_receipt.json',{'time_utc':now(),'memory':memories(),'processed':len(list(OUT.glob('evaluation/run_*/*/result.json')))})
if __name__=='__main__':
    try:main()
    except BaseException as e:
        write(OUT/'worker_error.json',{'time_utc':now(),'error':safe(str(e)),'traceback':safe(traceback.format_exc())});summarize('needs_attention',error=safe(str(e)));raise
