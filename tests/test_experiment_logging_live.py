"""Opt-in DB/API audit tests; model calls are mocked and only temporary records removed."""
import json
import logging
import os
from uuid import UUID, uuid4

import pytest

if os.getenv('RUN_NEON_TESTS') != '1':
    pytest.skip('Set RUN_NEON_TESTS=1 to exercise the configured database',allow_module_level=True)
logging.disable(logging.CRITICAL)

from fastapi.testclient import TestClient
from starlette.responses import StreamingResponse
from backend.app import app
from backend import schema_chat
from backend import experiment_logging as audit
from backend.experiment_trace import record_memories, trace_context
from backend.schema_memory import connect
from pneuma_seeker.routers.auth import get_current_user
from pneuma_seeker.services.db.users.models import UserRecord


@pytest.fixture
def client(monkeypatch):
    ids=[f'audit-test-{uuid4().hex}',f'audit-test-{uuid4().hex}']
    from pneuma_seeker.routers.auth import user_db
    users=[]
    for uid in ids:
        # Reuse the upstream registration path, with randomized credentials.
        import secrets
        user=user_db.create_user(email=uid+'@example.com',password=secrets.token_urlsafe(24))
        users.append(user)
    current=[users[0]]
    app.dependency_overrides[get_current_user]=lambda:current[0]
    monkeypatch.setattr(audit,'require_dataset_access',lambda *args:None)
    async def state(*args):
        return {'final_state':{'state':{'is_S_executed':False}},'state_scope':'test'}
    monkeypatch.setattr(audit,'final_state',state)
    try:
        with TestClient(app) as c:
            yield c,current,users
    finally:
        app.dependency_overrides.pop(get_current_user,None)
        with connect() as conn:
            for user in users:
                conn.execute('DELETE FROM experiment_runs WHERE user_id=%s',(user.user_id,))
                conn.execute('DELETE FROM users WHERE user_id=%s',(user.user_id,))


def fake_chat(monkeypatch, *, no_answer=False, crash=False):
    async def upstream(request,user):
        body=await request.json()
        entries=[]
        if body['use_schema_memory']:
            entries=[dict(memory_id=uuid4(),session_id='old-chat',question='beach',intent_summary='Marine only',
                          target_schema={'T':{}},script='SELECT 1',user_definitions={})]
        record_memories(entries, 'Marine only' if entries else '')
        async def events():
            yield json.dumps({'sender':'log','text':'starting'})+'\n'
            trace=trace_context.get()
            trace['executions'].append({'status':'succeeded','input':{'query':'SELECT 1'},'result':{'preview':[{'n':1}]}})
            if crash:
                raise RuntimeError('simulated stream failure')
            if not no_answer:
                yield json.dumps({'sender':'assistant','text':'1'})+'\n'
        return StreamingResponse(events(),media_type='application/x-ndjson')
    monkeypatch.setattr(schema_chat,'chat',upstream)


