"""Usage tracking and active/compressed/purged lifecycle for Schema Memory.

Compression shrinks only the script; intent, target schema, and user definitions
stay intact because retrieval and prompting rely on them. The policy is off by
default and never runs automatically: it changes what the Conductor sees, so it
is an experimental variable. Every operation is logged to schema_memory_ops.
"""
import os
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from psycopg.types.json import Jsonb

from backend.schema_memory import connect
from pneuma_seeker.routers.auth import get_current_user
from pneuma_seeker.services.db.users.models import UserRecord

router = APIRouter(prefix="/schema-memory", tags=["Schema Memory Lifecycle"])

DIGEST_HEAD, DIGEST_TAIL = 600, 300


def policy():
    def days(name, default):
        try:
            return max(0, int(os.getenv(name, default)))
        except ValueError:
            return default
    return {
        "enabled": os.getenv("SCHEMA_MEMORY_LIFECYCLE", "off").strip().lower() in ("on", "true", "1"),
        "compress_days": days("SCHEMA_MEMORY_COMPRESS_DAYS", 30),
        "purge_days": days("SCHEMA_MEMORY_PURGE_DAYS", 90),
        "grace_days": days("SCHEMA_MEMORY_GRACE_DAYS", 14),
        "protected_run_ids": [value.strip() for value in
                              os.getenv("SCHEMA_MEMORY_PROTECTED_RUN_IDS", "").split(",")
                              if value.strip()],
    }


def digest(script: str) -> str:
    """Deterministic, LLM-free summary of a script (reproducible across runs)."""
    if len(script) <= DIGEST_HEAD + DIGEST_TAIL:
        return script
    omitted = len(script) - DIGEST_HEAD - DIGEST_TAIL
    return (f"{script[:DIGEST_HEAD]}\n# ... [{omitted} characters of {len(script)} archived; "
            f"restore the entry to recover the full script] ...\n{script[-DIGEST_TAIL:]}")


def log_op(conn, user_id, op, memory_id=None, **detail):
    conn.execute("INSERT INTO schema_memory_ops (user_id, memory_id, op, detail) "
                 "VALUES (%s, %s, %s, %s)", (user_id, memory_id, op, Jsonb(detail)))


def record_retrieval(user_id: str, session_id: str, rows):
    """Count a retrieval. 'Retrieved' is not 'useful': see record_converged."""
    if not rows:
        return
    with connect() as conn:
        for row in rows:
            conn.execute("""
                UPDATE schema_memories SET retrieval_count = retrieval_count + 1,
                    last_retrieved_at = NOW()
                WHERE memory_id = %s AND user_id = %s
            """, (row["memory_id"], user_id))
            log_op(conn, user_id, "retrieve", row["memory_id"], session_id=session_id,
                   score=float(row["score"]) if row.get("score") is not None else None)


def record_converged(user_id: str, session_id: str):
    """Credit histories supplied in a session once it ends in a reviewed save."""
    with connect() as conn:
        ids = conn.execute("""
            SELECT DISTINCT r.memory_id FROM schema_memory_ops r
            WHERE r.user_id = %s AND r.op = 'retrieve' AND r.detail->>'session_id' = %s
              AND r.memory_id IS NOT NULL
              AND NOT EXISTS (SELECT 1 FROM schema_memory_ops c
                              WHERE c.user_id = r.user_id AND c.op = 'converged'
                                AND c.memory_id = r.memory_id
                                AND c.detail->>'session_id' = %s)
        """, (user_id, session_id, session_id)).fetchall()
        for row in ids:
            conn.execute("""
                UPDATE schema_memories SET converged_count = converged_count + 1
                WHERE memory_id = %s AND user_id = %s
            """, (row["memory_id"], user_id))
            log_op(conn, user_id, "converged", row["memory_id"], session_id=session_id)


def _compress(conn, user_id, memory_id, reason):
    row = conn.execute("""
        SELECT script FROM schema_memories
        WHERE memory_id = %s AND user_id = %s AND status = 'active' FOR UPDATE
    """, (memory_id, user_id)).fetchone()
    if row is None:
        return False
    conn.execute("INSERT INTO schema_memory_cold (memory_id, script) VALUES (%s, %s) "
                 "ON CONFLICT (memory_id) DO NOTHING", (memory_id, row["script"]))
    conn.execute("""
        UPDATE schema_memories SET status = 'compressed', script = %s, status_changed_at = NOW()
        WHERE memory_id = %s AND user_id = %s
    """, (digest(row["script"]), memory_id, user_id))
    log_op(conn, user_id, "compress", memory_id, reason=reason,
           original_chars=len(row["script"]))
    return True


def _purge(conn, user_id, memory_id, grace_days, reason):
    updated = conn.execute("""
        UPDATE schema_memories SET status = 'purged', status_changed_at = NOW(),
            purge_after = NOW() + make_interval(days => %s)
        WHERE memory_id = %s AND user_id = %s AND status <> 'purged'
        RETURNING memory_id
    """, (grace_days, memory_id, user_id)).fetchone()
    if updated:
        log_op(conn, user_id, "purge", memory_id, reason=reason, grace_days=grace_days)
    return updated is not None


