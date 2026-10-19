"""Opt-in experiment audit API. Ordinary chat and Schema Memory remain separate."""
import asyncio
import anyio
import json
import hashlib
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field
from psycopg.types.json import Jsonb

from backend.experiment_trace import clean, trace_context
from backend.schema_memory import connect
from backend.schema_lifecycle import policy
from pneuma_seeker.routers.auth import get_current_user
from pneuma_seeker.routers.chat import require_dataset_access
from pneuma_seeker.services.db.users.models import UserRecord
from pneuma_seeker.shared.config import Config

router = APIRouter(prefix="/experiments", tags=["Experiment audit"])


class RunInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    condition: Literal["no_memory", "knowledge_store", "schema_memory", "both"]
    domain: str = Field(min_length=1, max_length=100)
    max_turns: int = Field(default=15, ge=1, le=100)
    settings: dict[str, Any] = Field(default_factory=dict)


class TurnInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=20000)
    chat_id: str | None = Field(default=None, max_length=200)
    task_id: str = Field(min_length=1, max_length=200)
    plan_mode: Literal[False] = False


class EvaluationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    correct: bool | None = None
    converged: bool | None = None
    misuse: Literal["not_assessed", "none", "irrelevant_retrieval", "scope_violation", "uncertain"] = "not_assessed"
    evaluator: str = Field(min_length=1, max_length=200)
    evaluator_version: str = Field(min_length=1, max_length=200)
    rationale: str = Field(min_length=1, max_length=20000)
    evidence: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, Any] = Field(default_factory=dict)


