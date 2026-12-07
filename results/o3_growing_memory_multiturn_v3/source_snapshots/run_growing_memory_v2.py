"""Logged prompt-ladder baseline. One persistent session per question, no memory."""
import argparse,csv,fcntl,hashlib,json,os,re,shutil,signal,socket,subprocess,sys,threading,time,traceback,uuid
from pathlib import Path
from datetime import datetime,timezone
import anthropic,psycopg,requests
from dotenv import dotenv_values
from psycopg.rows import dict_row
ROOT=Path(__file__).resolve().parents[1];TEAM=ROOT/'Capstone-II_Group-2';UP=ROOT/'pneuma-seeker-untouched'
OUT=TEAM/'results/o3_growing_memory_multiturn_v2';BASE='http://127.0.0.1:8005';MODEL='o3-2025-04-16';JUDGE='claude-sonnet-4-6'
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
    assert counts['memory_entries']==0,'Knowledge Store must remain off'
    return counts
def snapshot(path):
    with db() as c:
        rows=c.execute('SELECT * FROM schema_memories ORDER BY created_at,memory_id').fetchall()
        cold=c.execute('SELECT * FROM schema_memory_cold ORDER BY memory_id').fetchall()
    write(path,{'counts':memories(),'schema_memories':rows,'cold_memories':cold});return rows