def test_on_off_snapshots_turn_limits_export_and_evaluation_isolation(client,monkeypatch):
    c,current,users=client
    fake_chat(monkeypatch)
    for condition in ('no_memory','schema_memory'):
        r=c.post('/api/experiments/runs',json={'condition':condition,'domain':'environment','max_turns':2})
        assert r.status_code==201,r.text
        run=r.json()['run_id']
        response=c.post(f'/api/experiments/runs/{run}/chat',json={'message':'same scope','task_id':'q1'})
        assert response.status_code==200,response.text
        meta=json.loads(response.text.splitlines()[0]);turn=meta['turn_id'];chat=meta['chat_id']
        record=c.get(f'/api/experiments/turns/{turn}').json()['turn']
        assert record['status']=='completed'
        assert record['memory_snapshot']['schema_memories'] == [] if condition=='no_memory' else len(record['memory_snapshot']['schema_memories'])==1
        assert record['execution_evidence']['executions'][0]['result']['preview']==[{'n':1}]
        assert len(record['events'])==2
        assert c.post(f'/api/experiments/runs/{run}/chat',json={'message':'again','task_id':'q1','chat_id':chat}).status_code==200
        assert c.post(f'/api/experiments/runs/{run}/chat',json={'message':'again','task_id':'q1','chat_id':chat}).status_code==409
        ev={'correct':True,'converged':True,'misuse':'uncertain','evaluator':'human','evaluator_version':'v1','rationale':'needs a comparison','evidence':{'turn_id':turn}}
        for _ in range(2):
            assert c.post(f'/api/experiments/turns/{turn}/evaluations',json=ev).status_code==201
        export=c.get(f'/api/experiments/runs/{run}/export')
        rows=[json.loads(line) for line in export.text.splitlines()]
        assert [row['type'] for row in rows].count('evaluation')==2
        current[0]=users[1]
        assert c.get(f'/api/experiments/runs/{run}').status_code==404
        assert c.get(f'/api/experiments/turns/{turn}').status_code==404
        assert c.post(f'/api/experiments/turns/{turn}/evaluations',json=ev).status_code==404
        assert c.get(f'/api/experiments/runs/{run}/export').status_code==404
        current[0]=users[0]


@pytest.mark.parametrize('crash',[False,True])
def test_empty_or_crashed_stream_is_preserved_as_failure(client,monkeypatch,crash):
    c,_,_=client
    fake_chat(monkeypatch,no_answer=True,crash=crash)
    run=c.post('/api/experiments/runs',json={'condition':'no_memory','domain':'environment'}).json()['run_id']
    try:
        c.post(f'/api/experiments/runs/{run}/chat',json={'message':'question','task_id':'q'})
    except RuntimeError:
        pass
    turn=c.get(f'/api/experiments/runs/{run}').json()['turns'][0]
    assert turn['status']=='failed'
    record=c.get(f'/api/experiments/turns/{turn["turn_id"]}').json()['turn']
    assert record['events'][0]['text']=='starting'
    assert record['error']


def test_validation_and_running_session_lock(client,monkeypatch):
    c,_,users=client
    run=c.post('/api/experiments/runs',json={'condition':'no_memory','domain':'environment','max_turns':15}).json()['run_id']
    assert c.post(f'/api/experiments/runs/{run}/chat',json={'message':'x','task_id':'q','chat_id':'ordinary-ui-chat'}).status_code==400
    assert c.post(f'/api/experiments/runs/{run}/chat',json={'message':'x','task_id':'q','plan_mode':True}).status_code==422
    _,turn,session,_=audit.start_turn(UUID(run),users[0].user_id,audit.TurnInput(message='x',task_id='q'))
    assert c.post(f'/api/experiments/runs/{run}/chat',json={'message':'x','task_id':'q','chat_id':session}).status_code==409
    assert c.post(f'/api/experiments/turns/{turn}/evaluations',json={'evaluator':'human','evaluator_version':'v1','rationale':'too early'}).status_code==409


def test_disconnect_keeps_turn_and_snapshot(client,monkeypatch):
    import anyio
    from starlette.requests import Request
    c,_,users=client
    fake_chat(monkeypatch)
    run=c.post('/api/experiments/runs',json={'condition':'schema_memory','domain':'environment'}).json()['run_id']
    async def interrupted():
        response=await audit.chat(UUID(run),audit.TurnInput(message='same scope',task_id='q'),
                                  Request({'type':'http','method':'POST','path':'/','headers':[]}),users[0])
        await anext(response.body_iterator)  # Only audit metadata, before model execution.
        await response.body_iterator.aclose()
    anyio.run(interrupted)
    turn=c.get(f'/api/experiments/runs/{run}').json()['turns'][0]
    assert turn['status']=='interrupted'
    record=c.get(f'/api/experiments/turns/{turn["turn_id"]}').json()['turn']
    assert len(record['memory_snapshot']['schema_memories'])==1
    assert record['execution_evidence']['executions']==[]


