"""Recover the "base source tables" that the final (T, S) depends on from the prov_steps text of /api/chat/state.

The keys of state.T are target tables named by the agent itself and cannot be compared directly with KramaBench's data_sources;
lineage must be traced back to the original tables in the dataset. Upstream prov_steps has four step types (checked against 20 runs of legal/environment):
  Projects a table           - ID: `src`  ... into a target table: `X`.
  Unions tables into `X`     - sources: ['re:^regex$', 'name', ...]      (regexes must be expanded against the dataset table names)
  Executes a SQL query to produce a new table named X from the following tables: `a`, `b`
  Equality-joins tables      - left: `a` on [...] / - right: `b` on [...] / - result: `X`
Unrecognized step types are recorded in unknown_steps; the caller should check them (do not silently treat them as absent).
Base table = a table that is referenced but is not the output (target) of any step.
"""
import re


def clean_name(name: str) -> str:  # same as upstream ingest_csv.py::clean_column_table_name
    name = name.strip().lower()
    name = name.replace("$", "usd").replace("%", "percentage").replace("#", "num")
    name = name.replace("-", "_").replace(" ", "_").replace("(", "_").replace(")", "_")
    name = re.sub(r"[^0-9a-z_]", "_", name)
    return re.sub(r"_+", "_", name).strip("_")


def _tname(ident: str) -> str:
    """`environment."water_body_testing_2013"` / `union_testing` -> normalized table name."""
    return clean_name(ident.strip().strip("`").rsplit(".", 1)[-1].strip('"'))


def _expand(pattern_or_name: str, dataset_tables: set[str]) -> set[str]:
    if pattern_or_name.startswith("re:"):
        rx = re.compile(pattern_or_name[3:])
        return {t for t in dataset_tables if rx.search(t)}
    return {_tname(pattern_or_name)}


def parse_step(step: str, dataset_tables: set[str], dataset_name: str):
    """Return (kind, targets, qualified_inputs, plain_inputs); kind None means unrecognized.

    qualified_inputs: carry a dataset prefix (`env."x"` / env.x); always base tables.
    plain_inputs: names without a prefix; count as base tables only if no earlier step produced a table of the same name (the agent often names an output table the same as its source table).
    """
    head, code = (step.split("## Python Code", 1) + [""])[:2]
    ds = re.escape(dataset_name)

    def split_ids(idents):
        q, pl = set(), set()
        for raw in idents:
            raw = raw.strip().strip("`")
            (q if re.match(rf'^{ds}\.', raw) else pl).add(_tname(raw))
        return q, pl

    if "Projects a table" in head:
        q, pl = split_ids(re.findall(r"- ID: `([^`]*)`", head))
        tg = {_tname(m) for m in re.findall(r"into a target table:\s*`([^`]*)`", head)}
        return "project", tg, q, pl
    if "Unions tables into" in head:
        tg = {_tname(m) for m in re.findall(r"Unions tables into `([^`]*)`", head)}
        m = re.search(r"- sources:\s*(\[.*?\])\s*(?:\n|$)", head, re.S)
        pl = set()
        if m:
            for item in re.findall(r"""['"]([^'"]+)['"]""", m.group(1).replace("\\\\", "\\")):
                pl |= _expand(item, dataset_tables)
        return "union", tg, set(), pl
    if "Equality-joins tables" in head:
        q, pl = split_ids(re.findall(r"- (?:left|right): `([^`]*)`", head))
        tg = {_tname(m) for m in re.findall(r"- result: `([^`]*)`", head)}
        return "join", tg, q, pl
    if "Executes a SQL query" in head:
        tg = {_tname(m) for m in re.findall(r"named (\S+?)(?: from|\.|\n| $)", head)}
        tg |= {_tname(m) for m in re.findall(r"CREATE OR REPLACE TABLE\s+(\"?[\w.]+\"?)", code)}
        q, pl = set(), set()
        if "from" in head:
            q, pl = split_ids(re.findall(r"`([^`]*)`", head.split("from", 1)[1]))
        # The name in the title may be a CTE alias / dataset name; the real source tables are in the prefixed identifiers in the SQL
        q |= {clean_name(m[1]) for m in re.findall(rf'\b{ds}\.("?)([\w]+)\1', code)}
        pl |= {_tname(m) for m in re.findall(r"(?:FROM|JOIN)\s+(\"?[\w]+\"?)(?=[\s,;)]|$)", code, re.I)}
        return "sql", tg, q, pl
    return None, set(), set(), set()


def source_tables(prov_steps: list[str], dataset_tables: set[str], dataset_name: str) -> tuple[set[str], list[str]]:
    """Return (set of base source tables, summaries of unrecognized steps). dataset_tables is all normalized table names of that dataset."""
    defined, base, unknown = set(), set(), []
    for step in prov_steps or []:
        kind, tg, q, pl = parse_step(step, dataset_tables, dataset_name)
        if kind is None:
            lines = step.strip().split("\n")
            unknown.append(lines[2][:80] if len(lines) > 2 else step[:80])
            continue
        base |= q
        base |= {t for t in pl if t not in defined}
        defined |= tg
    return (base & dataset_tables) if dataset_tables else base, unknown
