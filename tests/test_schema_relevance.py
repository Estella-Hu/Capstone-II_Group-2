"""Run actual retrieve() with a fake connection; no DB or model calls."""
import ast
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from types import ModuleType
from unittest.mock import patch
import pytest
from backend.schema_relevance import minimum_score


def retrieve(rows, query, monkeypatch, threshold=None):
    if threshold is None:
        monkeypatch.delenv('SCHEMA_MEMORY_MIN_SCORE', raising=False)
    else:
        monkeypatch.setenv('SCHEMA_MEMORY_MIN_SCORE', threshold)
    calls = []
    class Connection:
        def execute(self, sql, params):
            calls.append((sql, params))
            return self
        def fetchall(self):
            return rows if len(calls) == 1 else [{'memory_id': 'fallback'}]
    @contextmanager
    def connect():
        yield Connection()
    trace = ContextVar('test_trace', default={})
    module = ModuleType('backend.experiment_trace')
    module.trace_context = trace
    source = Path(__file__).resolve().parents[1] / 'backend/schema_chat.py'
    node = next(n for n in ast.parse(source.read_text()).body
                if isinstance(n, ast.FunctionDef) and n.name == 'retrieve')
    namespace = {'connect': connect}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
    with patch.dict('sys.modules', {'backend.experiment_trace': module}):
        result = namespace['retrieve']('user', 'legal', query, 'session')
    return result, calls, trace.get()


def test_threshold_keeps_boundary_and_rank_order(monkeypatch):
    rows = [{'memory_id': 'a', 'score': .06}, {'memory_id': 'b', 'score': .04},
            {'memory_id': 'c', 'score': .02}]
    result, calls, trace = retrieve(rows, 'fraud', monkeypatch, '.04')
    assert [r['memory_id'] for r in result] == ['a', 'b']
    assert len(calls) == 1
    assert calls[0][1] == ('user', 'legal', 'session', 'fraud')
    assert trace['schema_relevance_filter']['after_count'] == 2


@pytest.mark.parametrize('rows', [[], [{'memory_id': 'a', 'score': .01}]])
def test_no_qualifying_memories_cannot_trigger_fallback(monkeypatch, rows):
    result, calls, trace = retrieve(rows, 'same as previous', monkeypatch, '.04')
    assert result == [] and len(calls) == 1
    assert trace['schema_relevance_filter']['unscored_fallback_disabled']


def test_unconfigured_preserves_recent_fallback(monkeypatch):
    result, calls, _ = retrieve([], '지난번처럼', monkeypatch)
    assert result == [{'memory_id': 'fallback'}] and len(calls) == 2


def test_unconfigured_preserves_ranked_results(monkeypatch):
    rows = [{'memory_id': 'a', 'score': .001}]
    result, calls, _ = retrieve(rows, 'fraud', monkeypatch)
    assert result == rows and len(calls) == 1


@pytest.mark.parametrize('value', ['-1', 'nan', 'inf', 'invalid'])
def test_invalid_threshold_fails(monkeypatch, value):
    monkeypatch.setenv('SCHEMA_MEMORY_MIN_SCORE', value)
    with pytest.raises(ValueError, match='finite nonnegative'):
        minimum_score()


def test_unscored_and_nonfinite_records_do_not_pass():
    from backend.schema_relevance import filter_by_score
    rows = [{'score': None}, {}, {'score': float('nan')}, {'score': float('inf')},
            {'score': .04, 'memory_id': 'valid'}]
    assert filter_by_score(rows, .04) == [rows[-1]]


def test_zero_records_yield_no_memory_prompt():
    import json
    source = Path(__file__).resolve().parents[1] / 'backend/schema_chat.py'
    node = next(n for n in ast.parse(source.read_text()).body
                if isinstance(n, ast.FunctionDef) and n.name == 'format_context')
    namespace = {'json': json}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
    assert namespace['format_context']([]) == ''
