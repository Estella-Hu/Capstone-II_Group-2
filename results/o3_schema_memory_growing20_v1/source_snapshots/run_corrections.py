"""Explicitly reviewed historical clarifications only; never held-out evaluations."""
import json
from pathlib import Path
import history_transport as b
OUT=b.OUT

def main():
 status=json.loads((OUT/'preparation_status.json').read_text());assert status['phase']=='awaiting_semantic_review' and status['completed']==20
 tasks={q['id']:q for q in json.loads((OUT/'manifest.json').read_text())['questions'] if q['proposed_role']=='history'}
 client=b.Client(base_url=b.BASE,log_path=b.LOG)
 plan=json.loads((OUT/'history_correction_plan.json').read_text())
 for item in plan:
  q=tasks[item['id']];turn=item.get('rejected_turn',1)+1;folder=OUT/'history'/q['id']/('turn_'+str(turn))
  if (folder/'attempt.json').exists():
   assert (folder/'score.json').exists(),'Inspect interrupted clarification; never silently retry'
   continue
  assert not client._get('/api/schema-memory/entries',params={'status':'all','limit':1})['items']
  b.write(OUT/'correction_status.json',{'phase':'clarifying_history','active':q['id'],'source_turn':turn,'evaluation_attempts':0,'time':b.now()})
  print('Clarifying',q['id'],'turn',turn,flush=True)
  rec=b.run_question(client,dict(q,query=item['message']),folder)
  assert rec['server_status']=='completed' and not rec.get('state_error')
  turns=client._get('/api/conversation-logs/turns',params={'session_id':rec['chat_id'],'limit':20})['items']
  target=next(t for t in turns if t['turn_number']==turn)
  ev=client._get('/api/conversation-logs/turns/'+str(target['turn_id']));b.write(folder/'evidence.json',ev)
  assert not ev['memory_snapshot'].get('schema_memories')
  b.grade(q,folder)
 b.write(OUT/'correction_status.json',{'phase':'awaiting_final_review','evaluation_attempts':0,'time':b.now()})
 print('Historical clarifications finished; manual final review/freeze still required.',flush=True)

if __name__=='__main__':main()