def save_memory(client,q,r,cid,folder,rec):
    """Validate server-owned evidence before scoring; never expose golds/future rungs."""
    path=folder/'memory_save.json'
    if path.exists():
        cached=json.loads(path.read_text())
        if cached.get('technical_error'):
            report=json.loads((folder/'validation_review.json').read_text())
            if report.get('error_stage')!='verdict_parse':
                raise RuntimeError('Unresolved validation technical failure; inspect before resuming')
            cached.update(status='skipped_verdict_parse',error_stage='verdict_parse',technical_error=False)
            write(path,cached)
        return cached
    state=json.loads((folder/'state.json').read_text()).get('state',{})
    if rec.get('server_status')!='completed' or not (state.get('is_S_executed') and state.get('T') and state.get('S')):
        result={'status':'skipped_not_completed_or_executed','graded_before_save':False};write(path,result);return result
    # Evidence persisted server-side permits recovery of a completed validation without repeating it.
    with db() as c:
        prior=c.execute('SELECT * FROM schema_validation_reviews WHERE session_id=%s ORDER BY created_at DESC',(cid,)).fetchall()
    users='\n'.join(m['content'] for m in json.loads((folder/'history.json').read_text())['messages'] if m['role']=='user')[-20000:]
    matching=[x for x in prior if x['candidate'].get('question')==users and x['candidate'].get('script')==state['S'] and x['report'].get('validator_version')=='schema-admission-v2']
    payload={'session_id':cid,'domain':q['domain'],'intent_summary':r['prompt'],'user_definitions':{},'execution_turn_id':rec['conversation_turn_id']}
    write(folder/'memory_save_request.json',payload)
    if matching:
        review=matching[0];report=review['report'];status=report['decision'];mid=None
        if status=='PASS':
            with db() as c:
                saved=c.execute("SELECT * FROM schema_memories WHERE validation_report->>'review_id'=%s",(str(review['review_id']),)).fetchone()
            assert saved,'PASS review has no saved memory; inspect before retry'
            write(folder/'saved_memory.json',saved);mid=str(saved['memory_id'])
        write(folder/'memory_save_response.json',{'recovered_from_review':str(review['review_id'])})
    else:
        response=requests.post(BASE+'/api/schema-memory/from-chat',headers=client._headers(),json=payload,timeout=300)
        body=response.json();write(folder/'memory_save_response.json',{'status_code':response.status_code,'body':body})
        if response.status_code==201:
            report=body['validation_report'];status='PASS';mid=body['memory_id'];write(folder/'saved_memory.json',body)
        elif response.status_code==409 and isinstance(body.get('detail'),dict) and 'validation' in body['detail']:
            report=body['detail']['validation'];status=report['decision'];mid=None
        elif response.status_code==409 and body.get('detail') in (
                'Matching turn execution evidence unavailable',
                'Current script execution failed during memory validation'):
            result={'status':'skipped_execution_evidence','reason':body['detail'],
                    'graded_before_save':False,'after':memories()}
            write(path,result)
            return result
        else:raise RuntimeError('Unexpected memory validation response '+str(response.status_code)+': '+safe(str(body)))
        with db() as c:review=c.execute('SELECT * FROM schema_validation_reviews WHERE session_id=%s ORDER BY created_at DESC LIMIT 1',(cid,)).fetchone()
    write(folder/'validation_review.json',report)
    write(folder/'validation_evidence.json',review)
    result={'status':status,'memory_id':mid,'graded_before_save':False,'after':memories(),'technical_error':bool(report.get('error_stage'))};write(path,result);snapshot(folder/'memory_after_snapshot.json')
    with db() as c:ops=c.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s ORDER BY op_id",(cid,)).fetchall()
    write(folder/'memory_ops.json',ops)
    if report.get('error_stage')=='verdict_parse':
        result.update(status='skipped_verdict_parse',error_stage='verdict_parse',technical_error=False)
        write(path,result)
    elif report.get('error_stage'):
        raise RuntimeError('Validation technical failure: '+str(report['error_stage']))
    return result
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
    write(OUT/'status.json',{'phase':phase,'updated_at_utc':now(),'active':active,'error':error,'planned':20,'processed':len(rows),'train_processed':len(list(OUT.glob('injection/run_*/*/result.json'))),'memory':memories(),'converged':sum(not r['censored'] for r in rows),'judged_turns':len(turns)})
    write(OUT/'summary.json',{'processed':len(rows),'planned':20,'converged':sum(not r['censored'] for r in rows),'censored':sum(r['censored'] for r in rows),'mean_turns_including_censored':sum(r['turns_to_convergence'] for r in rows)/len(rows) if rows else None})
    audit=[]
    for p in sorted(list(OUT.glob('evaluation/run_*/*/turn_*/judge.json'))+list(OUT.glob('injection/run_*/*/turn_*/judge.json'))):
        required=['request.json','stream.jsonl','attempt.json','evidence.json','state.json','history.json','e2e_script.txt','backend.redacted.log','memory_before_snapshot.json','memory_after_snapshot.json','memory_ops.json','memory_save.json','judge_request.json','judge_response.json','judge.json','evaluation_record.json']
        save=p.parent/'memory_save.json'
        if save.exists() and json.loads(save.read_text())['status'] in ['PASS','FAIL','PENDING']:
            required+=['memory_save_request.json','memory_save_response.json','validation_review.json','validation_evidence.json']
        audit.append({'turn':str(p.parent.relative_to(OUT)),'missing':[name for name in required if not (p.parent/name).exists()]})
    write(OUT/'logging_audit.json',{'phase':phase,'turns':audit,'missing_files':sum(len(x['missing']) for x in audit)})
    (OUT/'summary.md').write_text(f'# Growing-memory multi-turn evaluation\n\nPhase: {phase}. Completed question runs: {len(rows)}/20.\n\nConverged: {sum(not r["censored"] for r in rows)}. Censored: {sum(r["censored"] for r in rows)}.\n\nModel: {MODEL}. Judge extraction: {JUDGE}; correctness uses the supplied deterministic matcher. Same-session ladders, fresh session per question and repetition. Schema retrieval and Claude validation-gated memory writes enabled; no gold-based admission.\n\nComponent token counts may omit calls; execution previews are bounded; provider private reasoning is unavailable.\n')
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
    settings=ev['request_settings'];assert settings['schema_effective'] and not settings['knowledge_effective']
    assert not ev.get('memory_snapshot',{}).get('knowledge_memories')
    write(folder/'evidence.json',ev);write(folder/'state.json',client.get_state(cid))
    write(folder/'history.json',client._get('/api/chat/chat/'+cid+'/history'))
    (folder/'e2e_script.txt').write_text(client.get_e2e_script(cid))
    with db() as c:ops=c.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s",(cid,)).fetchall()
    write(folder/'memory_ops.json',ops);write(folder/'memory_save.json',{'status':'skipped_execution_error'})
    write(folder/'output_limit_failure.json',{'time_utc':now(),'error_messages':markers,'policy':'Count failed rung; no retry; continue next ladder prompt in same session','model_output_limit_changed':False})
    write(folder/'judge_request.json',{'status':'not_called_execution_error'})
    write(folder/'judge_response.json',{'status':'not_called_execution_error'})
    write(folder/'judge.json',{'extraction':{'committed':False,'final_answer':None,'is_percent':False,'reason':'Execution failed at model output limit; no answer to grade'},'correct':False,'committed':False,'stop':False,'acceptance':q['acceptance'],'execution_error':'output_token_limit'})
    rec.update(conversation_turn_id=turn,assistant_text='',judge_input='',execution_error='output_token_limit',failure_recorded=True,knowledge_memory_disabled_verified=True,schema_memory_enabled_verified=True)
    if not (folder/'attempt.before_failure_policy.json').exists():shutil.copy2(path,folder/'attempt.before_failure_policy.json')
    write(path,rec);memories();return rec
