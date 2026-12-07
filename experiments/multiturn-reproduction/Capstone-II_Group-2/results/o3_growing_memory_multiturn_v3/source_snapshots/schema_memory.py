"""Store past analysis states separately from Pneuma's Knowledge Store."""
import asyncio
from typing import Any, Literal
from uuid import UUID, uuid4

from psycopg.types.json import Jsonb
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from pneuma_seeker.routers.auth import get_current_user
from pneuma_seeker.services.db.users.models import UserRecord
from backend.database import connect
from pneuma_seeker.shared.config import Config

router = APIRouter(prefix="/schema-memory", tags=["Schema Memory"])


@router.get("/status")
def status(user: UserRecord = Depends(get_current_user)):
    return {"validation_required": True, "validation_provider": "claude_cli",
            "schema_memory_enabled": True,
            "knowledge_store_enabled": Config().ENABLE_MEMORY_LAYER}


class SchemaMemoryInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_id: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9_-]+$")
    domain: str = Field(min_length=1, max_length=100)
    question: str = Field(min_length=1, max_length=20000)
    intent_summary: str = Field(min_length=1, max_length=20000)
    target_schema: dict[str, Any]
    script: str = Field(min_length=1, max_length=200000)
    user_definitions: dict[str, Any] = Field(default_factory=dict)
    run_id: str | None = Field(default=None, max_length=200)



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
        conn.execute("""
            ALTER TABLE schema_memories
            ADD COLUMN IF NOT EXISTS validation_status TEXT NOT NULL DEFAULT 'unverified'
                CHECK (validation_status IN ('unverified', 'PASS')),
            ADD COLUMN IF NOT EXISTS validation_report JSONB NOT NULL DEFAULT '{}'::jsonb
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_validation_reviews (
                review_id UUID PRIMARY KEY,
                user_id VARCHAR NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
                session_id TEXT NOT NULL,
                domain TEXT NOT NULL,
                evidence JSONB,
                candidate JSONB NOT NULL,
                report JSONB NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        # Additive lifecycle migration. Existing rows stay active and unchanged.
        first_migration = conn.execute("""
            SELECT 1 FROM information_schema.columns
            WHERE table_name = 'schema_memories' AND column_name = 'status'
        """).fetchone() is None
        conn.execute("""
            ALTER TABLE schema_memories
                ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'active'
                    CHECK (status IN ('active', 'compressed', 'purged')),
                ADD COLUMN IF NOT EXISTS pinned BOOLEAN NOT NULL DEFAULT FALSE,
                ADD COLUMN IF NOT EXISTS last_retrieved_at TIMESTAMPTZ,
                ADD COLUMN IF NOT EXISTS retrieval_count INTEGER NOT NULL DEFAULT 0,
                ADD COLUMN IF NOT EXISTS converged_count INTEGER NOT NULL DEFAULT 0,
                ADD COLUMN IF NOT EXISTS status_changed_at TIMESTAMPTZ,
                ADD COLUMN IF NOT EXISTS purge_after TIMESTAMPTZ
        """)
        if first_migration:  # One-time backfill, so later manual unpins persist.
            conn.execute("""
                UPDATE schema_memories SET pinned = TRUE
                WHERE user_definitions <> '{}'::jsonb
            """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_memory_cold (
                memory_id UUID PRIMARY KEY
                    REFERENCES schema_memories(memory_id) ON DELETE CASCADE,
                script TEXT NOT NULL,
                archived_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        # No foreign key: the audit trail must outlive hard-deleted entries.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_memory_ops (
                op_id BIGSERIAL PRIMARY KEY,
                user_id VARCHAR NOT NULL,
                memory_id UUID,
                op TEXT NOT NULL,
                detail JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS schema_memory_ops_user_op
            ON schema_memory_ops (user_id, op, created_at DESC)
        """)


