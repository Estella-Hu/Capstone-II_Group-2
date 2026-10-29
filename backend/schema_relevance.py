"""Optional lexical-score gate; ts_rank is not a semantic probability."""
import math
import os


def minimum_score():
    raw = os.getenv('SCHEMA_MEMORY_MIN_SCORE', '').strip()
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError('SCHEMA_MEMORY_MIN_SCORE must be a finite nonnegative number') from exc
    if not math.isfinite(value) or value < 0:
        raise ValueError('SCHEMA_MEMORY_MIN_SCORE must be a finite nonnegative number')
    return value


def filter_by_score(rows, threshold):
    if threshold is None:
        return rows
    kept = []
    for row in rows:
        try:
            score = float(row['score'])
        except (KeyError, ValueError, TypeError):
            continue
        if math.isfinite(score) and score >= threshold:
            kept.append(row)
    return kept
