"""Freeze only newly executed, explicitly reviewed historical sessions; no evaluation."""
import hashlib,json
from pathlib import Path
import requests
import history_transport as b
OUT=b.OUT

def fingerprint(rows):
 fields=('memory_id','session_id','domain','question','intent_summary','target_schema','script','user_definitions','status')
 stable=[{k:r.get(k) for k in fields} for r in rows];stable.sort(key=lambda x:str(x['memory_id']))
 return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()

def main():
 qs=json.loads((OUT/'manifest.json').read_text())['questions'];expected={q['id'] for q in qs if q['proposed_role']=='history'}
 records=json.loads((OUT/'reviewed_new_histories.json').read_text())
 assert len(records)==20 and {r['id'] for r in records}==expected
 assert all(r.get('review_status')=='approved' and r.get('answer_verified') and r.get('execution_verified') and r.get('scope_verified') for r in records)
 client=b.Client(base_url=b.BASE,log_path=b.LOG)
 assert not (OUT/'freeze_started.json').exists(),'Inspect incomplete freeze before resuming'
 assert not client._get('/api/schema-memory/entries',params={'status':'all','limit':100})['items']
 b.write(OUT/'freeze_started.json',{'time':b.now(),'saved':[]})
 saved=[]
 for rec in records:
  folder=OUT/'history'/rec['id']/('turn_'+str(rec['source_turn']))
  state=json.loads((folder/'state.json').read_text())['state'];attempt=json.loads((folder/'attempt.json').read_text())
  assert state['is_S_executed'] and state['S'] and state['T']
  live=client.get_state(attempt['chat_id'])['state']
  assert live['is_S_executed'] and live['S']==state['S'] and set(live['T'])==set(state['T']), 'Live state changed since semantic review'
  response=requests.post(b.BASE+'/api/schema-memory/from-chat',headers=client._headers(),json={'session_id':attempt['chat_id'],'domain':rec['domain'],'intent_summary':rec['intent_summary'],'user_definitions':{}},timeout=60);response.raise_for_status()
  saved.append({'id':rec['id'],'source_turn':rec['source_turn'],'memory_id':response.json()['memory_id']})
  b.write(OUT/'freeze_started.json',{'time':b.now(),'saved':saved})
 page=client._get('/api/schema-memory/entries',params={'status':'all','limit':100});rows=page['items'];assert len(rows)==20 and not page.get('has_more')
 assert all(row['session_id'].startswith('o3-schema-history-') for row in rows)
 for rec in records:
  row=next(x for x in rows if x['session_id']=='o3-schema-history-'+rec['id'])
  state=json.loads((OUT/'history'/rec['id']/('turn_'+str(rec['source_turn']))/'state.json').read_text())['state']
  assert row['script']==state['S'] and set(row['target_schema'])==set(state['T'])
 b.write(OUT/'history_freeze.json',{'review_status':'approved','entries':rows,'task_memory_map':saved,'content_sha256':fingerprint(rows),'time':b.now(),'origin':'20 newly executed o3 histories; no prior model memories reused','evaluation_attempts':0,'frozen_for':'43 held-out questions; no evaluation memory writes authorized'})
 print('20 newly reviewed histories saved and frozen. Evaluation NOT started.')

if __name__=='__main__':main()
