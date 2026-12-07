"""Always-on, user-scoped conversation evidence; independent of memory storage."""
import asyncio
import anyio
import json
from functools import wraps
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from backend.database import connect
from backend.experiment_trace import clean, trace_context
from pneuma_seeker.routers.auth import get_current_user
from pneuma_seeker.services.db.users.models import UserRecord
from pneuma_seeker.shared.config import Config
from psycopg.types.json import Jsonb

router = APIRouter(prefix="/conversation-logs", tags=["Conversation logs"])


def init_conversations(conn):
    # Rename in place: existing turn IDs, rows, and evaluation FKs are preserved.
    conn.execute("""DO $$ BEGIN
        IF to_regclass('conversation_turns') IS NULL AND to_regclass('experiment_turns') IS NOT NULL THEN
            ALTER TABLE experiment_turns RENAME TO conversation_turns;
        END IF;
    END $$""")
    conn.execute("""CREATE TABLE IF NOT EXISTS conversation_turns (
        turn_id UUID PRIMARY KEY, run_id UUID, user_id VARCHAR NOT NULL,
        session_id TEXT NOT NULL, task_id TEXT, turn_number INTEGER NOT NULL,
        question TEXT NOT NULL, response TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'running' CHECK(status IN ('running','completed','failed','interrupted')),
        events JSONB NOT NULL DEFAULT '[]', memory_snapshot JSONB NOT NULL DEFAULT '{}',
        execution_evidence JSONB NOT NULL DEFAULT '{}', error TEXT,
        started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), ended_at TIMESTAMPTZ,
        FOREIGN KEY(run_id,user_id) REFERENCES experiment_runs(run_id,user_id) ON DELETE CASCADE,
        UNIQUE(turn_id,user_id))""")
    conn.execute("""ALTER TABLE conversation_turns
        ALTER COLUMN run_id DROP NOT NULL, ALTER COLUMN task_id DROP NOT NULL,
        ADD COLUMN IF NOT EXISTS request_settings JSONB NOT NULL DEFAULT '{}'""")
    conn.execute("""DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='conversation_turns_user_fk'
            AND conrelid='conversation_turns'::regclass) THEN
            ALTER TABLE conversation_turns ADD CONSTRAINT conversation_turns_user_fk
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE;
        END IF;
    END $$""")
    conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS conversation_one_running_turn
        ON conversation_turns(user_id,session_id) WHERE status='running'""")
    conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS conversation_session_number
        ON conversation_turns(user_id,session_id,turn_number)""")
    conn.execute("CREATE INDEX IF NOT EXISTS conversation_owner_time ON conversation_turns(user_id,started_at DESC)")


def checkpoint(turn_id, user_id, event):
    with connect() as conn:
        conn.execute("UPDATE conversation_turns SET events=events || %s::jsonb WHERE turn_id=%s AND user_id=%s", (Jsonb([clean(event)]),turn_id,user_id))


def finish(turn_id, user_id, status, answer, trace, error):
    with connect() as conn:
        conn.execute("""UPDATE conversation_turns SET status=%s,response=%s,memory_snapshot=%s,
            execution_evidence=%s,error=%s,ended_at=NOW() WHERE turn_id=%s AND user_id=%s""",
            (status,clean(answer),Jsonb(clean({k:v for k,v in trace.items() if k in ('schema_memories','intended_schema_context','schema_context','knowledge_memories','knowledge_context')})),
             Jsonb(clean({k:v for k,v in trace.items() if k not in ('schema_memories','intended_schema_context','schema_context','knowledge_memories','knowledge_context')})),
             clean(error),turn_id,user_id))


async def final_state(user, session_id):
    from pneuma_seeker.routers.chat import get_state, get_provenance_nodes
    result = {"state_scope":"end_of_turn_session_snapshot; executions are the per-turn evidence"}
    for key, fetch in (("final_state",get_state),("provenance",get_provenance_nodes)):
        try:
            result[key] = json.loads((await fetch(session_id,user)).body)
        except Exception as exc:
            result.setdefault("evidence_errors",{})[key] = clean(f"{type(exc).__name__}: {exc}")
    return result