def _restore(conn, user_id, memory_id):
    row = conn.execute("""
        SELECT status FROM schema_memories
        WHERE memory_id = %s AND user_id = %s FOR UPDATE
    """, (memory_id, user_id)).fetchone()
    if row is None or row["status"] == "active":
        return False
    cold = conn.execute("DELETE FROM schema_memory_cold WHERE memory_id = %s RETURNING script",
                        (memory_id,)).fetchone()
    conn.execute("""
        UPDATE schema_memories SET status = 'active', purge_after = NULL,
            status_changed_at = NOW(), script = COALESCE(%s, script)
        WHERE memory_id = %s AND user_id = %s
    """, (cold["script"] if cold else None, memory_id, user_id))
    log_op(conn, user_id, "restore", memory_id, from_status=row["status"])
    return True


# Basis for age: the latest of last retrieval, last state change, and creation.
AGE = "GREATEST(COALESCE(last_retrieved_at, created_at), COALESCE(status_changed_at, created_at))"
EVICTABLE = ("user_id = %s AND NOT pinned AND (cardinality(%s::text[]) = 0 "
             "OR run_id IS NULL OR run_id <> ALL(%s::text[]))")


@router.post("/maintenance")
def maintenance(dry_run: bool = True, user: UserRecord = Depends(get_current_user)):
    """Advance the caller's entries one stage: compress, soft-delete, hard-delete.

    Candidates are chosen before any change, so an entry moves at most one stage
    per run. Pinned entries and protected run IDs are never touched.
    """
    config = policy()
    if not dry_run and not config["enabled"]:
        raise HTTPException(status_code=409,
                            detail="Set SCHEMA_MEMORY_LIFECYCLE=on to apply lifecycle changes")
    protected = config["protected_run_ids"]
    args = (user.user_id, protected, protected)
    with connect() as conn:
        compress = conn.execute(f"""
            SELECT memory_id FROM schema_memories WHERE {EVICTABLE} AND status = 'active'
              AND {AGE} < NOW() - make_interval(days => %s)
        """, args + (config["compress_days"],)).fetchall()
        purge = conn.execute(f"""
            SELECT memory_id FROM schema_memories WHERE {EVICTABLE} AND status = 'compressed'
              AND {AGE} < NOW() - make_interval(days => %s)
        """, args + (config["purge_days"],)).fetchall()
        delete = conn.execute(f"""
            SELECT memory_id FROM schema_memories WHERE {EVICTABLE} AND status = 'purged'
              AND purge_after < NOW()
        """, args).fetchall()
        report = {"dry_run": dry_run, "policy": config,
                  "compress": [str(r["memory_id"]) for r in compress],
                  "purge": [str(r["memory_id"]) for r in purge],
                  "delete": [str(r["memory_id"]) for r in delete]}
        if dry_run:
            return report
        for row in compress:
            _compress(conn, user.user_id, row["memory_id"], "policy")
        for row in purge:
            _purge(conn, user.user_id, row["memory_id"], config["grace_days"], "policy")
        for row in delete:
            conn.execute("DELETE FROM schema_memories WHERE memory_id = %s AND user_id = %s",
                         (row["memory_id"], user.user_id))
            log_op(conn, user.user_id, "delete", row["memory_id"], reason="grace period elapsed")
    return report


@router.post("/entries/{memory_id}/{action}")
def entry_action(memory_id: UUID, action: Literal["pin", "unpin", "compress", "purge", "restore"],
                 user: UserRecord = Depends(get_current_user)):
    """Manual lifecycle control. Manual actions work even when the policy is off."""
    with connect() as conn:
        row = conn.execute("SELECT pinned FROM schema_memories WHERE memory_id = %s AND user_id = %s",
                           (memory_id, user.user_id)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Schema memory not found")
        if action in ("compress", "purge") and row["pinned"]:
            raise HTTPException(status_code=409, detail="Unpin this entry before compressing or purging it")
        if action in ("pin", "unpin"):
            conn.execute("UPDATE schema_memories SET pinned = %s WHERE memory_id = %s AND user_id = %s",
                         (action == "pin", memory_id, user.user_id))
            log_op(conn, user.user_id, action, memory_id)
            changed = True
        elif action == "compress":
            changed = _compress(conn, user.user_id, memory_id, "manual")
        elif action == "purge":
            changed = _purge(conn, user.user_id, memory_id, policy()["grace_days"], "manual")
        else:
            changed = _restore(conn, user.user_id, memory_id)
        if not changed:
            raise HTTPException(status_code=409, detail=f"Entry is not in a state that allows '{action}'")
        return conn.execute("SELECT * FROM schema_memories WHERE memory_id = %s AND user_id = %s",
                            (memory_id, user.user_id)).fetchone()


@router.get("/operations")
def operations(op: str | None = None, limit: int = Query(default=50, ge=1, le=500),
               user: UserRecord = Depends(get_current_user)):
    with connect() as conn:
        rows = conn.execute("""
            SELECT * FROM schema_memory_ops
            WHERE user_id = %s AND (%s::text IS NULL OR op = %s)
            ORDER BY op_id DESC LIMIT %s
        """, (user.user_id, op, op, limit)).fetchall()
    return {"items": rows}
