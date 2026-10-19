import json
from uuid import uuid4

import pandas as pd

from backend.experiment_trace import clean, frame_snapshot, record_memories, trace_context


def test_credentials_are_removed_recursively(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'private-example-key-abcdef')
    value = clean({'Authorization': 'Bearer abc', 'nested': ['private-example-key-abcdef',
                 'Bearer eyFake', 'postgresql://user:password@host/db'], 'value': 42})
    assert 'private-example' not in json.dumps(value)
    assert 'password@host' not in json.dumps(value)
    assert value['Authorization'] == '[REDACTED]'
    assert value['value'] == 42


def test_memory_snapshot_is_immutable_and_matches_script_limit():
    row = dict(memory_id=uuid4(), session_id='source', question='scope', intent_summary='Marine only',
               target_schema={'T': {'x':'int'}}, script='x'*13000, user_definitions={}, score=0.1)
    trace = {}
    token=trace_context.set(trace)
    try:
        record_memories([row], 'supplied scope')
        row['target_schema']['T']['x']='changed'
        assert trace['schema_memories'][0]['target_schema']['T']['x']=='int'
        assert len(trace['schema_memories'][0]['script'])==12000
        assert trace['schema_memories'][0]['fallback'] is False
        assert trace['intended_schema_context']=='supplied scope'
    finally:
        trace_context.reset(token)
    assert trace_context.get() is None


def test_preview_has_explicit_bounds():
    result = frame_snapshot(pd.DataFrame({'x':range(30)}))
    assert result['returned_rows']==30
    assert len(result['preview'])==20
    assert result['preview_truncated'] is True


def test_no_trace_does_not_capture_ordinary_chat():
    record_memories([], 'ordinary question')
    assert trace_context.get() is None


def test_database_metadata_is_json_serializable():
    from datetime import datetime, timezone
    from decimal import Decimal
    record = clean({'id':uuid4(),'time':datetime.now(timezone.utc),'score':Decimal('0.5')})
    json.dumps(record)


def test_anyio_worker_receives_request_local_trace():
    import anyio
    async def scenario():
        trace = {'executions':[]}
        token=trace_context.set(trace)
        try:
            await anyio.to_thread.run_sync(lambda: trace_context.get()['executions'].append('worker'))
            return trace
        finally:
            trace_context.reset(token)
    assert anyio.run(scenario)['executions']==['worker']
