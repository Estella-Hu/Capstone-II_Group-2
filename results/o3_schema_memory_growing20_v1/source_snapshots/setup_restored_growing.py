from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,os,shutil
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg import sql
from dotenv import dotenv_values
R=Path(__file__).resolve().parents[2];TEAM=R/'Capstone-II_Group-2';OLD=TEAM/'results/20261027_o3_schema_memory_history20'
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');OUT=TEAM/'results'/('o3_schema_frozen20_growing43_'+stamp);OUT.mkdir(mode=0o700)
v=dotenv_values(R/'pneuma-seeker-untouched/.env');assert v['POSTGRES_HOST'] in ('localhost','127.0.0.1') and v['LLM_PATH']=='o3-2025-04-16'
frozen=json.loads((OLD/'history_freeze.json').read_text());rows=frozen['entries'];assert len(rows)==20
fields=('memory_id','session_id','domain','question','intent_summary','target_schema','script','user_definitions','status')
def fp(rs):
 stable=[{k:x.get(k) for k in fields} for x in rs];stable.sort(key=lambda x:str(x['memory_id']))
 return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
assert fp(rows)==frozen['content_sha256']
prev=json.loads((TEAM/'results/20261027_o3_schema_memory_fixed43/config.json').read_text());assert prev['frozen_content_sha256']==fp(rows)
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n')
with psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row) as c:
 tables=['schema_memories','schema_memory_cold','memory_entries']
 for t in tables:c.execute(sql.SQL('LOCK TABLE {} IN ACCESS EXCLUSIVE MODE').format(sql.Identifier(t)))
 backup={t:c.execute(sql.SQL('SELECT * FROM {}').format(sql.Identifier(t))).fetchall() for t in tables}
 p=OUT/'memory_before_reset.json';write(p,backup);p.chmod(0o600)
 with p.open('r+') as f:os.fsync(f.fileno())
 assert all(len(json.loads(p.read_text())[t])==len(backup[t]) for t in tables)
 for t in ['schema_memory_cold','schema_memories','memory_entries']:c.execute(sql.SQL('DELETE FROM {}').format(sql.Identifier(t)))
 zero={t:c.execute(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(t))).fetchone()['n'] for t in tables};assert all(x==0 for x in zero.values())
 for row in rows:
  keys=list(row);values=[Jsonb(row[k]) if k in ('target_schema','user_definitions') else row[k] for k in keys]
  c.execute(sql.SQL('INSERT INTO schema_memories ({}) VALUES ({})').format(sql.SQL(',').join(map(sql.Identifier,keys)),sql.SQL(',').join(sql.Placeholder() for _ in keys)),values)
 restored=c.execute('SELECT * FROM schema_memories').fetchall();assert fp(restored)==frozen['content_sha256']
with psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row) as c:
 restored=c.execute('SELECT * FROM schema_memories').fetchall();assert len(restored)==20 and fp(restored)==frozen['content_sha256']
write(OUT/'initial_memory_snapshot.json',restored)
write(OUT/'reset_restore_receipt.json',{'time_utc':stamp,'model':v['LLM_PATH'],'storage':'Docker PostgreSQL localhost:5432/pneuma_users','before':{t:len(backup[t]) for t in tables},'reset_counts':zero,'after':{'schema_memories':20,'schema_memory_cold':0,'memory_entries':0},'frozen_sha256':fp(restored),'matches_prior_22_of_43_experiment':True,'restored_all_original_fields':True,'source':str(OLD/'history_freeze.json'),'audit_logs_datasets_indices_archives_preserved':True})
for n in ['history_freeze.json','manifest.json','scoring_protocol.json','baseline_fixed43_paper_aligned_reference.json']:shutil.copy2(OLD/n,OUT/n)
prior=TEAM/'results/o3_schema_memory_growing_20261029T040302Z'
src=(prior/'growing_transport.py').read_text().replace(str(prior),str(OUT)).replace('o3-grow-20261029T040302Z-','o3-restored-'+stamp+'-')
(OUT/'growing_transport.py').write_text(src)
write(OUT/'config.json',{'model':v['LLM_PATH'],'initial_count':20,'initial_source':'exact prior frozen20; no regeneration','initial_sha256':fp(restored),'evaluation_count':43,'evaluation_schema_retrieval':True,'knowledge_store':False,'lifecycle':'off','save_policy':'completed executed analyses saved before scoring; no gold-based filtering or corrective followups','deadline_s':1500,'automatic_agent_retries':False,'fresh_sessions':True,'prior_failed_design_run':str(prior),'initial_curation':'13 first-turn, 7 corrected histories; 27 original construction requests','from_chat_note':'existing endpoint increments convergence counters; lifecycle off; automatic saves are not human verification'})
(OUT/'README.md').write_text('Exact prior frozen20 restored, then 43 fresh o3 questions with sequential memory ingestion. Initial content SHA256: '+fp(restored)+'. Gold scoring happens after ingestion. Prior aborted experiment and all logs are preserved.\n')
(R/'output/pneuma-o3-schema/latest_restored_run.txt').write_text(str(OUT)+'\n')
print(OUT);print('Reset and exact frozen20 restoration verified:',fp(restored))
