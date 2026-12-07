from pathlib import Path
import shutil
R=Path(__file__).resolve().parents[2];OUT=Path((Path(__file__).parent/'latest_restored_run.txt').read_text().strip())
prior=R/'Capstone-II_Group-2/results/o3_schema_memory_growing_20261029T040302Z'
src=(prior/'run_growing.py').read_text().split("if __name__=='__main__':")[0]
src+= '''
import ast, hashlib
from psycopg.rows import dict_row
spec=importlib.util.spec_from_file_location('paper',b.ROOT/'output/reevaluation/pneuma_paper_alignment_20261026/reevaluate.py')
paper=importlib.util.module_from_spec(spec);spec.loader.exec_module(paper)
node=next(n for n in ast.parse((b.PRIVATE/'evaluate_fixed43.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='paper_score')
exec(compile(ast.Module(body=[node],type_ignores=[]),'prior_paper_score','exec'),globals())

def snapshot(path):
 v=dotenv_values(b.UP/'.env')
 with psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row) as c:
  rows=c.execute('SELECT * FROM schema_memories ORDER BY created_at,memory_id').fetchall()
 b.write(path,rows)
 return rows

def initial_integrity():
 frozen=json.loads((OUT/'history_freeze.json').read_text())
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
  missing=[name for name in needed if not (f/name).exists()]
  audits.append({'id':q['id'],'missing':missing,'files':{p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in f.iterdir() if p.is_file()}})
 b.write(OUT/'scores.json',records);paper.dump_csv(OUT/'scores.csv',records)
 old=json.loads((b.TEAM/'results/20261027_o3_schema_memory_fixed43/scores.json').read_text());old={r['id']:r for r in old}
 summary={}
 for d in ['legal','wildfire','environment','ALL43']:
  rs=[x for x in records if d=='ALL43' or x['domain']==d]
  summary[d]={'scored':len(rs),'strict_correct':sum(x['strict_score'] for x in rs),'strict_accuracy_pct':100*sum(x['strict_score'] for x in rs)/len(rs) if rs else None,'paper_aligned_pct':100*sum(x['paper_aligned_proxy'] for x in rs)/len(rs) if rs else None,'prior_frozen_strict_on_same_questions':sum(old[x['id']]['strict_score'] for x in rs)}
 b.write(OUT/'summary.json',summary)
 b.write(OUT/'logging_audit.json',{'phase':phase,'time_utc':b.now(),'completed_scored':len(records),'missing_file_count':sum(len(a['missing']) for a in audits),'rows':audits,'limits':['execution result tables use original bounded previews','provider internal reasoning unavailable','secrets redacted']})
 status(phase,active)

if __name__=='__main__':
 lock=(OUT/'worker.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 manifest=json.loads((OUT/'manifest.json').read_text())['questions'];byid={q['id']:q for q in manifest}
 order=[i for i in json.loads((BASE/'evaluation_order.json').read_text()) if byid[i]['proposed_role']=='test']
 assert len(order)==43;qs=[byid[i] for i in order];b.write(OUT/'evaluation_order.json',order)
 try:
  hc=json.loads((OLD/'config.json').read_text())
  for key,check in hc['baseline_hash_checks'].items():assert b.digest((b.TEAM if key.startswith('harness/') else b.UP)/key)==check['expected'],key
  initial_integrity()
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
   if not (f/'memory_save.json').exists():b.write(f/'memory_save.json',save(client,q,f,a))
   snapshot(f/'memory_after_snapshot.json')
   b.grade(q,f)
   audit_and_summary('running')
  initial_integrity();audit_and_summary('complete')
 except Exception as exc:
  b.write(OUT/'worker_error.json',{'error':str(exc),'traceback':traceback.format_exc(),'time_utc':b.now()})
  audit_and_summary('needs_attention');raise
'''
# Status should explicitly distinguish restored seed memories from new evaluation saves.
src=src.replace("'history_processed':sum(r['role']=='history' for r in rows)","'initial_frozen_memories':20,'history_regenerated':False")
(OUT/'run_growing.py').write_text(src)
snap=OUT/'source_snapshots';snap.mkdir(exist_ok=True)
for p in [OUT/'run_growing.py',OUT/'growing_transport.py']+list((R/'Capstone-II_Group-2/backend').glob('*.py'))+list((R/'output/pneuma-o3-schema').glob('*.py')):
 shutil.copy2(p,snap/p.name)
print(OUT/'run_growing.py')