def init_db():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS experiment_runs (
            run_id UUID PRIMARY KEY, user_id VARCHAR NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
            condition TEXT NOT NULL CHECK(condition IN ('no_memory','knowledge_store','schema_memory','both')),
            domain TEXT NOT NULL, max_turns INTEGER NOT NULL CHECK(max_turns BETWEEN 1 AND 100),
            settings JSONB NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            UNIQUE(run_id,user_id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS experiment_turns (
            turn_id UUID PRIMARY KEY, run_id UUID NOT NULL, user_id VARCHAR NOT NULL,
            session_id TEXT NOT NULL, task_id TEXT NOT NULL, turn_number INTEGER NOT NULL,
            question TEXT NOT NULL, response TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'running' CHECK(status IN ('running','completed','failed','interrupted')),
            events JSONB NOT NULL DEFAULT '[]', memory_snapshot JSONB NOT NULL DEFAULT '{}',
            execution_evidence JSONB NOT NULL DEFAULT '{}', error TEXT,
            started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(), ended_at TIMESTAMPTZ,
            FOREIGN KEY(run_id,user_id) REFERENCES experiment_runs(run_id,user_id) ON DELETE CASCADE,
            UNIQUE(run_id,session_id,turn_number), UNIQUE(turn_id,user_id))""")
        conn.execute("""CREATE UNIQUE INDEX IF NOT EXISTS experiment_one_running_turn
            ON experiment_turns(user_id,session_id) WHERE status='running'""")
        conn.execute("""CREATE TABLE IF NOT EXISTS experiment_evaluations (
            evaluation_id UUID PRIMARY KEY, turn_id UUID NOT NULL, user_id VARCHAR NOT NULL,
            correct BOOLEAN, converged BOOLEAN, misuse TEXT NOT NULL
                CHECK(misuse IN ('not_assessed','none','irrelevant_retrieval','scope_violation','uncertain')),
            evaluator TEXT NOT NULL, evaluator_version TEXT NOT NULL,
            rationale TEXT NOT NULL, evidence JSONB NOT NULL, metrics JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            FOREIGN KEY(turn_id,user_id) REFERENCES experiment_turns(turn_id,user_id) ON DELETE CASCADE)""")
        conn.execute("CREATE INDEX IF NOT EXISTS experiment_turns_run ON experiment_turns(run_id,started_at)")


def owned_run(conn, run_id, user_id):
    row = conn.execute("SELECT * FROM experiment_runs WHERE run_id=%s AND user_id=%s", (run_id, user_id)).fetchone()
    if not row:
        raise HTTPException(404, "Experiment run not found")
    return row


@router.post("/runs", status_code=201)
def create_run(body: RunInput, user: UserRecord = Depends(get_current_user)):
    require_dataset_access(body.domain, user)
    config = Config()
    if body.condition in ("knowledge_store", "both") and not config.ENABLE_MEMORY_LAYER:
        raise HTTPException(409, "Knowledge Store is disabled; enable it before creating this condition")
    run_id = uuid4()
    source_files = [Path(__file__).with_name(name) for name in (
        "experiment_logging.py", "experiment_trace.py", "schema_chat.py", "schema_lifecycle.py", "grounded_response.py")]
    source_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in source_files}
    settings = {"requested": body.settings, "source_hashes": source_hashes, "server": {
        "model": config.LLM_PATH, "knowledge_store_available": config.ENABLE_MEMORY_LAYER,
        "knowledge_auto_extraction": config.ENABLE_MEMORY_AUTO_EXTRACTION,
        "schema_retrieval": "postgres_english_or_keywords_with_recent_fallback", "schema_top_k": 3,
        "schema_script_character_limit": 12000, "numeric_guard": True,
        "max_conductor_steps": config.MAX_CONDUCTOR_STEPS,
        "lifecycle_policy": policy(),
        "knowledge_top_k": config.MEMORY_RETRIEVAL_TOP_K,
        "evidence_preview_rows": 20, "implementation": "experiment-audit-v1"}}
    with connect() as conn:
        conn.execute("""INSERT INTO experiment_runs(run_id,user_id,condition,domain,max_turns,settings)
            VALUES (%s,%s,%s,%s,%s,%s)""", (run_id, user.user_id, body.condition, body.domain, body.max_turns, Jsonb(clean(settings))))
    return {"run_id": str(run_id), "condition": body.condition}


@router.get("/runs/{run_id}")
def get_run(run_id: UUID, user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        run = owned_run(conn, run_id, user.user_id)
        turns = conn.execute("""SELECT turn_id,session_id,task_id,turn_number,status,started_at,ended_at
            FROM experiment_turns WHERE run_id=%s AND user_id=%s ORDER BY started_at,turn_id""", (run_id,user.user_id)).fetchall()
    return {"run": run, "turns": turns}


@router.get("/turns/{turn_id}")
def get_turn(turn_id: UUID, user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        row = conn.execute("SELECT * FROM experiment_turns WHERE turn_id=%s AND user_id=%s", (turn_id,user.user_id)).fetchone()
        if not row:
            raise HTTPException(404, "Experiment turn not found")
        evaluations = conn.execute("SELECT * FROM experiment_evaluations WHERE turn_id=%s AND user_id=%s ORDER BY created_at", (turn_id,user.user_id)).fetchall()
    return {"turn": row, "evaluations": evaluations}


@router.post("/turns/{turn_id}/evaluations", status_code=201)
def evaluate(turn_id: UUID, body: EvaluationInput, user: UserRecord = Depends(get_current_user)):
    evaluation_id = uuid4()
    with connect() as conn:
        turn = conn.execute("SELECT status FROM experiment_turns WHERE turn_id=%s AND user_id=%s", (turn_id,user.user_id)).fetchone()
        if not turn:
            raise HTTPException(404, "Experiment turn not found")
        if turn['status'] == 'running':
            raise HTTPException(409, "Wait for the turn to finish before evaluating")
        conn.execute("""INSERT INTO experiment_evaluations
            (evaluation_id,turn_id,user_id,correct,converged,misuse,evaluator,evaluator_version,rationale,evidence,metrics)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", (evaluation_id,turn_id,user.user_id,body.correct,body.converged,
            body.misuse,body.evaluator,body.evaluator_version,clean(body.rationale),Jsonb(clean(body.evidence)),Jsonb(clean(body.metrics))))
    return {"evaluation_id": str(evaluation_id)}


def start_turn(run_id, user_id, body):
    with connect() as conn:
        run = owned_run(conn, run_id, user_id)
        # Experimental chats have isolated namespaces: no UI-history contamination.
        prefix = 'exp-' + str(run_id) + '-'
        session_id = body.chat_id or prefix + uuid4().hex[:12]
        if not session_id.startswith(prefix):
            raise HTTPException(400, "Reuse only the experiment chat_id returned by this run")
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (user_id + ':' + session_id,))
        previous = conn.execute("SELECT turn_number,status,task_id FROM experiment_turns WHERE run_id=%s AND session_id=%s ORDER BY turn_number DESC LIMIT 1", (run_id,session_id)).fetchone()
        if previous and previous['status'] in ('running', 'interrupted'):
            raise HTTPException(409, "This session is running or interrupted; use a fresh experimental chat to avoid background-work contamination")
        if previous and previous['task_id'] != body.task_id:
            raise HTTPException(409, "A chat session cannot switch tasks")
        number = previous['turn_number'] + 1 if previous else 1
        if number > run['max_turns']:
            raise HTTPException(409, "Maximum turn count reached")
        turn_id = uuid4()
        conn.execute("""INSERT INTO experiment_turns(turn_id,run_id,user_id,session_id,task_id,turn_number,question)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""", (turn_id,run_id,user_id,session_id,body.task_id,number,clean(body.message)))
    return run,turn_id,session_id,number


