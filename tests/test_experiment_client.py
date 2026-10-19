import json

from harness.client import PneumaClient


def test_experiment_client_drains_past_done_and_retains_audit_ids(monkeypatch,tmp_path):
    from harness import client as module
    seen=[]
    class Response:
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def raise_for_status(self): pass
        def iter_lines(self,decode_unicode=True):
            for event in [{'sender':'experiment','chat_id':'exp-chat','turn_id':'turn'},
                          {'sender':'assistant','text':'answer'},{'sender':'done','text':'done'},
                          {'sender':'log','text':'after done'}]:
                seen.append(event['sender'])
                yield json.dumps(event)
    def post(url,**kwargs):
        assert url.endswith('/api/experiments/runs/run/chat')
        assert kwargs['json']['task_id']=='q'
        assert 'use_memory' not in kwargs['json']
        return Response()
    monkeypatch.setattr(module.requests,'post',post)
    client=PneumaClient(log_path=tmp_path/'missing.log')
    monkeypatch.setattr(client,'_headers',lambda:{})
    result=client.chat('environment','question',experiment_run_id='run',task_id='q')
    assert seen[-1]=='log'
    assert result['experiment_turn_id']=='turn'
    assert result['chat_id']=='exp-chat'
    assert result['usage']['available'] is False