async def capture_response(request, user, handler, turn_id, session_id, metadata):
    trace = {"schema_memories": [], "intended_schema_context": "", "schema_context": "",
             "knowledge_memories": [], "executions": [], "planning_transcripts": []}
    token = trace_context.set(trace)
    try:
        response = await handler(request, user)
        # Persist the memory snapshot before a single model call or streamed byte.
        finish_snapshot = {k:trace[k] for k in ('schema_memories','intended_schema_context','schema_context')}
        with connect() as conn:
            conn.execute("UPDATE conversation_turns SET memory_snapshot=%s WHERE turn_id=%s AND user_id=%s", (Jsonb(clean(finish_snapshot)),turn_id,user.user_id))
    except BaseException as exc:
        finish(turn_id,user.user_id,'failed','',trace,f'{type(exc).__name__}: {exc}')
        raise
    finally:
        trace_context.reset(token)
    source = response.body_iterator

    async def stream():
        context_token = trace_context.set(trace)
        answer, buffer, error, status = '', '', None, 'interrupted'
        try:
            yield json.dumps(metadata)+'\n'
            async for chunk in source:
                buffer += chunk.decode() if isinstance(chunk,bytes) else chunk
                while '\n' in buffer:
                    line,buffer = buffer.split('\n',1)
                    if not line.strip():
                        continue
                    try:
                        event=json.loads(line)
                    except ValueError:
                        event={"sender":"unparsed","text":line}
                    checkpoint(turn_id,user.user_id,event)
                    if event.get('sender') in ('assistant','plan'):
                        trace['response_kind'] = event['sender']
                        answer = event.get('text','')
                    if event.get('sender') == 'error':
                        error = event.get('text','Upstream error event')
                    if event.get('sender') == 'log' and any(w in event.get('text','').lower() for w in ('credit_balance_exhausted','insufficient_quota','planning failed')):
                        error = event.get('text')
                yield chunk
            if buffer.strip():
                checkpoint(turn_id,user.user_id,{"sender":"unparsed","text":buffer})
            status = 'completed' if answer.strip() and error is None else 'failed'
            if not answer.strip() and error is None:
                error='Stream ended without an assistant answer'
            trace.update(await final_state(user,session_id))
        except asyncio.CancelledError:
            error='Client disconnected; upstream background execution may still continue. Final state was not certified.'
            raise
        except Exception as exc:
            status='failed'; error=f'{type(exc).__name__}: {exc}'
            raise
        finally:
            try:
                close = getattr(source, 'aclose', None)
                if close is not None:
                    with anyio.CancelScope(shield=True):
                        await close()
            finally:
                trace_context.reset(context_token)
                if status == 'interrupted' and error is None:
                    error = 'Stream closed before completion; final execution state was not certified.'
                # Process death leaves a durable running row and checkpoints,
                # never a fabricated success. Disconnect cleanup also commits.
                finish(turn_id,user.user_id,status,answer,trace,error)
    response.body_iterator=stream()
    response.headers['X-Conversation-Turn-ID']=str(turn_id)
    if metadata['sender'] == 'experiment':
        response.headers['X-Experiment-Turn-ID']=str(turn_id)
    return response


