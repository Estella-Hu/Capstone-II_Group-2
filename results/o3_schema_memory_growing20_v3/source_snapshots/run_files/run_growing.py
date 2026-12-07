"""Automatic one-pass o3 experiment; memory ingestion precedes gold scoring."""
import fcntl, importlib.util, json, shutil, traceback
from pathlib import Path
import requests, psycopg
from dotenv import dotenv_values
import growing_transport as b
OUT=b.OUT
OLD=b.TEAM/'results/o3_schema_memory_history20_v1'
BASE=b.TEAM/'results/o3_no_memory_v1'

def counts():
 v=dotenv_values(b.UP/'.env')
 with psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD']) as c:
  n=c.execute('SELECT count(*) FROM schema_memories').fetchone()[0]
  k=c.execute('SELECT count(*) FROM memory_entries').fetchone()[0]
 assert k==0
 return {'schema_entries':n,'knowledge_entries':k}
b.memory_counts=counts

def status(phase,active=None):
 rows=[]
 for q in qs:
  f=OUT/q['proposed_role']/q['id']
  if (f/'memory_save.json').exists():
   a=json.loads((f/'attempt.json').read_text());m=json.loads((f/'memory_save.json').read_text())
   rows.append({'id':q['id'],'role':q['proposed_role'],'server_status':a['server_status'],'memory_status':m['status'],'memory_id':m.get('memory_id')})
 b.write(OUT/'status.json',{'phase':phase,'active':active,'time_utc':b.now(),'experiment_version':'v3','experiment_condition':'schema_memory_growing20','evaluation_started':True,'evaluation_memory_saving':True,'initial_frozen_memories':20,'history_regenerated':False,'evaluation_processed':sum(r['role']=='test' for r in rows),'memory':counts(),'rows':rows})
 print(b.now(),phase,active or '',len(rows),counts(),flush=True)

def save(client,q,f,a):
 # Idempotent recovery: look for an existing entry before making a new save.
 page=client._get('/api/schema-memory/entries',params={'status':'all','limit':100})
 found=[r for r in page['items'] if r['session_id']==a['chat_id']]
 assert len(found)<=1
 if found:
  return {'status':'saved','memory_id':found[0]['memory_id'],'recovered_existing':True,'after':counts()}
 s=json.loads((f/'state.json').read_text())['state'] if (f/'state.json').exists() else {}
 if a['server_status']!='completed' or not(s.get('is_S_executed') and s.get('S') and s.get('T')):
  return {'status':'skipped_not_completed_or_executed','after':counts()}
 payload={'session_id':a['chat_id'],'domain':q['domain'],'intent_summary':q['query'],'user_definitions':{}}
 b.write(f/'memory_save_request.json',payload)
 r=requests.post(b.BASE+'/api/schema-memory/from-chat',headers=client._headers(),json=payload,timeout=60)
 r.raise_for_status();entry=r.json();assert entry['script']==s['S']
 b.write(f/'saved_memory.json',entry)
 return {'status':'saved','memory_id':entry['memory_id'],'after':counts(),'review':'automatic execution-only ingestion; no correctness or semantic review'}