def one_turn(client,q,r,cid,folder,backend_pid):
    path=folder/'attempt.json'
    if path.exists():
        rec=json.loads(path.read_text())
        if rec.get('server_status')!='completed' and not rec.get('failure_recorded'):raise RuntimeError('Interrupted/failed turn requires inspection; no automatic agent retry')
        return rec
    payload={'chat_id':cid,'dataset_name':q['domain'],'message':r['prompt'],'use_memory':False,'use_schema_memory':True,'plan_mode':False}
    write(folder/'request.json',payload);snapshot(folder/'memory_before_snapshot.json')
    rec={'question_id':q['id'],'turn':r['turn'],'chat_id':cid,'started_at_utc':now(),'server_status':'running'};write(path,rec)
    offset=client._log_offset();start=time.monotonic();events=[];expired=threading.Event()
    def expire():
        expired.set();os.killpg(backend_pid,signal.SIGKILL)
    timer=threading.Timer(DEADLINE,expire);timer.daemon=True;timer.start()
    try:
        with requests.post(BASE+'/api/schema-memory/chat',headers=client._headers(),json=payload,stream=True,timeout=(30,DEADLINE+30)) as response:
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
        settings=ev['request_settings'];assert settings['model']==MODEL and settings['schema_effective'] and not settings['knowledge_effective'] and not settings['plan_mode']
        retry_path=folder.parent/'authorized_credit_retry.json'
        retry=json.loads(retry_path.read_text()) if retry_path.exists() else {}
        turn_offset=retry.get('server_turn_offset',1) if retry and r['turn']>=retry['rung'] else 0
        assert ev['session_id']==cid and ev['question']==payload['message']
        assert ev['turn_number']==r['turn']+turn_offset
        assert not ev.get('memory_snapshot',{}).get('knowledge_memories'),'Memory entered prompt'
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
        rec.update(server_status='completed',assistant_text=answer,judge_input=judge_input,conversation_turn_id=turn,knowledge_memory_disabled_verified=True,schema_memory_enabled_verified=True)
        with db() as c:ops=c.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s",(cid,)).fetchall()
        write(folder/'memory_ops.json',ops)

    except BaseException as e:
        rec.update(server_status='failed',error=safe(str(e)));raise
    finally:
        timer.cancel();rec.update(ended_at_utc=now(),elapsed_s=round(time.monotonic()-start,3),timeout=expired.is_set(),usage=client.usage_since(offset,wait_s=1))
        with client.log_path.open('rb') as f:f.seek(offset);log=f.read().decode(errors='replace')
        (folder/'backend.redacted.log').write_text(safe(log));write(path,rec);snapshot(folder/'memory_after_snapshot.json')
        with (OUT/'raw.jsonl').open('a') as f:f.write(safe(json.dumps(rec,ensure_ascii=False))+'\n')
    return rec
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--limit',type=int);ap.add_argument('--runs',type=int,default=1);ap.add_argument('--phase',choices=['inject','eval'],default='eval');ap.add_argument('--prepare-only',action='store_true');args=ap.parse_args()
    os.umask(0o077);OUT.mkdir(parents=True,exist_ok=True);lock=(OUT/'worker.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert (OUT/'reset_receipt.json').exists();memories()
    qs=[q for q in json.loads((ROOT/'multiturn/eval_set.json').read_text())['questions'] if q['split']==('train' if args.phase=='inject' else 'eval')]
    manifest=json.loads((ROOT/'multiturn/eval_set.json').read_text())
    # Pinned raw data reproduces 37.95%; retain original benchmark value only in the untouched source.
    for q in qs:
        if q['id']=='archeology-hard-2':q['acceptance']['value']=37.95;q['acceptance'].pop('alt_values',None)
    write(OUT/('train_manifest.json' if args.phase=='inject' else 'manifest.json'),{'questions':qs,'source_sha256':digest(ROOT/'multiturn/eval_set.json')})
    write(OUT/('injection_order.json' if args.phase=='inject' else 'evaluation_order.json'),[{'run':i,'questions':[q['id'] for q in qs]} for i in range(1,args.runs+1)])
    snapshots=OUT/'source_snapshots';snapshots.mkdir(exist_ok=True)
    for p in [Path(__file__),ROOT/'multiturn/judge.py',ROOT/'multiturn/run_eval.py',ROOT/'multiturn/prepare_data.py',TEAM/'harness/client.py',TEAM/'backend/schema_chat.py',TEAM/'backend/schema_memory.py',TEAM/'backend/schema_validation.py',TEAM/'backend/schema_lifecycle.py',TEAM/'backend/experiment_trace.py',OUT/'runtime/observed_growing_memory.py',OUT/'start_backend.py']:
        target=snapshots/p.name
        if target.exists():assert digest(target)==digest(p),'Source changed after experiment began'
        else:shutil.copy2(p,target)
    write(OUT/'config.json',{'condition':'growing_schema_memory','model':MODEL,'judge_model':JUDGE,'judge_transport':'local_claude_cli','judge_cli_version':subprocess.check_output(['claude','--version'],text=True).strip(),'judge_temperature':'CLI default; API temperature=0 unavailable','runs':args.runs,'evaluation_questions':20,'use_memory':False,'use_schema_memory':True,'plan_mode':False,'claude_validation':True,'memory_writes':True,'initial_memory_count':0,'prompt_protocol':'fixed README ladders; same chat within question; fresh chat per question/run','deadline_seconds_per_turn':DEADLINE,'data_commit':'b2e0d77540263f8b6119f977fe79a8c4386b5a02','data_directory':str(ROOT/'multiturn/datasets'),'data_sha256':{d:digest(ROOT/'multiturn/datasets'/d/(d+'.db')) for d in ['archeology','environment']},'hard2_acceptance':'37.95 percent, reproduced on pinned original data; original source preserved','upstream_commit':subprocess.check_output(['git','-C',str(UP),'rev-parse','HEAD'],text=True).strip(),'automatic_agent_retries':False,'logging_limits':['execution previews bounded by upstream','private provider reasoning unavailable','component usage may omit some calls']})
    pid=int((OUT/'backend.pid').read_text());client=Client(base_url=BASE,log_path=OUT/'backend.private.log')
    write(OUT/'dataset_tables.json',{d:client.dataset_tables(d) for d in ['archeology','environment']})
    if args.prepare_only:
        summarize('prepared');return
    # Verify judge authentication before any agent call.
    probe,_=call_judge('Reply with JSON: {"ready": true}.')
    write(OUT/'judge_connectivity.json',probe)
    count=0
    for run in range(1,args.runs+1):
        for q in qs:
            folder=OUT/('injection' if args.phase=='inject' else 'evaluation')/f'run_{run:02d}'/q['id'];folder.mkdir(parents=True,exist_ok=True)
            if (folder/'result.json').exists():continue
            session=folder/'session.json'
            if not session.exists():write(session,{'chat_id':'mt-growing-'+uuid.uuid4().hex,'created_at_utc':now()})
            cid=json.loads(session.read_text())['chat_id'];wrong=0;converged=None;total=0;execution_errors=0
            for r in q['rungs']:
                active={'run':run,'split':q['split'],'question':q['id'],'turn':r['turn']};summarize('injecting' if args.phase=='inject' else 'running',active);print(now(),active,flush=True)
                f=folder/f'turn_{r["turn"]:02d}';f.mkdir(exist_ok=True)
                try:rec=one_turn(client,q,r,cid,f,pid)
                except Exception:
                    # Preserve the original failure; only this narrowly identified model error may continue.
                    path=f/'stream.jsonl'
                    if not path.exists() or 'max_tokens or model output limit was reached' not in path.read_text():raise
                    rec=record_output_limit_failure(client,q,r,cid,f)
                save_memory(client,q,r,cid,f,rec)
                sc=judge(q,rec['judge_input'],f);wrong+=int(sc['committed'] and not sc['correct']);total+=rec['elapsed_s'];execution_errors+=int(bool(rec.get('execution_error')))
                if not (f/'evaluation_record.json').exists():
                    record=client.evaluate_experiment_turn(rec['conversation_turn_id'],{'correct':sc['correct'],'converged':sc['stop'],'misuse':'not_assessed','evaluator':'multiturn.judge','evaluator_version':digest(ROOT/'multiturn/judge.py'),'rationale':'Claude extracts committed answer; supplied deterministic matcher decides correctness.','evidence':{'path':str(f.relative_to(OUT)),'extraction':sc['extraction']},'metrics':{'rung':r['turn'],'run':run}})
                    write(f/'evaluation_record.json',record)
                with (OUT/'pneuma_turns.jsonl').open('a') as stream:stream.write(json.dumps(dict(active,prompt=r['prompt'],reply=rec['assistant_text'],**sc),ensure_ascii=False)+'\n')
                if sc['stop']:
                    if converged is None:converged=r['turn']
                    if args.phase=='eval':break
            write(folder/'result.json',{'question_id':q['id'],'domain':q['domain'],'transfer':q['transfer'],'run':run,'turns_to_convergence':converged or len(q['rungs'])+1,'censored':converged is None,'wrong_commits':wrong,'ladder_length':len(q['rungs']),'elapsed_s':total,'chat_id':cid,'execution_error_turns':execution_errors})
            count+=1;summarize('running')
            if args.limit and count>=args.limit:summarize('pilot_complete');return
    if args.phase=='inject':
        if memories()['schema_memories']==0:raise RuntimeError('TRAIN produced zero admitted memories; EVAL prohibited')
        snapshot(OUT/'post_train_memory_snapshot.json');write(OUT/'injection_complete.json',{'time_utc':now(),'train_processed':len(qs),'memory':memories(),'frozen':False});summarize('injection_complete');return
    snapshot(OUT/'final_memory_snapshot.json')
    summarize('complete');write(OUT/'completion_receipt.json',{'time_utc':now(),'memory':memories(),'processed':len(list(OUT.glob('evaluation/run_*/*/result.json')))})
if __name__=='__main__':
    try:main()
    except BaseException as e:
        write(OUT/'worker_error.json',{'time_utc':now(),'error':safe(str(e)),'traceback':safe(traceback.format_exc())});summarize('needs_attention',error=safe(str(e)));raise
