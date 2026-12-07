"""Approved fixed43 evaluation: frozen20, one request per task, no history writes."""
import collections,csv,fcntl,hashlib,importlib.util,json,os,shutil,sys,traceback
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from dotenv import dotenv_values
import evaluation_transport as b
from freeze_reviewed import fingerprint
OUT=b.OUT;HISTORY=b.TEAM/'results/20261027_o3_schema_memory_history20';BASELINE=b.TEAM/'results/20261026_o3_original_no_memory_63'
FROZEN=json.loads((HISTORY/'history_freeze.json').read_text())
spec=importlib.util.spec_from_file_location('paper_alignment',b.ROOT/'output/reevaluation/pneuma_paper_alignment_20261026/reevaluate.py');paper=importlib.util.module_from_spec(spec);spec.loader.exec_module(paper)

def verify_memory():
 v=dotenv_values(b.UP/'.env')
 with psycopg.connect(host=v['POSTGRES_HOST'],port=v['POSTGRES_PORT'],dbname=v['POSTGRES_DB'],user=v['POSTGRES_USER'],password=v['POSTGRES_PASSWORD'],row_factory=dict_row,connect_timeout=15) as c:
  rows=c.execute('SELECT * FROM schema_memories').fetchall();ks=c.execute('SELECT count(*) AS n FROM memory_entries').fetchone()['n']
 assert len(rows)==20 and fingerprint(rows)==FROZEN['content_sha256'] and ks==0,'Frozen memory changed or Knowledge Store enabled'
 return {'schema_entries':20,'frozen_content_sha256':FROZEN['content_sha256'],'memory_entries':0,'schema_memory_code_loaded':True,'schema_retrieval_requested':True}
b.memory_counts=verify_memory

def paper_score(q,sc,a):
 usable=a['server_status']=='completed' and not a.get('error');pred=sc.get('extracted');gold=q['gold'];islist=isinstance(gold,list) or q['answer_type'].startswith('list');strict=float(bool(sc['correct']))
 pr=None;score=strict;cons=strict
 if islist:
  pr=paper.list_metrics(pred,gold) if usable and pred is not None else {'precision':0.,'recall':0.,'f1':0.,'true_positives':0,'predicted_items':0,'gold_items':len(gold)}
  score=cons=pr['f1']
 elif q['answer_type']=='numeric_approximate':score=float(paper.RAE(pred,gold)[0]) if usable and pred is not None else 0.
 return {'id':q['id'],'domain':q['domain'],'answer_type':q['answer_type'],'gold':gold,'extracted':pred,'strict_score':strict,'paper_aligned_proxy':score,'conservative_f1_only':cons,'list_precision':pr['precision'] if pr else None,'list_recall':pr['recall'] if pr else None,'list_f1':pr['f1'] if pr else None,'elapsed_s':a.get('elapsed_s'),'server_status':a['server_status'],'response':a.get('assistant_text',''),'error':a.get('error')}

def summarize(qs,phase,active=None):
 rows=[]
 for q in qs:
  f=OUT/'evaluation'/q['id']/'attempt_1'
  if (f/'score.json').exists():rows.append(paper_score(q,json.loads((f/'score.json').read_text()),json.loads((f/'attempt.json').read_text())))
 b.write(OUT/'scores.json',rows);paper.dump_csv(OUT/'scores.csv',rows)
 summary={}
 baseline=json.loads((HISTORY/'baseline_fixed43_paper_aligned_reference.json').read_text())['questions']
 for d in ['legal','wildfire','environment','ALL43']:
  rs=[r for r in rows if d=='ALL43' or r['domain']==d];bs=[r for r in baseline if d=='ALL43' or r['domain']==d]
  summary[d]={'scored':len(rs),'target':len(bs),'strict_correct':sum(x['strict_score'] for x in rs),'strict_accuracy_pct':100*sum(x['strict_score'] for x in rs)/len(rs) if rs else None,'paper_aligned_pct':100*sum(x['paper_aligned_proxy'] for x in rs)/len(rs) if rs else None,'conservative_f1_only_pct':100*sum(x['conservative_f1_only'] for x in rs)/len(rs) if rs else None,'no_memory_strict_pct':100*sum(x['strict_score'] for x in bs)/len(bs),'no_memory_paper_aligned_pct':100*sum(x['paper_aligned_proxy'] for x in bs)/len(bs)}
 b.write(OUT/'summary.json',summary)
 status={'phase':phase,'active':active,'scored':len(rows),'target':43,'strict_correct':sum(x['strict_score'] for x in rows),'time_utc':b.now(),'memory_fingerprint':verify_memory()['frozen_content_sha256']};b.write(OUT/'evaluation_status.json',status)
 (OUT/'summary.md').write_text('# Matched o3 Schema Memory fixed43\n\nStatus: '+phase+f'; {len(rows)}/43 scored. Partial percentages are not final.\n\nFrozen20: 13 first-turn histories and seven corrected histories (27 construction requests); all final analyses reviewed. This is curated memory, not automatic one-pass ingestion.\n\n| Dataset | N scored/target | No Memory strict | Schema strict | No Memory paper-aligned | Schema paper-aligned |\n|---|---:|---:|---:|---:|---:|\n'+'\n'.join(f'| {d} | {v["scored"]}/{v["target"]} | {v["no_memory_strict_pct"]:.2f}% | {v["strict_accuracy_pct"] if v["strict_accuracy_pct"] is not None else "pending"} | {v["no_memory_paper_aligned_pct"]:.2f}% | {v["paper_aligned_pct"] if v["paper_aligned_pct"] is not None else "pending"} |' for d,v in summary.items())+'\n\nList/set partial credit uses Precision/Recall/F1. Scalar and mixed-type aggregation assumptions are pinned in scoring_protocol.json. Observational audit logging adds overhead compared to the original No Memory backend.\n')
 print(b.now(),phase,active or '',len(rows),'scored',flush=True)