import ast, hashlib
from psycopg.rows import dict_row
spec=importlib.util.spec_from_file_location('paper',b.ROOT/'output/reevaluation/pneuma_paper_alignment_20261026/reevaluate.py')
paper=importlib.util.module_from_spec(spec);spec.loader.exec_module(paper)
node=next(n for n in ast.parse((b.ROOT/'output/pneuma-o3-schema/evaluate_fixed43.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='paper_score')
exec(compile(ast.Module(body=[node],type_ignores=[]),'prior_paper_score','exec'),globals())

def snapshot(path):
 v=dotenv_values(b.UP/'.env')
 with psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row) as c:
  rows=c.execute('SELECT * FROM schema_memories ORDER BY created_at,memory_id').fetchall()
 b.write(path,rows)
 return rows

def initial_integrity():
 frozen=json.loads((OUT/'frozen20/history_freeze.json').read_text())
 rows=snapshot(OUT/'live_memory_snapshot.json');byid={str(x['memory_id']):x for x in rows}
 fields=('memory_id','session_id','domain','question','intent_summary','target_schema','script','user_definitions','status')
 expected=[{k:r.get(k) for k in fields} for r in frozen['entries']]
 actual=[{k:byid[r['memory_id']].get(k) for k in fields} for r in frozen['entries']]
 assert json.loads(json.dumps(actual,default=str))==expected,'Original frozen20 content changed'
 return rows

def audit_and_summary(phase,active=None):
 records=[];audits=[]
 for q in qs:
  f=OUT/'test'/q['id']
  if not (f/'score.json').exists():continue
  a=json.loads((f/'attempt.json').read_text());sc=json.loads((f/'score.json').read_text())
  records.append(paper_score(q,sc,a))
  needed=['request.json','stream.jsonl','attempt.json','memory_save.json','score.json','memory_before_snapshot.json','memory_after_snapshot.json','backend.redacted.log']
  if a['server_status']=='completed':needed+=['state.json','e2e_script.txt','evidence.json']
  needed+=['memory_ops.json']
  saved=json.loads((f/'memory_save.json').read_text())
  if saved['status']=='saved':needed+=['memory_save_request.json','saved_memory.json']
  missing=[name for name in needed if not (f/name).exists()]
  audits.append({'id':q['id'],'missing':missing,'files':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in f.iterdir() if p.is_file()}})
 b.write(OUT/'scores.json',records);paper.dump_csv(OUT/'scores.csv',records)
 old=json.loads((b.TEAM/'results/o3_schema_memory_fixed20_v1/scores.json').read_text());old={r['id']:r for r in old}
 summary={}
 for d in ['legal','wildfire','environment','ALL43']:
  rs=[x for x in records if d=='ALL43' or x['domain']==d]
  summary[d]={'scored':len(rs),'strict_correct':sum(x['strict_score'] for x in rs),'strict_accuracy_pct':100*sum(x['strict_score'] for x in rs)/len(rs) if rs else None,'paper_aligned_pct':100*sum(x['paper_aligned_proxy'] for x in rs)/len(rs) if rs else None,'prior_frozen_strict_on_same_questions':sum(old[x['id']]['strict_score'] for x in rs)}
 b.write(OUT/'summary.json',summary)
 b.write(OUT/'logging_audit.json',{'phase':phase,'time_utc':b.now(),'completed_scored':len(records),'missing_file_count':sum(len(a['missing']) for a in audits),'rows':audits,'limits':['execution result tables use original bounded previews','provider internal reasoning unavailable','secrets redacted']})
 assert not any(a['missing'] for a in audits),'Required logging files missing'
 status(phase,active)

if __name__=='__main__':
 lock=(OUT/'worker.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 manifest=json.loads((OUT/'manifest.json').read_text())['questions'];byid={q['id']:q for q in manifest}
 order=[i for i in json.loads((BASE/'evaluation_order.json').read_text()) if byid[i]['proposed_role']=='test']
 assert len(order)==43;qs=[byid[i] for i in order];b.write(OUT/'evaluation_order.json',order)
 try:
  hc=json.loads((OLD/'config.json').read_text())
  for key,check in hc['baseline_hash_checks'].items():assert b.digest((b.TEAM if key.startswith('harness/') else b.UP)/key)==check['expected'],key
  initial_rows=initial_integrity()
  if not any((OUT/'test').glob('*/attempt.json')):assert len(initial_rows)==20,'New run must begin with exactly original20'
  client=b.Client(base_url=b.BASE,log_path=b.LOG)
  assert client._get('/api/schema-memory/status')['knowledge_store_enabled'] is False
  for q in qs:
   f=OUT/'test'/q['id'];f.mkdir(parents=True,exist_ok=True)
   initial_integrity()
   if not (f/'attempt.json').exists():
    snapshot(f/'memory_before_snapshot.json');audit_and_summary('running',q['id']);a=b.run_question(client,q,f)
   else:
    a=json.loads((f/'attempt.json').read_text());assert a['server_status']!='running','Interrupted request; inspect before resuming'
   if not (f/'evidence.json').exists():
    try:
     turns=client._get('/api/conversation-logs/turns',params={'session_id':a['chat_id'],'limit':10})['items'];assert len(turns)==1
     ev=client._get('/api/conversation-logs/turns/'+str(turns[0]['turn_id']));b.write(f/'evidence.json',ev)
     settings=ev['request_settings'];assert settings['model']=='o3-2025-04-16' and settings['schema_effective'] and not settings['knowledge_effective']
    except Exception as exc:
     b.write(f/'evidence_error.json',{'error':str(exc)})
     if a['server_status']=='completed':raise
   events=[json.loads(line) for line in (f/'stream.jsonl').read_text().splitlines() if line]
   messages=[e.get('text','') for e in events]
   infra=[msg for msg in messages if any(marker in msg.lower() for marker in ['credit_balance_exhausted','insufficient_quota','no credits remaining','connection error','connection reset','error code: 429','error code: 502','error code: 503','error code: 504'])]
   output_limit=any('max_tokens or model output limit' in msg.lower() for msg in messages)
   # Explicit user-authorized disposition of question30; preserve its first attempt.
   accepted_failure=False
   decision_path=OUT/'resume_decision.json'
   if q['id']=='environment-hard-18' and decision_path.exists():
    decision=json.loads(decision_path.read_text())
    assert decision['question_id']==q['id'] and decision['retry'] is False
    assert decision['attempt_sha256']==hashlib.sha256((f/'attempt.json').read_bytes()).hexdigest()
    assert a['server_status']=='failed' and not (f/'saved_memory.json').exists()
    accepted_failure=True
   if (infra or (a['server_status']!='completed' and not output_limit)) and not accepted_failure:
    snapshot(f/'memory_after_snapshot.json')
    b.write(f/'infrastructure_stop.json',{'time_utc':b.now(),'error':a.get('error'),'infra_messages':infra,'no_later_questions_started':True,'memory_save_attempted':False})
    raise RuntimeError('Infrastructure failure; stopped before next question: '+q['id']+' '+str(infra or a.get('error')))
   if not (f/'memory_save.json').exists():b.write(f/'memory_save.json',save(client,q,f,a))
   snapshot(f/'memory_after_snapshot.json')
   with psycopg.connect(host=dotenv_values(b.UP/'.env')['POSTGRES_HOST'],port=dotenv_values(b.UP/'.env')['POSTGRES_PORT'],dbname=dotenv_values(b.UP/'.env')['POSTGRES_DB'],user=dotenv_values(b.UP/'.env')['POSTGRES_USER'],password=dotenv_values(b.UP/'.env')['POSTGRES_PASSWORD'],row_factory=dict_row) as conn:
    ops=conn.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s ORDER BY op_id",(a['chat_id'],)).fetchall()
   b.write(f/'memory_ops.json',ops)
   initial_integrity()
   # Grading follows ingestion and cannot influence saving.
   b.grade(q,f)
   audit_and_summary('running')
  final_rows=initial_integrity();b.write(OUT/'final_memory_snapshot.json',final_rows);audit_and_summary('complete')
  b.write(OUT/'result_validity.json',{'valid_full_43_evaluation':True,'completed':43,'initial20_unchanged':True,'experiment_condition':'schema_memory_growing20','experiment_version':'v3','memory':counts()})
  b.write(OUT/'completion_receipt.json',{'completed_at_utc':b.now(),'evaluation_count':43,'initial_frozen_memories':20,'memory':counts(),'no_gold_based_save_selection':True})
  import subprocess,sys
  subprocess.run([sys.executable,str(OUT/'finalize_artifacts.py')],check=True)
 except Exception as exc:
  b.write(OUT/'worker_error.json',{'error':str(exc),'traceback':traceback.format_exc(),'time_utc':b.now()})
  audit_and_summary('needs_attention');raise
