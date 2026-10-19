import json
import pytest

from harness.client import PneumaClient


@pytest.mark.parametrize("experimental",[False,True])
def test_experiment_client_drains_past_done_and_retains_audit_ids(monkeypatch,tmp_path,experimental):
    from harness import client as module
    seen=[]
    class Response:
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def raise_for_status(self): pass
        def iter_lines(self,decode_unicode=True):
            for event in [{'sender':'experiment' if experimental else 'conversation_log','chat_id':'exp-chat','turn_id':'turn'},
                          {'sender':'assistant','text':'answer'},{'sender':'done','text':'done'},
                          {'sender':'log','text':'after done'}]:
                seen.append(event['sender'])
                yield json.dumps(event)
    def post(url,**kwargs):
        assert url.endswith('/api/experiments/runs/run/chat' if experimental else '/api/chat/')
        if experimental:
            assert kwargs['json']['task_id']=='q'
            assert 'use_memory' not in kwargs['json']
        return Response()
    monkeypatch.setattr(module.requests,'post',post)
    client=PneumaClient(log_path=tmp_path/'missing.log')
    monkeypatch.setattr(client,'_headers',lambda:{})
    result=client.chat('environment','question',experiment_run_id='run' if experimental else None,task_id='q' if experimental else None)
    assert seen[-1]=='log'
    assert result['experiment_turn_id']==('turn' if experimental else None)
    assert result['conversation_turn_id']=='turn'
    assert result['chat_id']=='exp-chat'
    assert result['usage']['available'] is False
