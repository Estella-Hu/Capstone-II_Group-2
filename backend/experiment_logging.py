"""Experiment settings and evaluations layered over universal conversation logs."""
import json
import hashlib
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field
from psycopg.types.json import Jsonb

from backend.experiment_trace import clean
from backend.database import connect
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
        from backend.conversation_logging import init_conversations
        init_conversations(conn)
        conn.execute("""CREATE TABLE IF NOT EXISTS experiment_evaluations (
            evaluation_id UUID PRIMARY KEY, turn_id UUID NOT NULL, user_id VARCHAR NOT NULL,
            correct BOOLEAN, converged BOOLEAN, misuse TEXT NOT NULL
                CHECK(misuse IN ('not_assessed','none','irrelevant_retrieval','scope_violation','uncertain')),
            evaluator TEXT NOT NULL, evaluator_version TEXT NOT NULL,
            rationale TEXT NOT NULL, evidence JSONB NOT NULL, metrics JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            FOREIGN KEY(turn_id,user_id) REFERENCES conversation_turns(turn_id,user_id) ON DELETE CASCADE)""")
        conn.execute("CREATE INDEX IF NOT EXISTS conversation_turns_run ON conversation_turns(run_id,started_at)")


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
        "experiment_logging.py", "conversation_logging.py", "experiment_trace.py", "database.py", "schema_chat.py", "schema_lifecycle.py", "grounded_response.py")]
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
            FROM conversation_turns WHERE run_id=%s AND user_id=%s ORDER BY started_at,turn_id""", (run_id,user.user_id)).fetchall()
    return {"run": run, "turns": turns}


@router.get("/turns/{turn_id}")
def get_turn(turn_id: UUID, user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        row = conn.execute("SELECT * FROM conversation_turns WHERE turn_id=%s AND user_id=%s", (turn_id,user.user_id)).fetchone()
        if not row:
            raise HTTPException(404, "Experiment turn not found")
        evaluations = conn.execute("SELECT * FROM experiment_evaluations WHERE turn_id=%s AND user_id=%s ORDER BY created_at", (turn_id,user.user_id)).fetchall()
    return {"turn": row, "evaluations": evaluations}


@router.post("/turns/{turn_id}/evaluations", status_code=201)
def evaluate(turn_id: UUID, body: EvaluationInput, user: UserRecord = Depends(get_current_user)):
    evaluation_id = uuid4()
    with connect() as conn:
        turn = conn.execute("SELECT status FROM conversation_turns WHERE turn_id=%s AND user_id=%s", (turn_id,user.user_id)).fetchone()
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
        previous = conn.execute("SELECT turn_number,status,task_id FROM conversation_turns WHERE run_id=%s AND session_id=%s ORDER BY turn_number DESC LIMIT 1", (run_id,session_id)).fetchone()
        if previous and previous['status'] in ('running', 'interrupted'):
            raise HTTPException(409, "This session is running or interrupted; use a fresh experimental chat to avoid background-work contamination")
        if previous and previous['task_id'] != body.task_id:
            raise HTTPException(409, "A chat session cannot switch tasks")
        number = previous['turn_number'] + 1 if previous else 1
        if number > run['max_turns']:
            raise HTTPException(409, "Maximum turn count reached")
        turn_id = uuid4()
        conn.execute("""INSERT INTO conversation_turns(turn_id,run_id,user_id,session_id,task_id,turn_number,question)
            VALUES (%s,%s,%s,%s,%s,%s,%s)""", (turn_id,run_id,user_id,session_id,body.task_id,number,clean(body.message)))
    return run,turn_id,session_id,number


@router.post("/runs/{run_id}/chat")
async def chat(run_id: UUID, body: TurnInput, request: Request, user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        run = owned_run(conn, run_id, user.user_id)
    require_dataset_access(run['domain'], user)
    if run['condition'] in ('knowledge_store','both') and not Config().ENABLE_MEMORY_LAYER:
        raise HTTPException(409, "Knowledge Store was disabled after run creation")
    run,turn_id,session_id,number = start_turn(run_id,user.user_id,body)
    payload = {"message": body.message, "chat_id": session_id, "dataset_name": run['domain'],
               "use_memory": run['condition'] in ('knowledge_store','both'),
               "use_schema_memory": run['condition'] in ('schema_memory','both'), "plan_mode": body.plan_mode}
    async def receive():
        return {"type": "http.request", "body": json.dumps(payload).encode(), "more_body": False}
    forwarded = Request(request.scope, receive)
    from backend.schema_chat import chat as schema_chat
    from backend.conversation_logging import capture_response
    return await capture_response(forwarded, user, schema_chat, turn_id, session_id,
        {"sender":"experiment", "run_id":str(run_id), "turn_id":str(turn_id),
         "chat_id":session_id, "turn_number":number})


@router.get('/runs/{run_id}/export')
def export_run(run_id: UUID, user: UserRecord = Depends(get_current_user)):
    from starlette.responses import StreamingResponse
    with connect() as conn:
        run = owned_run(conn,run_id,user.user_id)
    def records():
        yield json.dumps(jsonable_encoder({'type':'run','data':run}),ensure_ascii=False)+'\n'
        with connect() as conn:
            with conn.cursor(name='experiment_export') as cursor:
                cursor.execute('SELECT * FROM conversation_turns WHERE run_id=%s AND user_id=%s ORDER BY started_at,turn_id',(run_id,user.user_id))
                for turn in cursor:
                    yield json.dumps(jsonable_encoder({'type':'turn','data':turn}),ensure_ascii=False)+'\n'
            with conn.cursor(name='evaluation_export') as cursor:
                cursor.execute('''SELECT e.* FROM experiment_evaluations e JOIN conversation_turns t ON e.turn_id=t.turn_id
                    WHERE t.run_id=%s AND e.user_id=%s ORDER BY e.created_at,e.evaluation_id''',(run_id,user.user_id))
                for evaluation in cursor:
                    yield json.dumps(jsonable_encoder({'type':'evaluation','data':evaluation}),ensure_ascii=False)+'\n'
    return StreamingResponse(records(),media_type='application/x-ndjson')
