"""One authorized fixed20 evaluation only. No evaluation-time memory save calls."""
import ast,fcntl,hashlib,importlib.util,json,shutil,sys,traceback
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from dotenv import dotenv_values
import evaluation_transport as b
OUT=b.OUT;HISTORY=b.TEAM/'results/20261027_o3_schema_memory_history20';BASELINE=b.TEAM/'results/20261026_o3_original_no_memory_63'
FROZEN=json.loads((OUT.parent/'frozen20/history_freeze.json').read_text())
FIELDS=('memory_id','session_id','domain','question','intent_summary','target_schema','script','user_definitions','status')
def fingerprint(rows):
 stable=sorted([{k:r.get(k) for k in FIELDS} for r in rows],key=lambda x:str(x['memory_id']))
 return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
def connection():
 v=dotenv_values(b.UP/'.env')
 return psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row,connect_timeout=15)
def verify_memory(snapshot_path=None):
 with connection() as c:
  rows=c.execute('SELECT * FROM schema_memories ORDER BY created_at,memory_id').fetchall()
  ks=c.execute('SELECT count(*) AS n FROM memory_entries').fetchone()['n'];cold=c.execute('SELECT count(*) AS n FROM schema_memory_cold').fetchone()['n']
 assert len(rows)==20 and fingerprint(rows)==FROZEN['content_sha256'] and ks==0 and cold==0,'Frozen memory changed or other memory became nonempty'
 if snapshot_path:b.write(snapshot_path,rows)
 return {'schema_entries':20,'frozen_content_sha256':FROZEN['content_sha256'],'memory_entries':0,'cold_entries':0,'schema_memory_code_loaded':True,'schema_retrieval_requested':True,'evaluation_memory_saving':False}
b.memory_counts=verify_memory
spec=importlib.util.spec_from_file_location('paper_alignment',b.ROOT/'output/reevaluation/pneuma_paper_alignment_20261026/reevaluate.py');paper=importlib.util.module_from_spec(spec);spec.loader.exec_module(paper)
SELECTED=json.loads((OUT/'selected_attempts.json').read_text())
def attempt_folder(q):
 return OUT/'evaluation'/q['id']/('attempt_'+str(SELECTED[q['id']]))
original_evaluator_text=(OUT/'original_fixed_evaluator.py').read_text().replace("f=OUT/'evaluation'/q['id']/'attempt_1'", "f=attempt_folder(q)")
syntax=ast.parse(original_evaluator_text)
for name in ['paper_score','summarize']:
 node=next(x for x in syntax.body if isinstance(x,ast.FunctionDef) and x.name==name)
 exec(compile(ast.Module(body=[node],type_ignores=[]),'original_fixed_evaluator','exec'),globals())

def audit(qs):
 rows=[]
 for q in qs:
  f=attempt_folder(q)
  if not (f/'score.json').exists():continue
  a=json.loads((f/'attempt.json').read_text())
  needed=['request.json','stream.jsonl','attempt.json','backend.redacted.log','score.json','memory_before_snapshot.json','memory_after_snapshot.json','memory_write_policy.json','memory_ops.json']
  if a['server_status']=='completed':needed+=['state.json','e2e_script.txt','evidence.json']
  rows.append({'id':q['id'],'server_status':a['server_status'],'missing':[x for x in needed if not (f/x).exists()],'files':{p.name:{'bytes':p.stat().st_size,'sha256':b.digest(p)} for p in f.iterdir() if p.is_file()}})
 report={'time_utc':b.now(),'scored':len(rows),'target':43,'missing_file_count':sum(len(x['missing']) for x in rows),'rows':rows,'limits':['execution result tables retain original bounded previews','private provider reasoning unavailable','backend logs redact credentials','usage trace may not include failed API call billing']}
 b.write(OUT/'logging_audit.json',report)
 assert report['missing_file_count']==0,'Required log files are missing'

def status(qs,phase,active=None):
 audit(qs);summarize(qs,phase,active)
 s=json.loads((OUT/'evaluation_status.json').read_text());s.update(experiment_version='v2',run_name='run_01',run_02_authorized=False,memory_entries=20,evaluation_memory_saving=False)
 b.write(OUT/'status.json',s)