def start_interactive(user_id, payload, path):
    session_id = payload.get('chat_id', 'default_chat')
    if not isinstance(session_id, str) or not session_id or len(session_id) > 200:
        raise HTTPException(400, 'A valid chat_id is required')
    if session_id.startswith('exp-'):
        raise HTTPException(409, 'Experimental sessions must use the experiment endpoint')
    config = Config()
    settings = {"kind":"interactive", "audit_version":"conversation-audit-v2", "endpoint":path, "model":config.LLM_PATH,
        "domain":payload.get('dataset_name'), "plan_mode":bool(payload.get('plan_mode',False)),
        "knowledge_requested":bool(payload.get('use_memory',True)),
        "knowledge_effective":bool(payload.get('use_memory',True)) and config.ENABLE_MEMORY_LAYER,
        "schema_effective":path == '/api/schema-memory/chat' and payload.get('use_schema_memory') is True}
    question=payload.get('message') or payload.get('user_message') or payload.get('content') or ''
    with connect() as conn:
        conn.execute('SELECT pg_advisory_xact_lock(hashtextextended(%s,0))',(user_id+':'+session_id,))
        previous=conn.execute('SELECT turn_number,status FROM conversation_turns WHERE user_id=%s AND session_id=%s ORDER BY turn_number DESC LIMIT 1',(user_id,session_id)).fetchone()
        if previous and previous['status'] in ('running','interrupted'):
            raise HTTPException(409,'This chat is running or interrupted; start a fresh chat before retrying')
        number=previous['turn_number']+1 if previous else 1
        turn_id=uuid4()
        conn.execute("""INSERT INTO conversation_turns(turn_id,user_id,session_id,turn_number,question,request_settings)
            VALUES (%s,%s,%s,%s,%s,%s)""",(turn_id,user_id,session_id,number,clean(question),Jsonb(clean(settings))))
    return turn_id,session_id,number


def install_chat_logging(app):
    # Wrap resolved route handlers after dependency injection. Both existing URLs
    # keep their request/response contracts; experiment chat logs itself once.
    for route in app.routes:
        if getattr(route,'path',None) not in ('/api/chat/','/api/schema-memory/chat') or 'POST' not in (getattr(route,'methods',None) or ()):
            continue
        original=route.dependant.call
        if getattr(original,'_conversation_logged',False):
            continue
        def wrap(handler, path):
            @wraps(handler)
            async def logged(**kwargs):
                request=kwargs['request']
                user=kwargs.get('user') or kwargs.get('current_user')
                payload=await request.json()
                turn_id,session_id,number=start_interactive(user.user_id,payload,path)
                async def call(original_request, original_user):
                    return await handler(**kwargs)
                return await capture_response(request,user,call,turn_id,session_id,
                    {"sender":"conversation_log","turn_id":str(turn_id),"chat_id":session_id,"turn_number":number})
            logged._conversation_logged=True
            return logged
        route.dependant.call=wrap(original,route.path)


@router.get('/turns')
def list_turns(session_id: str | None = None, limit: int = Query(50,ge=1,le=200),
               offset: int = Query(0,ge=0), user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        rows=conn.execute("""SELECT turn_id,run_id,session_id,turn_number,question,status,request_settings,started_at,ended_at
            FROM conversation_turns WHERE user_id=%s AND (%s::text IS NULL OR session_id=%s)
            ORDER BY started_at DESC,turn_id LIMIT %s OFFSET %s""",(user.user_id,session_id,session_id,limit,offset)).fetchall()
    return {"items":rows}


@router.get('/turns/{turn_id}')
def read_turn(turn_id: UUID, user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        row=conn.execute('SELECT * FROM conversation_turns WHERE turn_id=%s AND user_id=%s',(turn_id,user.user_id)).fetchone()
    if not row:
        raise HTTPException(404,'Conversation turn not found')
    return row


@router.get('/export')
def export_conversations(session_id: str | None = None, user: UserRecord = Depends(get_current_user)):
    from fastapi.encoders import jsonable_encoder
    from starlette.responses import StreamingResponse
    def records():
        with connect() as conn:
            with conn.cursor(name='conversation_export') as cursor:
                cursor.execute('''SELECT * FROM conversation_turns WHERE user_id=%s
                    AND (%s::text IS NULL OR session_id=%s) ORDER BY started_at,turn_id''',
                    (user.user_id,session_id,session_id))
                for row in cursor:
                    yield json.dumps(jsonable_encoder({'type':'turn','data':row}),ensure_ascii=False)+'\n'
    return StreamingResponse(records(),media_type='application/x-ndjson')
