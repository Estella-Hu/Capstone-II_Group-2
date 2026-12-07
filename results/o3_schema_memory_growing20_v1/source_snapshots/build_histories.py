"""Only the approved 20 historical questions. Never runs the held-out 43."""
import fcntl,json,os,sys,traceback
from pathlib import Path
import requests
import history_transport as b
OUT=b.OUT

def status(phase,active=None):
 rows=[]
 for q in qs:
  f=OUT/'history'/q['id']/'turn_1'
  if (f/'attempt.json').exists():
   a=json.loads((f/'attempt.json').read_text());s=json.loads((f/'score.json').read_text()) if (f/'score.json').exists() else {}
   st=json.loads((f/'state.json').read_text()).get('state',{}) if (f/'state.json').exists() else {}
   rows.append({'id':q['id'],'status':a['server_status'],'finished':a['finished'],'executed':st.get('is_S_executed',False),'correct':s.get('correct'),'elapsed_s':a.get('elapsed_s')})
 b.write(OUT/'preparation_status.json',{'phase':phase,'active':active,'history_attempts':len(rows),'completed':sum(x['status']=='completed' for x in rows),'executed':sum(x['executed'] for x in rows),'answer_check_passed':sum(x['correct'] is True for x in rows),'history_target':20,'evaluation_attempts':0,'history_rows':rows,'updated_at':b.now()})
 print(b.now(),phase,active or '',len(rows),'attempted',flush=True)

if __name__=='__main__':
 lock=(OUT/'history_worker.lock').open('w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 manifest=json.loads((OUT/'manifest.json').read_text())['questions'];selected={q['id']:q for q in manifest if q['proposed_role']=='history'}
 assert len(selected)==20
 order=json.loads((OUT/'history_order.json').read_text());qs=[selected[x] for x in order]
 client=b.Client(base_url=b.BASE,log_path=b.LOG)
 try:
  for i,q in enumerate(qs):
   folder=OUT/'history'/q['id']/'turn_1'
   if (folder/'attempt.json').exists():
    if not (folder/'score.json').exists():raise RuntimeError('Existing ungraded attempt; inspect before resume')
    continue
   # Memory remains empty while independently constructing all histories.
   assert not client._get('/api/schema-memory/entries',params={'status':'all','limit':1})['items']
   status('building_history',q['id'])
   rec=b.run_question(client,q,folder)
   if rec.get('state_error'):raise RuntimeError(rec['state_error'])
   turns=client._get('/api/conversation-logs/turns',params={'session_id':rec['chat_id'],'limit':10})['items']
   assert len(turns)==1
   ev=client._get('/api/conversation-logs/turns/'+str(turns[0]['turn_id']));b.write(folder/'evidence.json',ev)
   assert not ev.get('memory_snapshot',{}).get('schema_memories')
   assert not ev.get('memory_snapshot',{}).get('schema_context')
   if rec['server_status']!='completed':raise RuntimeError('History request failed; requires review')
   b.grade(q,folder)
   if i<3:
    assert rec['finished'] and (folder/'state.json').exists() and ev['request_settings']['model']=='o3-2025-04-16'
   status('building_history')
  status('awaiting_semantic_review')
 except Exception as exc:
  b.write(OUT/'worker_error.json',{'error':str(exc),'traceback':traceback.format_exc(),'time':b.now()});status('needs_attention');raise