def test_pre_stream_failure_keeps_question(client,monkeypatch):
    c,_,_=client
    async def fail(*args):
        raise RuntimeError('retrieval unavailable')
    monkeypatch.setattr(schema_chat,'chat',fail)
    run=c.post('/api/experiments/runs',json={'condition':'no_memory','domain':'environment'}).json()['run_id']
    with pytest.raises(RuntimeError):
        c.post(f'/api/experiments/runs/{run}/chat',json={'message':'question preserved','task_id':'q'})
    turn=c.get(f'/api/experiments/runs/{run}').json()['turns'][0]
    record=c.get(f'/api/experiments/turns/{turn["turn_id"]}').json()['turn']
    assert record['question']=='question preserved'
    assert record['status']=='failed'
    assert 'retrieval unavailable' in record['error']


def test_real_execution_and_knowledge_hooks_capture_worker_evidence():
    import anyio
    import pandas as pd
    from types import SimpleNamespace
    from backend.experiment_trace import trace_context
    from pneuma_seeker.services.core.action_set.impl.query_executor import QueryExecutor
    from pneuma_seeker.services.core.conductor.prompt_factory import ConductorPromptFactory
    action=object.__new__(QueryExecutor)
    action.user_id='test';action.chat_id='test'
    action.config=SimpleNamespace(MAX_RESULT_PREVIEW_ROWS=20)
    action.db_api=SimpleNamespace(execute_query=lambda *args:pd.DataFrame({'n':[1]}))
    async def run():
        trace={'executions':[]}
        token=trace_context.set(trace)
        try:
            await anyio.to_thread.run_sync(lambda:action.execute({'query':'SELECT 1','result_table_id':'r'}))
            with pytest.raises(ValueError):
                action.execute({'query':None,'result_table_id':'r'})
            prompt=object.__new__(ConductorPromptFactory).get_memory_context_prompt([{'content':'Marine only'}])
            assert trace['knowledge_context']==prompt
            assert trace['knowledge_memories']==[{'content':'Marine only'}]
            assert trace['executions'][0]['status']=='succeeded'
            assert trace['executions'][0]['result']['preview']==[{'n':1}]
            assert trace['executions'][1]['status']=='failed'
        finally:
            trace_context.reset(token)
    anyio.run(run)
    assert trace_context.get() is None


def test_disabled_knowledge_condition_is_not_silently_downgraded(client,monkeypatch):
    from types import SimpleNamespace
    c,_,_=client
    monkeypatch.setattr(audit,'Config',lambda:SimpleNamespace(ENABLE_MEMORY_LAYER=False))
    assert c.post('/api/experiments/runs',json={'condition':'knowledge_store','domain':'environment'}).status_code==409
    assert c.post('/api/experiments/runs',json={'condition':'both','domain':'environment'}).status_code==409


def test_closing_nested_schema_stream_resets_both_contexts(client,monkeypatch):
    import anyio
    from starlette.requests import Request
    c,_,users=client
    monkeypatch.setattr(schema_chat,'require_dataset_access',lambda *args:None)
    monkeypatch.setattr(schema_chat,'record_retrieval',lambda *args:None)
    async def upstream(*args):
        async def events():
            yield '{"sender":"log","text":"starting"}\n'
        return StreamingResponse(events())
    monkeypatch.setattr(schema_chat,'upstream_chat',upstream)
    run=c.post('/api/experiments/runs',json={'condition':'no_memory','domain':'environment'}).json()['run_id']
    async def interrupted():
        response=await audit.chat(UUID(run),audit.TurnInput(message='question',task_id='q'),
                                  Request({'type':'http','method':'POST','path':'/','headers':[]}),users[0])
        await anext(response.body_iterator)  # Experiment metadata.
        await anext(response.body_iterator)  # Schema-memory event; nested context is active.
        await response.body_iterator.aclose()
        assert trace_context.get() is None
        assert schema_chat.memory_context.get()==[]
    anyio.run(interrupted)
