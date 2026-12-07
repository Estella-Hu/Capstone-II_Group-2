"""Read-only parity checks followed by owner-scoped, backed-up reset."""
import hashlib,json,os,shutil,sys
from pathlib import Path
import psycopg,requests
from psycopg.rows import dict_row
from dotenv import dotenv_values
R=Path(__file__).resolve().parents[2];UP=R/'pneuma-seeker-untouched';TEAM=R/'Capstone-II_Group-2';OUT=TEAM/'results/20261027_o3_schema_memory_history20';OLD=TEAM/'results/20261026_o3_original_no_memory_63'
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,default=str)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v=dotenv_values(UP/'.env');old=json.loads((OLD/'config.json').read_text());checks={}
for key,expected in old['hashes'].items():
 p=(TEAM if key.startswith('harness/') else UP)/key
 checks[key]={'expected':expected,'actual':sha(p)}
assert all(x['actual']==x['expected'] for x in checks.values()),'Baseline hash mismatch'
for k,expected in old['env_switches'].items():assert v[k]==expected,(k,'env mismatch')
shutil.copy2(OLD/'manifest.json',OUT/'manifest.json')
qs=json.loads((OUT/'manifest.json').read_text())['questions'];hs=[q for q in qs if q['proposed_role']=='history'];assert len(hs)==20
order=json.loads((OLD/'evaluation_order.json').read_text());order=[x for x in order if x in {q['id'] for q in hs}];write(OUT/'history_order.json',order)
r=requests.post('http://127.0.0.1:8001/api/auth/login',json={'email':v['ADMIN_EMAIL'],'password':v['ADMIN_PASSWORD']},timeout=30);r.raise_for_status();h={'Authorization':'Bearer '+r.json()['access_token']}
status=requests.get('http://127.0.0.1:8001/api/schema-memory/status',headers=h,timeout=30);status.raise_for_status();assert status.json()['knowledge_store_enabled'] is False
counts={}
for d in ['legal','wildfire','environment']:
 r=requests.get('http://127.0.0.1:8001/api/chat/dataset_tables/'+d,headers=h,timeout=30);r.raise_for_status();counts[d]=len(r.json()['tables'])
with psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row) as c:
 uid=c.execute('SELECT user_id FROM users WHERE email=%s',(v['ADMIN_EMAIL'],)).fetchone()['user_id']
 assert c.execute('SELECT count(*) AS n FROM memory_entries').fetchone()['n']==0
 entries=c.execute('SELECT * FROM schema_memories WHERE user_id=%s',(uid,)).fetchall();cold=c.execute('SELECT a.* FROM schema_memory_cold a JOIN schema_memories b USING(memory_id) WHERE b.user_id=%s',(uid,)).fetchall()
 p=OUT/'backups/matched_schema_memory_before_reset.json'
 if p.exists():raise RuntimeError('Reset checkpoint exists; inspect before running again')
 write(p,{'entries':entries,'cold':cold});p.chmod(0o600)
 assert len(json.loads(p.read_text())['entries'])==len(entries)
 c.execute('DELETE FROM schema_memories WHERE user_id=%s',(uid,))
 assert c.execute('SELECT count(*) AS n FROM schema_memories WHERE user_id=%s',(uid,)).fetchone()['n']==0
write(OUT/'memory_reset_matched_server.json',{'backed_up':len(entries),'remaining':0,'user_id':uid,'scope':'authenticated experiment owner; other owners and all prior logs/results preserved'})
config={'model':v['LLM_PATH'],'embedding':v.get('EMBED_MODEL_PATH','text-embedding-3-small'),'python':str(UP/'.venv/bin/python'),'upstream_commit':old['upstream_commit'],'deadline_s':1500,'plan_mode':False,'use_memory':False,'history_use_schema_memory':False,'lifecycle':'off','table_counts':counts,'baseline_hash_checks':checks,'history_count':20,'test_count':43,'evaluation_authorized':False,'new_history_queries':'exact original query; corrections if necessary recorded separately, no gold answers in requests','history_review':'execution, answer and scope must be verified before final freeze','excluded_patches':['grounded_response','single_turn_policy','model_compat'],'schema_backend':'http://127.0.0.1:8001','baseline_backend_unchanged':'http://127.0.0.1:8000','future_scoring':'list/set Precision Recall F1; per-question mean; scalar criteria and assumptions retained from prior paper alignment, strict scores separate'}
write(OUT/'config.json',config)
protocol=json.loads((R/'output/reevaluation/pneuma_paper_alignment_20261026/scoring_protocol.json').read_text());protocol['scope']='new o3 schema experiment: 20 history excluded; future fixed 43 evaluation only';protocol['primary_paper_aligned_proxy']['aggregate']='unweighted mean question-level score, fixed N=43; report list-only mean F1 separately';protocol['constraints']={'evaluation_not_started':True,'historical_results_preserved':True};write(OUT/'scoring_protocol.json',protocol)
snapshot=OUT/'source_snapshots';snapshot.mkdir(exist_ok=True)
for p in [R/'output/pneuma-o3-schema/matched_schema_app.py',R/'output/pneuma-o3-schema/start.py']+[TEAM/'backend'/n for n in ['schema_chat.py','schema_memory.py','schema_lifecycle.py','experiment_trace.py','conversation_logging.py','database.py']]:shutil.copy2(p,snapshot/p.name)
write(OUT/'preflight.json',{'passed':True,'knowledge_store_entries':0,'schema_entries_before':len(entries),'schema_entries_after':0,'baseline_source_data_hashes_match':True,'dataset_table_counts':counts,'evaluation_attempts':0})
print('Preflight passed:',counts,'o3, baseline source/data hashes match, Schema store empty. 20 history tasks; 0 evaluation tasks.')
