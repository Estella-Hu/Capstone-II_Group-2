"""Prepare only: back up/reset local memory and restore the original frozen20."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from dotenv import dotenv_values
R=Path(__file__).resolve().parents[2];T=R/'Capstone-II_Group-2';UP=R/'pneuma-seeker-untouched';H=T/'results/o3_schema_memory_history20_v1';F=T/'results/o3_schema_memory_fixed20_v1';V2=T/'results/o3_schema_memory_fixed20_v2/run_01';O=T/'results/o3_schema_memory_growing20_v2'
assert not O.exists(),'growing20_v2 directory exists; inspect before resetting'
v=dotenv_values(UP/'.env');assert v['POSTGRES_HOST'] in ('localhost','127.0.0.1') and v['POSTGRES_DB']=='pneuma_users' and v['LLM_PATH']=='o3-2025-04-16'
frozen=json.loads((H/'history_freeze.json').read_text());fields=('memory_id','session_id','domain','question','intent_summary','target_schema','script','user_definitions','status')
def fp(rows):
 stable=sorted([{k:r.get(k) for k in fields} for r in rows],key=lambda r:str(r['memory_id']))
 return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
assert len(frozen['entries'])==20 and fp(frozen['entries'])==frozen['content_sha256']==json.loads((F/'config.json').read_text())['frozen_content_sha256']
checks={}
for key,c in json.loads((H/'config.json').read_text())['baseline_hash_checks'].items():
 p=(T if key.startswith('harness/') else UP)/key;actual=hashlib.sha256(p.read_bytes()).hexdigest();assert actual==c['expected'],key;checks[key]={'expected':c['expected'],'actual':actual,'match':True}
O.mkdir(mode=0o700)
for name in ['backups','frozen20','source_snapshots','evaluation']:(O/name).mkdir(mode=0o700)
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n')
def conn():return psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row,connect_timeout=15)
with conn() as c:
 tables=['schema_memories','schema_memory_cold','memory_entries']
 for t in tables:c.execute(sql.SQL('LOCK TABLE {} IN ACCESS EXCLUSIVE MODE').format(sql.Identifier(t)))
 backup={t:c.execute(sql.SQL('SELECT * FROM {}').format(sql.Identifier(t))).fetchall() for t in tables}
 backup['schema_memory_ops']=c.execute('SELECT * FROM schema_memory_ops ORDER BY op_id').fetchall()
 path=O/'backups/memory_before_reset.json';write(path,backup);path.chmod(0o600)
 with path.open('r+') as f:os.fsync(f.fileno())
 readback=json.loads(path.read_text());assert all(len(readback[t])==len(rows) for t,rows in backup.items())
 for t in ['schema_memory_cold','schema_memories','memory_entries']:c.execute(sql.SQL('DELETE FROM {}').format(sql.Identifier(t)))
 zero={t:c.execute(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(t))).fetchone()['n'] for t in tables};assert all(n==0 for n in zero.values())
 for row in frozen['entries']:
  keys=list(row);vals=[Jsonb(row[k]) if k in ('target_schema','user_definitions') else row[k] for k in keys]
  c.execute(sql.SQL('INSERT INTO schema_memories ({}) VALUES ({})').format(sql.SQL(',').join(map(sql.Identifier,keys)),sql.SQL(',').join(sql.Placeholder() for _ in keys)),vals)
 restored=c.execute('SELECT * FROM schema_memories ORDER BY created_at,memory_id').fetchall();assert len(restored)==20 and fp(restored)==frozen['content_sha256']
with conn() as c:
 restored=c.execute('SELECT * FROM schema_memories ORDER BY created_at,memory_id').fetchall();after={t:c.execute(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(t))).fetchone()['n'] for t in tables}
assert after=={'schema_memories':20,'schema_memory_cold':0,'memory_entries':0} and fp(restored)==frozen['content_sha256']
write(O/'initial_memory_snapshot.json',restored)
receipt={'time_utc':datetime.now(timezone.utc).isoformat(),'storage':'Docker PostgreSQL localhost:5432/pneuma_users','before':{t:len(backup[t]) for t in tables},'audit_ops_backed_up_and_preserved':len(backup['schema_memory_ops']),'backup_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'reset_verified_zero':zero,'after_commit_verified':after,'restored_count':20,'content_sha256':fp(restored),'matches_original_frozen20':True,'restored_all_original_fields':True,'prior_results_logs_sessions_datasets_indices_preserved':True,'evaluation_attempts':0}
write(O/'reset_restore_receipt.json',receipt)
for name in ['history_freeze.json','reviewed_history_corpus.jsonl','reviewed_new_histories.json','final_verification.json','preparation_summary.md']:shutil.copy2(H/name,O/'frozen20'/name)
for name in ['manifest.json','scoring_protocol.json','baseline_fixed43_paper_aligned_reference.json']:shutil.copy2(H/name,O/name)
order=json.loads((F/'evaluation_order.json').read_text());assert len(order)==43;write(O/'evaluation_order.json',order)
shutil.copytree(V2/'runtime',O/'source_snapshots/runtime',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
for name in ['score.py','client.py','lineage.py','run_single_turn.py']:shutil.copy2(T/'harness'/name,O/'source_snapshots'/name)
shutil.copy2(Path(__file__),O/'source_snapshots/prepare_growing20_v2.py')
write(O/'source_hashes.json',{str(p.relative_to(O/'source_snapshots')):hashlib.sha256(p.read_bytes()).hexdigest() for p in (O/'source_snapshots').rglob('*.py')})
write(O/'baseline_hash_checks.json',checks)
config=json.loads((F/'config.json').read_text());config.update(experiment_version='v2',experiment_condition='schema_memory_growing20',results_directory=str(O),created_at_utc=receipt['time_utc'],history_regenerated=False,initial_memory_source=str(H/'history_freeze.json'),evaluation_memory_writes=True,evaluation_authorized=False,preparation_only=True,evaluation_attempts=0,frozen_content_sha256=fp(restored),first_fixed_directory=str(F),previous_growing_directory=str(T/'results/o3_schema_memory_growing20_v1'),initial_seed_content_immutable=True,seed_count=20,save_policy='save completed executed analyses before scoring; no gold-based selection; record skips and failures',save_sequence='retrieve current memory, answer and execute, save, then next question',initial_usage_state_restored=True,fresh_sessions_required=True,fail_fast_on_credit_or_connection_errors=True)
write(O/'config.json',config)
write(O/'status.json',{'phase':'prepared_not_started','experiment_version':'v2','time_utc':receipt['time_utc'],'evaluation_started':False,'completed_questions':0,'target_questions':43,'memory_entries':20,'memory_fingerprint':fp(restored),'schema_retrieval':True,'initial_seed_content_immutable':True,'memory_may_increase_during_evaluation':True,'evaluation_memory_saving':True,'awaiting_explicit_evaluation_instruction':True})
(O/'README.md').write_text('# o3 Growing Schema Memory v2 preparation complete\n\nOnly preparation was authorized. Existing local memory was backed up and reset, then the exact original frozen20 was restored and verified. No model calls or evaluation questions were started.\n\nWhen explicitly authorized, use o3-2025-04-16, the same 43 questions/order, Schema retrieval ON and evaluation saving ON. Initial20 content stays unchanged; completed executed evaluation analyses are appended sequentially before scoring, without gold-based selection. Preserve all request, stream, state, script, evidence/provenance, memory before/after snapshots, error, token, timing, scoring, source, reset/restore and logging-audit files. Stop on infrastructure errors.\n')
print(json.dumps({'directory':str(O),'phase':'prepared_not_started','before':receipt['before'],'reset_verified_zero':zero,'after':after,'frozen_content_sha256':fp(restored),'baseline_hash_checks_passed':len(checks),'evaluation_attempts':0},indent=2))
