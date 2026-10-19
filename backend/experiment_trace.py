"""Request-local evidence capture. No credentials, environment dumps or model calls."""
import json
import os
import re
from contextvars import ContextVar
from functools import wraps

trace_context = ContextVar("conversation_trace", default=None)


def clean(value):
    if isinstance(value, dict):
        return {str(k): "[REDACTED]" if re.search(r"password|secret|api.?key|authorization|access_token|refresh_token", str(k), re.I)
                else clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if not isinstance(value, str):
        if value is None or isinstance(value, (bool, int, float)):
            return value
        # PostgreSQL memory rows can contain UUIDs, timestamps and Decimals.
        from fastapi.encoders import jsonable_encoder
        return clean(jsonable_encoder(value))
    for key, secret in os.environ.items():
        if re.search(r"password|secret|api.?key|token", key, re.I) and len(secret) >= 8:
            value = value.replace(secret, "[REDACTED]")
    value = re.sub(r"(?i)Bearer\s+[\w.\-]+", "Bearer [REDACTED]", value)
    value = re.sub(r"(?i)postgres(?:ql)?://[^\s'\"]+", "postgresql://[REDACTED]", value)
    value = re.sub(r"\b(?:sk-(?:proj-)?[\w-]{20,}|npg_[\w]{12,}|eyJ[\w-]+\.[\w-]+\.[\w-]+)", "[REDACTED]", value)
    return value


def record_memories(entries, supplied_text):
    trace = trace_context.get()
    if trace is not None:
        trace["schema_memories"] = clean([{
            "rank": i + 1, "memory_id": str(row["memory_id"]),
            "score": row.get("score"), "fallback": "score" not in row,
            "status": row.get("status"), "source_session": row["session_id"],
            "question": row["question"], "intent_summary": row["intent_summary"],
            "target_schema": row["target_schema"], "script": row["script"][:12000],
            "user_definitions": row["user_definitions"],
        } for i, row in enumerate(entries)])
        trace["intended_schema_context"] = clean(supplied_text)


def frame_snapshot(frame):
    # Evidence is a bounded preview, never a copy of an entire dataset.
    if not hasattr(frame, "head"):
        return {"value": clean(str(frame))}
    return {"returned_rows": len(frame), "full_result_rows": None, "upstream_preview_may_be_limited": True, "columns": [str(c) for c in frame.columns],
            "preview": clean(json.loads(frame.head(20).to_json(orient="records", date_format="iso"))),
            "preview_limit": 20, "preview_truncated": len(frame) > 20}


def install_execution_trace():
    from pneuma_seeker.services.core.action_set.impl.python_executor import PythonExecutor
    from pneuma_seeker.services.core.action_set.impl.query_executor import QueryExecutor
    for executor in (PythonExecutor, QueryExecutor):
        original = executor.execute
        if getattr(original, "_experiment_trace", False):
            continue

        def wrap(method, name):
            @wraps(method)
            def execute(self, input):
                trace = trace_context.get()
                if trace is None:
                    return method(self, input)
                evidence = {"action": name, "input": clean(input), "status": "running"}
                trace["executions"].append(evidence)
                try:
                    result = method(self, input)
                    evidence.update(status="succeeded", result=frame_snapshot(result))
                    return result
                except Exception as exc:
                    evidence.update(status="failed", error=clean(f"{type(exc).__name__}: {exc}"))
                    raise
            execute._experiment_trace = True
            return execute
        executor.execute = wrap(original, executor.__name__)


def install_prompt_trace():
    from pneuma_seeker.services.core.conductor.prompt_factory import ConductorPromptFactory
    from pneuma_seeker.services.core.action_set.impl.user_facing_communication import UserFacingCommunication
    original = ConductorPromptFactory.get_memory_context_prompt
    if not getattr(original, '_experiment_trace', False):
        @wraps(original)
        def memory_prompt(self, entries):
            result = original(self, entries)
            trace = trace_context.get()
            if trace is not None:
                trace['knowledge_memories'] = clean(entries)
                trace['knowledge_context'] = clean(result)
            return result
        memory_prompt._experiment_trace = True
        ConductorPromptFactory.get_memory_context_prompt = memory_prompt
    communication = UserFacingCommunication.execute
    if not getattr(communication, '_experiment_trace', False):
        @wraps(communication)
        def respond(self, input):
            trace = trace_context.get()
            if trace is not None:
                trace['planning_transcripts'].append(clean(input.get('planning_messages') or []))
            return communication(self, input)
        respond._experiment_trace = True
        UserFacingCommunication.execute = respond