def checkpoint(turn_id, user_id, event):
    with connect() as conn:
        conn.execute("UPDATE experiment_turns SET events=events || %s::jsonb WHERE turn_id=%s AND user_id=%s", (Jsonb([clean(event)]),turn_id,user_id))


def finish(turn_id, user_id, status, answer, trace, error):
    with connect() as conn:
        conn.execute("""UPDATE experiment_turns SET status=%s,response=%s,memory_snapshot=%s,
            execution_evidence=%s,error=%s,ended_at=NOW() WHERE turn_id=%s AND user_id=%s""",
            (status,clean(answer),Jsonb(clean({k:v for k,v in trace.items() if k in ('schema_memories','intended_schema_context','schema_context','knowledge_memories','knowledge_context')})),
             Jsonb(clean({k:v for k,v in trace.items() if k not in ('schema_memories','intended_schema_context','schema_context','knowledge_memories','knowledge_context')})),
             clean(error),turn_id,user_id))


async def final_state(user, session_id):
    from pneuma_seeker.routers.chat import get_state, get_provenance_nodes
    state = json.loads((await get_state(session_id, user)).body)
    lineage = json.loads((await get_provenance_nodes(session_id, user)).body)
    return {"final_state": state, "provenance": lineage,
            "state_scope": "end_of_turn_session_snapshot; executions are the per-turn evidence"}


@router.post("/runs/{run_id}/chat")
async def chat(run_id: UUID, body: TurnInput, request: Request, user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        run = owned_run(conn, run_id, user.user_id)
    require_dataset_access(run['domain'], user)
    if run['condition'] in ('knowledge_store','both') and not Config().ENABLE_MEMORY_LAYER:
        raise HTTPException(409, "Knowledge Store was disabled after run creation")
    run,turn_id,session_id,number = start_turn(run_id,user.user_id,body)
    trace = {"schema_memories": [], "intended_schema_context": "", "schema_context": "", "knowledge_memories": [], "executions": [], "planning_transcripts": []}
    payload = {"message": body.message, "chat_id": session_id, "dataset_name": run['domain'],
               "use_memory": run['condition'] in ('knowledge_store','both'),
               "use_schema_memory": run['condition'] in ('schema_memory','both'), "plan_mode": body.plan_mode}
    async def receive():
        return {"type": "http.request", "body": json.dumps(payload).encode(), "more_body": False}
    forwarded = Request(request.scope, receive)
    token = trace_context.set(trace)
    try:
        from backend.schema_chat import chat as schema_chat
        response = await schema_chat(forwarded, user)
        # Persist the memory snapshot before a single model call or streamed byte.
        finish_snapshot = {k:trace[k] for k in ('schema_memories','intended_schema_context','schema_context')}
        with connect() as conn:
            conn.execute("UPDATE experiment_turns SET memory_snapshot=%s WHERE turn_id=%s AND user_id=%s", (Jsonb(clean(finish_snapshot)),turn_id,user.user_id))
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
            yield json.dumps({"sender":"experiment","run_id":str(run_id),"turn_id":str(turn_id),"chat_id":session_id,"turn_number":number})+'\n'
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
                    if event.get('sender') == 'assistant':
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
    response.headers['X-Experiment-Turn-ID']=str(turn_id)
    return response


@router.get('/runs/{run_id}/export')
def export_run(run_id: UUID, user: UserRecord = Depends(get_current_user)):
    from starlette.responses import StreamingResponse
    with connect() as conn:
        run = owned_run(conn,run_id,user.user_id)
    def records():
        yield json.dumps(jsonable_encoder({'type':'run','data':run}),ensure_ascii=False)+'\n'
        with connect() as conn:
            with conn.cursor(name='experiment_export') as cursor:
                cursor.execute('SELECT * FROM experiment_turns WHERE run_id=%s AND user_id=%s ORDER BY started_at,turn_id',(run_id,user.user_id))
                for turn in cursor:
                    yield json.dumps(jsonable_encoder({'type':'turn','data':turn}),ensure_ascii=False)+'\n'
            with conn.cursor(name='evaluation_export') as cursor:
                cursor.execute('''SELECT e.* FROM experiment_evaluations e JOIN experiment_turns t ON e.turn_id=t.turn_id
                    WHERE t.run_id=%s AND e.user_id=%s ORDER BY e.created_at,e.evaluation_id''',(run_id,user.user_id))
                for evaluation in cursor:
                    yield json.dumps(jsonable_encoder({'type':'evaluation','data':evaluation}),ensure_ascii=False)+'\n'
    return StreamingResponse(records(),media_type='application/x-ndjson')
