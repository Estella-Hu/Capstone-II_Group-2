"""43-question no-memory repeat; no ingestion, no semantic prompt changes."""
import ast,fcntl,hashlib,importlib.util,json,statistics,traceback,zipfile
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from dotenv import dotenv_values
import transport as b
OUT=b.OUT
spec=importlib.util.spec_from_file_location('paper',b.ROOT/'output/reevaluation/pneuma_paper_alignment_20261026/reevaluate.py');paper=importlib.util.module_from_spec(spec);spec.loader.exec_module(paper)
node=next(n for n in ast.parse((b.ROOT/'output/pneuma-o3-schema/evaluate_fixed43.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='paper_score');exec(compile(ast.Module(body=[node],type_ignores=[]),'prior_paper_score','exec'),globals())
def db():
 v=dotenv_values(b.UP/'.env');return psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row)
def snapshot(path=None):
 with db() as c:
  rows=c.execute('SELECT * FROM schema_memories ORDER BY created_at,memory_id').fetchall()
  cold=c.execute('SELECT count(*) n FROM schema_memory_cold').fetchone()['n'];ks=c.execute('SELECT count(*) n FROM memory_entries').fetchone()['n']
 assert len(rows)==cold==ks==0,'No-memory state changed'
 if path:b.write(path,rows)
 return {'schema_entries':0,'cold_entries':0,'knowledge_entries':0}
b.memory_counts=snapshot
manifest=json.loads((OUT/'manifest.json').read_text())['questions'];byid={q['id']:q for q in manifest};order=json.loads((OUT/'evaluation_order.json').read_text());qs=[byid[x] for x in order];assert len(qs)==43

def summarize(phase,active=None):
 records=[];audits=[]
 for q in qs:
  f=OUT/'test'/q['id']
  if not (f/'score.json').exists():continue
  a=json.loads((f/'attempt.json').read_text());sc=json.loads((f/'score.json').read_text());records.append(paper_score(q,sc,a))
  required=['attempt.json','request.json','stream.jsonl','backend.redacted.log','evidence.json','state.json','e2e_script.txt','memory_before_snapshot.json','memory_after_snapshot.json','memory_save.json','memory_ops.json','score.json']
  missing=[n for n in required if not (f/n).exists()];audits.append({'id':q['id'],'missing':missing,'files':{p.name:{'bytes':p.stat().st_size,'sha256':b.digest(p)} for p in f.iterdir() if p.is_file()}})
 b.write(OUT/'scores.json',records);paper.dump_csv(OUT/'scores.csv',records)
 summary={}
 for d in ['legal','wildfire','environment','ALL43']:
  rs=[r for r in records if d=='ALL43' or r['domain']==d];summary[d]={'scored':len(rs),'strict_correct':sum(r['strict_score'] for r in rs),'strict_accuracy_pct':100*statistics.mean(r['strict_score'] for r in rs) if rs else None,'paper_aligned_pct':100*statistics.mean(r['paper_aligned_proxy'] for r in rs) if rs else None}
 b.write(OUT/'summary.json',summary)
 b.write(OUT/'logging_audit.json',{'phase':phase,'time_utc':b.now(),'missing_file_count':sum(len(a['missing']) for a in audits),'rows':audits,'limits':['bounded execution previews','provider private reasoning unavailable','secrets redacted']})
 assert not any(a['missing'] for a in audits),'Required logging files missing'
 b.write(OUT/'status.json',{'phase':phase,'active':active,'evaluation_processed':len(records),'strict_correct':sum(r['strict_score'] for r in records),'target':43,'memory':snapshot(),'time_utc':b.now(),'condition':'no_memory'})
 print(b.now(),phase,active or '',len(records),summary['ALL43'],flush=True)
 return records

def main():
 lock=(OUT/'worker.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 b.backend_pid();snapshot();client=b.Client(base_url=b.BASE,log_path=b.LOG)
 for key,check in json.loads((OUT/'baseline_hash_checks.json').read_text()).items():assert b.digest((b.TEAM if key.startswith('harness/') else b.UP)/key)==check['expected'],key
 for q in qs:
  f=OUT/'test'/q['id'];f.mkdir(exist_ok=True)
  if (f/'score.json').exists():continue
  snapshot(f/'memory_before_snapshot.json');summarize('running',q['id'])
  if (f/'attempt.json').exists():raise RuntimeError('Existing unscored attempt requires inspection; no automatic retries')
  a=b.run_question(client,q,f)
  turns=client._get('/api/conversation-logs/turns',params={'session_id':a['chat_id'],'limit':10})['items'];assert len(turns)==1
  ev=client._get('/api/conversation-logs/turns/'+str(turns[0]['turn_id']));b.write(f/'evidence.json',ev)
  settings=ev['request_settings'];assert settings['model']=='o3-2025-04-16' and not settings['schema_effective'] and not settings['knowledge_effective'] and not settings['plan_mode']
  ms=ev.get('memory_snapshot',{});assert not ms.get('schema_memories') and not ms.get('schema_context') and not ms.get('knowledge_memories') and not ms.get('knowledge_context')
  events=[json.loads(x) for x in (f/'stream.jsonl').read_text().splitlines() if x]
  infra=[e.get('text','') for e in events if any(marker in e.get('text','').lower() for marker in ['credit_balance_exhausted','insufficient_quota','no credits remaining','connection error','connection reset','error code: 429','error code: 502','error code: 503','error code: 504'])]
  snapshot(f/'memory_after_snapshot.json')
  with db() as c:ops=c.execute("SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s ORDER BY op_id",(a['chat_id'],)).fetchall()
  assert not ops,'Schema memory accessed in no-memory run';b.write(f/'memory_ops.json',ops)
  if infra:
   b.write(f/'infrastructure_stop.json',{'time_utc':b.now(),'infra_messages':infra,'memory_save_attempted':False,'no_later_questions_started':True});raise RuntimeError('Infrastructure failure: '+q['id']+' '+str(infra))
  b.write(f/'memory_save.json',{'status':'disabled_no_memory','after':snapshot()})
  b.grade(q,f);summarize('running')
 records=summarize('complete');snapshot(OUT/'final_memory_snapshot.json')
 metrics={'n':43,'strict_correct':int(sum(r['strict_score'] for r in records)),'strict_accuracy_pct':100*statistics.mean(r['strict_score'] for r in records),'f1_partial_quality_pct':100*statistics.mean(r['conservative_f1_only'] for r in records),'expanded_paper_aligned_proxy_pct':100*statistics.mean(r['paper_aligned_proxy'] for r in records),'initial_memory_count':0,'final_memory_count':0,'total_question_seconds':sum(r['elapsed_s'] for r in records)}
 b.write(OUT/'final_metrics.json',metrics);b.write(OUT/'completion_receipt.json',{'time_utc':b.now(),'evaluation_count':43,'memory':snapshot(),'all43_memory_disabled_verified':True,'required_logging_missing':0})
 (OUT/'final_report.md').write_text(f"# {OUT.name}\n\nStrict accuracy: {metrics['strict_correct']}/43 ({metrics['strict_accuracy_pct']:.2f}%).\n\nSame o3-2025-04-16 and held-out43/order. Original /api/chat/ endpoint; fresh session per question; no schema retrieval or ingestion; Knowledge Store off. Memory independently backed up/reset before this repeat and verified zero before/after every question. Existing observational trace collectors added compared with original v1, without schema prompt hooks. Logs contain bounded execution previews; provider private reasoning unavailable.\n")
 with zipfile.ZipFile(OUT/'nomemory.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in sorted(OUT.rglob('*')):
   if p.is_file() and not p.name.endswith('.zip') and '__pycache__' not in p.parts:z.write(p,str(Path(OUT.name)/p.relative_to(OUT)))
 with zipfile.ZipFile(OUT/'nomemory.zip') as z:assert z.testzip() is None
if __name__=='__main__':
 try:main()
 except Exception as exc:
  b.write(OUT/'worker_error.json',{'time_utc':b.now(),'error':str(exc),'traceback':traceback.format_exc()});summarize('needs_attention');raise