if __name__=='__main__':
 lock=(OUT/'worker.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert OUT.name=='run_01' and OUT.parent.name=='o3_schema_memory_fixed20_v2'
 allqs=json.loads((OUT/'manifest.json').read_text())['questions'];byid={q['id']:q for q in allqs if q['proposed_role']=='test'};assert len(byid)==43
 order=[x for x in json.loads((BASELINE/'evaluation_order.json').read_text()) if x in byid];qs=[byid[x] for x in order];assert len(qs)==43
 b.write(OUT/'evaluation_order.json',order)
 try:
  for q in qs:
   old=json.loads((BASELINE/'evaluation'/q['id']/'attempt_1/request.json').read_text());assert old['message']==q['query'] and old['use_memory'] is False and old['plan_mode'] is False
  verify_memory()
  client=b.Client(base_url=b.BASE,log_path=b.LOG)
  assert client._get('/api/schema-memory/status')['knowledge_store_enabled'] is False
  for q in qs:
   f=attempt_folder(q);f.mkdir(parents=True,exist_ok=True)
   if (f/'score.json').exists():
    prior=json.loads((f/'attempt.json').read_text())
    assert prior['server_status']=='completed','A failed selected attempt cannot be silently accepted'
    continue
   if not (f/'attempt.json').exists():
    verify_memory(f/'memory_before_snapshot.json');status(qs,'running',q['id']);a=b.run_question(client,q,f)
   else:
    a=json.loads((f/'attempt.json').read_text());assert a['server_status']!='running','Interrupted first attempt requires inspection; never automatically rerun'
   verify_memory(f/'memory_after_snapshot.json')
   if not (f/'evidence.json').exists():
    try:
     turns=client._get('/api/conversation-logs/turns',params={'session_id':a['chat_id'],'limit':10})['items'];assert len(turns)==1
     ev=client._get('/api/conversation-logs/turns/'+str(turns[0]['turn_id']));b.write(f/'evidence.json',ev)
     settings=ev['request_settings'];assert settings['model']=='o3-2025-04-16' and settings['schema_effective'] is True and settings['knowledge_effective'] is False
     snap=ev.get('memory_snapshot',{});assert not snap.get('knowledge_memories')
     assert all(x['memory_id'] in {r['memory_id'] for r in FROZEN['entries']} for x in snap.get('schema_memories',[]))
     if snap.get('schema_memories') and a['server_status']=='completed':assert snap.get('schema_context'),'Retrieved context missing from actual planner prompt'
     assert not ev.get('execution_evidence',{}).get('schema_filter_events'),'C2 must not run'
    except Exception as exc:
     b.write(f/'evidence_error.json',{'error':str(exc),'time_utc':b.now()})
     if a['server_status']=='completed':raise
   b.write(f/'memory_write_policy.json',{'save_enabled':False,'save_attempted':False,'reason':'fixed20 condition; no save calls authorized','verification':verify_memory()})
   with connection() as c:
    ops=c.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s ORDER BY op_id",(a['chat_id'],)).fetchall()
   b.write(f/'memory_ops.json',ops)
   if a['server_status']!='completed':
    events=[json.loads(line) for line in (f/'stream.jsonl').read_text().splitlines() if line]
    errors=[e.get('text','') for e in events if any(x in e.get('text','').lower() for x in ['error','quota','credit','failed','limit'])]
    b.write(f/'infrastructure_stop.json',{'time_utc':b.now(),'status':a['server_status'],'error':a.get('error'),'stream_errors':errors,'remaining_questions_not_started':True})
    raise RuntimeError('Stopped immediately after unsuccessful attempt '+q['id']+': '+str(errors[-1:] or a.get('error')))
   b.grade(q,f);status(qs,'running')
  verify_memory(OUT/'final_memory_snapshot.json');status(qs,'complete')
  b.write(OUT/'result_validity.json',{'valid_full_43_evaluation':True,'completed':43,'phase':'complete','selected_attempts_file':'selected_attempts.json','resumed_from_question':13,'first12_preserved':True,'failed_attempt_1_logs_preserved':31})
  (OUT/'RESULT_STATUS.md').write_text('# Completed fixed20 v2 evaluation after infrastructure recovery\n\nUse selected_attempts.json: first 12 use attempt_1; questions 13-43 use attempt_2. All original infrastructure failure logs remain in attempt_1. Final scores use only selected attempts.\n')
  b.write(OUT/'completion_receipt.json',{'completed_at_utc':b.now(),'evaluation_count':43,'memory':verify_memory(),'additional_run_count':1,'run_02_started':False,'resumed_after_question':12,'selected_attempts_file':'selected_attempts.json','all_selected_attempts_completed':True})
 except Exception as exc:
  b.write(OUT/'result_validity.json',{'valid_full_43_evaluation':False,'phase':'needs_attention_after_resume','error':str(exc),'selected_attempts_file':'selected_attempts.json','raw_infrastructure_failures_retained':True})
  b.write(OUT/'worker_error.json',{'error':str(exc),'traceback':traceback.format_exc(),'time_utc':b.now()})
  try:status(qs,'needs_attention')
  except Exception:pass
  raise