@router.post("/entries", status_code=201)
async def create_entry(payload: SchemaMemoryInput,
                 user: UserRecord = Depends(get_current_user)):
    from backend.schema_validation import claude_review, evidence_bundle, pending
    from pneuma_seeker.routers.chat import require_dataset_access, session_manager
    require_dataset_access(payload.domain, user)
    session = await session_manager.get_chat_session_async(user.user_id, payload.session_id, payload.domain)
    if session.dataset_name != payload.domain:
        raise HTTPException(status_code=409, detail="Dataset does not match the conversation")
    bundle, error = evidence_bundle(payload, session)
    report = pending(error) if error else await asyncio.to_thread(claude_review, bundle)
    if report["decision"] == "PASS":
        current_bundle, current_error = evidence_bundle(payload, session)
        if current_error or current_bundle != bundle:
            report = pending("Conversation changed during review; retry validation")
    # Persist non-admitted candidates separately: pending/fail never enter retrieval.
    review_id = uuid4()
    with connect() as conn:
        conn.execute("""
            INSERT INTO schema_validation_reviews
                (review_id, user_id, session_id, domain, candidate, report, evidence)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (review_id, user.user_id, payload.session_id, payload.domain,
              Jsonb(payload.model_dump()), Jsonb(report), Jsonb(bundle)))
    if report["decision"] != "PASS":
        raise HTTPException(status_code=409, detail={"review_id": str(review_id),
            "validation": report, "saved": False})
    # Ownership comes from authentication, never from client-supplied IDs.
    with connect() as conn:
        row = conn.execute("""
            INSERT INTO schema_memories
                (memory_id, user_id, session_id, domain, question, intent_summary,
                 target_schema, script, user_definitions, run_id, pinned,
                 validation_status, validation_report)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING *
        """, (uuid4(), user.user_id, payload.session_id, payload.domain,
              payload.question, payload.intent_summary, Jsonb(payload.target_schema),
              payload.script, Jsonb(payload.user_definitions), payload.run_id,
              # Rare, high-stakes definitions (e.g. rounding rules) are never evicted.
              bool(payload.user_definitions), "PASS", Jsonb({**report, "review_id": str(review_id)}))).fetchone()
    return row


@router.get("/entries")
def list_entries(domain: str | None = None,
                 status: Literal["active", "compressed", "purged", "all"] | None = None,
                 limit: int = Query(default=20, ge=1, le=100),
                 offset: int = Query(default=0, ge=0),
                 user: UserRecord = Depends(get_current_user)):
    # Soft-deleted entries are hidden unless explicitly requested.
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM schema_memories
            WHERE user_id = %s AND (%s::text IS NULL OR domain = %s)
              AND CASE WHEN %s::text = 'all' THEN TRUE
                       WHEN %s::text IS NULL THEN status <> 'purged'
                       ELSE status = %s::text END
            ORDER BY created_at DESC, memory_id
            LIMIT %s OFFSET %s
        """, (user.user_id, domain, domain, status, status, status,
              limit + 1, offset)).fetchall()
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
    execution_turn_id: UUID | None = None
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
    # Execute the current S directly, bypassing the display endpoint's cached table.
    # Bind evidence to this exact conversation, script and target schema.
    from backend.schema_validation import execution_identity
    from datetime import datetime, timezone
    identity = execution_identity(entry)
    session.conductor._schema_validation_execution = None
    if payload.execution_turn_id is not None:
        with connect() as conn:
            turn = conn.execute(
                """SELECT * FROM conversation_turns WHERE user_id=%s AND session_id=%s
                   ORDER BY turn_number DESC LIMIT 1""", (user.user_id, payload.session_id)
            ).fetchone()
        trace = (turn or {}).get("execution_evidence") or {}
        final_state = (trace.get("final_state") or {}).get("state") or {}
        execution = next((event for event in reversed(trace.get("executions", []))
                          if event.get("input", {}).get("result_table_id") == "conductor_s_execution"), {})
        observed = execution.get("result") or {}
        if (not turn or turn["turn_id"] != payload.execution_turn_id
                or turn["status"] != "completed" or final_state.get("S") != entry.script
                or set(final_state.get("T") or {}) != set(schema)
                or final_state.get("column_descriptions", {}) != state.column_descriptions
                or execution.get("status") != "succeeded"
                or execution.get("input", {}).get("code") != entry.script
                or not observed.get("preview")):
            raise HTTPException(409, detail="Matching turn execution evidence unavailable")
        receipt = {
            "output": __import__("json").dumps(observed["preview"], ensure_ascii=False),
            "turn_id": str(payload.execution_turn_id),
            "executed_at_utc": turn["ended_at"].isoformat(),
            "returned_rows": observed.get("returned_rows"),
            "preview_limit": observed.get("preview_limit"),
            "preview_truncated": observed.get("preview_truncated"),
            "source": "server-recorded execution of current S in the completed turn",
        }
    else:
        try:
            result = await asyncio.to_thread(session.conductor.action_set.execute_code,
                                             state.S, "conductor_s_execution")
        except Exception:
            raise HTTPException(409, detail="Current script execution failed during memory validation")
        receipt = {
            "executed_at_utc": datetime.now(timezone.utc).isoformat(),
            "output": result.head(100).to_json(orient="records", date_format="iso"),
            "returned_rows": len(result), "preview_limit": 100,
            "preview_truncated": len(result) > 100,
            "source": "server direct execution of current S; not cached display output",
        }
    current_question = "\n".join(message["content"] for message in session.messages
                                 if message["role"] == "user")[-20000:]
    if current_question != question or state.S != entry.script:
        raise HTTPException(409, detail="Conversation changed during validation execution")
    session.conductor._schema_validation_execution = {
        "identity": identity, "session_id": payload.session_id,
        "script_sha256": __import__('hashlib').sha256(state.S.encode()).hexdigest(),
        **receipt,
    }
    saved = await create_entry(entry, user)
    # A reviewed, executed save is the convergence signal for histories used here.
    from backend.schema_lifecycle import record_converged
    record_converged(user.user_id, payload.session_id)
    return saved


@router.get("/validation-reviews")
def validation_reviews(limit: int = Query(default=20, ge=1, le=100),
                       offset: int = Query(default=0, ge=0),
                       user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        rows = conn.execute("""
            SELECT review_id, session_id, domain, report, created_at
            FROM schema_validation_reviews WHERE user_id = %s
            ORDER BY created_at DESC, review_id LIMIT %s OFFSET %s
        """, (user.user_id, limit, offset)).fetchall()
    return {"items": rows}
