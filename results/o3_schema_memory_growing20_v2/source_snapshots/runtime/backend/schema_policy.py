"""C2 table-overlap policy. No model calls or database writes."""
import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from harness.lineage import clean_name

CONTENT_FIELDS = ('memory_id', 'session_id', 'domain', 'question', 'intent_summary',
                  'target_schema', 'script', 'user_definitions', 'status')


def freeze_hash(entries, enriched=False):
    fields = CONTENT_FIELDS + (('source_lineage',) if enriched else ())
    rows = sorted(({k: r.get(k) for k in fields} for r in entries),
                  key=lambda r: str(r['memory_id']))
    return hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False,
                                    default=str).encode()).hexdigest()


def load_freeze(path):
    freeze = json.loads(Path(path).read_text())
    if freeze_hash(freeze['entries'], True) != freeze['content_sha256']:
        raise ValueError('C2 enriched freeze fingerprint mismatch')
    if freeze_hash(freeze['entries']) != freeze['base_c_content_sha256']:
        raise ValueError('C2 base C fingerprint mismatch')
    return freeze



def validate_configuration(environ=None):
    """Reject incomplete C2 setup before a server can accept any requests."""
    env = os.environ if environ is None else environ
    mode = env.get('SCHEMA_MEMORY_VARIANT', 'c').lower()
    if mode not in ('c', 'c2'):
        raise RuntimeError('SCHEMA_MEMORY_VARIANT must be c or c2')
    path = env.get('SCHEMA_MEMORY_FREEZE', '').strip()
    if path and 'SCHEMA_MEMORY_VARIANT' not in env:
        raise RuntimeError('SCHEMA_MEMORY_FREEZE requires explicit SCHEMA_MEMORY_VARIANT')
    if mode == 'c':
        return None
    if not path:
        raise RuntimeError('C2 requires SCHEMA_MEMORY_FREEZE')
    if not Path(path).is_absolute():
        raise RuntimeError('SCHEMA_MEMORY_FREEZE must be an absolute path')
    try:
        frozen = load_freeze(path)
        entries = frozen['entries']
        if not entries or len({str(r['memory_id']) for r in entries}) != len(entries):
            raise ValueError('empty or duplicate frozen records')
        for row in entries:
            lineage = row.get('source_lineage') or {}
            tables = lineage.get('tables', [])
            catalog = frozen['catalogs'][row['domain']]
            if lineage.get('status') != 'verified' or not tables or not set(tables) <= set(catalog):
                raise ValueError('unverified source lineage')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError('C2 freeze is unreadable, invalid, or has unverified lineage') from exc
    return frozen


def content_hash(row):
    return hashlib.sha256(json.dumps({k: row.get(k) for k in CONTENT_FIELDS},
        sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def table_name(name, domain):
    name = str(name).strip().strip('`')
    # Retrieval doc IDs can be an index document path, or a qualified SQL name.
    name = name.split('_SEP_', 1)[0]
    if name.startswith(domain + '.'):
        name = name[len(domain) + 1:]
    name = Path(name.strip('"')).name
    if name.lower().endswith('.csv'):
        name = name[:-4]
    return clean_name(name)


def enrich_candidates(entries, freeze):
    """Only use lineage belonging to the exact frozen content, never ID alone."""
    index = {str(r['memory_id']): r for r in freeze['entries']}
    result = []
    for entry in entries:
        row = dict(entry)
        frozen = index.get(str(row['memory_id']))
        if frozen and content_hash(row) == content_hash(frozen):
            row['source_lineage'] = frozen.get('source_lineage')
        result.append(row)
    return result


def filter_entries(candidates, docs, domain, search_succeeded=True):
    tables = {table_name(doc.doc_id, domain) for doc in docs}
    decisions, kept = [], []
    for row in candidates:
        lineage = row.get('source_lineage') or {}
        sources = set(lineage.get('tables', []))
        if not search_succeeded:
            reason = 'search_failed'
        elif not tables:
            reason = 'search_empty'
        elif lineage.get('status') != 'verified' or not sources:
            reason = 'extraction_failed'
        else:
            reason = 'overlap' if sources & tables else 'zero_overlap'
        retain = reason != 'zero_overlap'
        if retain:
            kept.append(row)
        decisions.append({'memory_id': str(row['memory_id']), 'reason': reason,
                          'retained': retain, 'overlap': sorted(sources & tables)})
    return kept, {'before_count': len(candidates), 'after_count': len(kept),
                  'retrieved_tables': sorted(tables), 'decisions': decisions}


@dataclass
class PolicyState:
    candidates: list
    current: list
    base_prompt: str | None = None
    supplied_prompt: str | None = None
    events: list = field(default_factory=list)
    searched: bool = False


def update_prompt(state, messages, kept, context):
    """Replace only our exact system message; never rewrite unrelated history."""
    matches = [m for m in messages if m.get('role') == 'system'
               and m.get('content') == state.supplied_prompt]
    if state.base_prompt is None or len(matches) != 1:
        return False
    supplied = state.base_prompt + context
    matches[0]['content'] = supplied
    state.supplied_prompt = supplied
    state.current = kept
    return True
