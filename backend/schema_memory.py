"""Store past analysis states separately from Pneuma's Knowledge Store."""
from typing import Any
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from pneuma_seeker.routers.auth import get_current_user
from pneuma_seeker.services.db.users.models import UserRecord
from pneuma_seeker.shared.config import Config

router = APIRouter(prefix="/schema-memory", tags=["Schema Memory"])


@router.get("/status")
def status(user: UserRecord = Depends(get_current_user)):
    return {"schema_memory_enabled": True,
            "knowledge_store_enabled": Config().ENABLE_MEMORY_LAYER}


class SchemaMemoryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(min_length=1, max_length=200)
    domain: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1, max_length=20000)
    intent_summary: str = Field(min_length=1, max_length=20000)
    target_schema: dict[str, Any]
    script: str = Field(min_length=1, max_length=200000)
    user_definitions: dict[str, Any] = Field(default_factory=dict)
    run_id: str | None = Field(default=None, max_length=200)


def connect():
    config = Config()
    return psycopg.connect(
        host=config.POSTGRES_HOST, port=config.POSTGRES_PORT,
        dbname=config.POSTGRES_DB, user=config.POSTGRES_USER,
        password=config.POSTGRES_PASSWORD, connect_timeout=15,
        row_factory=dict_row,
    )


def init_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_memories (
                memory_id UUID PRIMARY KEY,
                user_id VARCHAR NOT NULL REFERENCES users(user_id),
                session_id TEXT NOT NULL,
                domain TEXT NOT NULL,
                question TEXT NOT NULL,
                intent_summary TEXT NOT NULL,
                target_schema JSONB NOT NULL,
                script TEXT NOT NULL,
                user_definitions JSONB NOT NULL DEFAULT '{}'::jsonb,
                run_id TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS schema_memories_user_domain_created
            ON schema_memories (user_id, domain, created_at DESC, memory_id)
        """)


@router.post("/entries", status_code=201)
def create_entry(payload: SchemaMemoryInput,
                 user: UserRecord = Depends(get_current_user)):
    # Ownership comes from authentication, never from client-supplied IDs.
    with connect() as conn:
        row = conn.execute("""
            INSERT INTO schema_memories
                (memory_id, user_id, session_id, domain, question, intent_summary,
                 target_schema, script, user_definitions, run_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (uuid4(), user.user_id, payload.session_id, payload.domain,
              payload.question, payload.intent_summary, Jsonb(payload.target_schema),
              payload.script, Jsonb(payload.user_definitions), payload.run_id)).fetchone()
    return row


@router.get("/entries")
def list_entries(domain: str | None = None,
                 limit: int = Query(default=20, ge=1, le=100),
                 offset: int = Query(default=0, ge=0),
                 user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM schema_memories
            WHERE user_id = %s AND (%s::text IS NULL OR domain = %s)
            ORDER BY created_at DESC, memory_id
            LIMIT %s OFFSET %s
        """, (user.user_id, domain, domain, limit + 1, offset)).fetchall()
    more = len(rows) > limit
    return {"items": rows[:limit], "has_more": more,
            "next_offset": offset + limit if more else None}


@router.delete("/entries/{memory_id}", status_code=204)
def delete_entry(memory_id: UUID, user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        deleted = conn.execute("""
            DELETE FROM schema_memories WHERE memory_id = %s AND user_id = %s
            RETURNING memory_id
        """, (memory_id, user.user_id)).fetchone()
    if deleted is None:
        raise HTTPException(status_code=404, detail="Schema memory not found")
    return Response(status_code=204)


class SaveChatInput(BaseModel):
    session_id: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_-]+$")
    domain: str = Field(min_length=1, max_length=100)
    intent_summary: str = Field(min_length=1, max_length=20000)
    user_definitions: dict[str, Any] = Field(default_factory=dict)


@router.post("/from-chat", status_code=201)
async def save_chat(payload: SaveChatInput, user: UserRecord = Depends(get_current_user)):
    from pneuma_seeker.routers.chat import require_dataset_access, session_manager
    require_dataset_access(payload.domain, user)
    session = await session_manager.get_chat_session_async(user.user_id, payload.session_id, payload.domain)
    state = session.conductor.state
    if session.dataset_name != payload.domain:
        raise HTTPException(status_code=409, detail="The selected dataset does not match this conversation")
    if not state.is_S_executed or not state.T or not state.S:
        raise HTTPException(status_code=409, detail="Execute the analysis script before saving this analysis")
    question = "\n".join(message["content"] for message in session.messages
                         if message["role"] == "user")[-20000:]
    # Store structure, not full source datasets. Saving is an explicit user review,
    # not a claim that script execution proves mathematical correctness.
    schema = {name: {"columns": list(table.content.columns),
                     "dtypes": {column: str(dtype) for column, dtype
                                in table.content.dtypes.items()},
                     "column_descriptions": state.column_descriptions.get(name, {})}
              for name, table in state.T.items()}
    entry = SchemaMemoryInput(session_id=payload.session_id, domain=payload.domain,
                              question=question, intent_summary=payload.intent_summary,
                              target_schema=schema, script=state.S,
                              user_definitions=payload.user_definitions)
    return create_entry(entry, user)