if __name__=='__main__':
 OUT.mkdir(parents=True,exist_ok=True);lock=(OUT/'worker.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 allqs=json.loads((HISTORY/'manifest.json').read_text())['questions'];byid={q['id']:q for q in allqs if q['proposed_role']=='test'};assert len(byid)==43
 order=[x for x in json.loads((BASELINE/'evaluation_order.json').read_text()) if x in byid];qs=[byid[x] for x in order];assert len(qs)==43
 try:
  if not (OUT/'config.json').exists():
   verify_memory()
   hc=json.loads((HISTORY/'config.json').read_text())
   for key,check in hc['baseline_hash_checks'].items():assert b.digest((b.TEAM if key.startswith('harness/') else b.UP)/key)==check['expected']
   for q in qs:
    old=json.loads((BASELINE/'evaluation'/q['id']/'attempt_1/request.json').read_text());assert old['message']==q['query'] and old['use_memory'] is False and old['plan_mode'] is False
   for name in ['manifest.json','scoring_protocol.json','baseline_fixed43_paper_aligned_reference.json']:shutil.copy2(HISTORY/name,OUT/name)
   b.write(OUT/'evaluation_order.json',order)
   b.write(OUT/'config.json',dict(hc,evaluation_authorized=True,authorized_at_utc=b.now(),use_schema_memory=True,history_count=20,evaluation_count=43,history_directory=str(HISTORY),frozen_content_sha256=FROZEN['content_sha256'],single_original_user_turn=True,automatic_retries=False,history_curated=True,history_original_requests=20,history_followup_requests=7,history_first_pass_strict_correct=14,history_final_approved=20,history_first_turn_accepted=13,report_requirement='Explicitly disclose curated20: seven historical follow-ups, 27 construction requests, not 20/20 independent evaluation accuracy.',expected_cost_usd_range=[10,30]))
   (OUT/'source_snapshots').mkdir(exist_ok=True)
   for p in Path(__file__).parent.glob('*.py'):shutil.copy2(p,OUT/'source_snapshots'/p.name)
  client=b.Client(base_url=b.BASE,log_path=b.LOG)
  assert client._get('/api/schema-memory/status')['knowledge_store_enabled'] is False
  for q in qs:
   folder=OUT/'evaluation'/q['id']/'attempt_1'
   if (folder/'attempt.json').exists():
    a=json.loads((folder/'attempt.json').read_text())
    if a['server_status']=='running':raise RuntimeError('Interrupted first attempt requires inspection; never rerun')
    if (folder/'score.json').exists():continue
    b.grade(q,folder);continue
   summarize(qs,'running',q['id']);rec=b.run_question(client,q,folder)
   try:
    turns=client._get('/api/conversation-logs/turns',params={'session_id':rec['chat_id'],'limit':10})['items'];assert len(turns)==1
    ev=client._get('/api/conversation-logs/turns/'+str(turns[0]['turn_id']));b.write(folder/'evidence.json',ev)
    settings=ev['request_settings'];assert settings['model']=='o3-2025-04-16' and settings['schema_effective'] is True and settings['knowledge_effective'] is False
    snap=ev.get('memory_snapshot',{});events=[json.loads(s) for s in (folder/'stream.jsonl').read_text().splitlines() if s];mem_events=[x for x in events if x.get('sender')=='schema_memory'];assert mem_events and mem_events[0]['enabled'] is True
    assert not snap.get('knowledge_memories')
    if snap.get('schema_memories') and rec['server_status']=='completed':assert snap.get('schema_context'),'Retrieved memory not actually included in planner prompt'
   except Exception as exc:
    b.write(folder/'evidence_error.json',{'error':str(exc),'time':b.now()})
    if rec['server_status']=='completed':raise
   b.grade(q,folder);summarize(qs,'running')
  summarize(qs,'complete');verify_memory()
 except Exception as exc:
  b.write(OUT/'worker_error.json',{'error':str(exc),'traceback':traceback.format_exc(),'time':b.now()});summarize(qs,'needs_attention');raise
