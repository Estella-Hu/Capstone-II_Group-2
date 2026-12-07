"""Single-turn baseline: a new chat_id per question, send the full query directly, use_memory=false / plan_mode=false, wait until done.

Usage (from the repo root):
  python harness/run_single_turn.py --domains legal --limit 3                 # trial run
  python harness/run_single_turn.py --domains legal environment wildfire      # full run (63 questions; confirm cost first)
  python harness/run_single_turn.py --run-id <existing run_id> ...             # resume (skip questions already finished in raw.jsonl)
  python harness/run_single_turn.py --run-id <run_id> --rescore               # re-score only, no more agent calls

  python harness/run_single_turn.py --run-id <run_id> --resummary             # regenerate summary.md only from scores.csv + config.json (no LLM / backend calls)

Output results/<run_id>/: config.json, raw.jsonl, scores.csv, summary.md, verified_states.jsonl
"""
import argparse
import csv
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from client import PneumaClient, ROOT, _read_env  # noqa: E402
from lineage import source_tables, clean_name  # noqa: E402
from score import score_item, EXTRACT_MODEL, JUDGE_MODEL, NUMERIC_APPROX_REL_TOL  # noqa: E402

UPSTREAM = ROOT / "pneuma-seeker"
SAFE_KEY = re.compile(r"^(LLM_PATH|EMBED_MODEL_PATH|USE_.*|ENABLE_.*|MAX_.*|TABLE_.*|POSTGRES_HOST|POSTGRES_PORT|SESSION_.*|APP_VERSION)$")


def _gold_match(table: str, gold_item: str) -> bool:
    stem = gold_item[:-4] if gold_item.lower().endswith(".csv") else gold_item
    if "*" in stem:  # wildcard: prefix-match a group of tables
        return table.startswith(clean_name(stem.split("*")[0]))
    return table == clean_name(stem)


def recall_precision(gold: list[str], got: set[str]) -> tuple[float, float]:
    """Recall = how many data_sources items are hit by some table in got; precision = how many tables in got belong to data_sources."""
    rec = sum(any(_gold_match(t, g) for t in got) for g in gold) / len(gold) if gold else 1.0
    prec = sum(any(_gold_match(t, g) for g in gold) for t in got) / len(got) if got else 0.0
    return rec, prec


def dataset_tables_cached(client, run_dir: Path, domain: str) -> set[str]:
    cache = run_dir / "dataset_tables.json"
    data = json.loads(cache.read_text()) if cache.exists() else {}
    if domain not in data:
        data[domain] = sorted(client.dataset_tables(domain))
        cache.write_text(json.dumps(data, ensure_ascii=False))
    return set(data[domain])


def load_questions(domains):
    qs = []
    for d in domains:
        for q in json.load(open(UPSTREAM / f"data_src/{d}/{d}_tabular.json")):
            q["domain"] = d
            qs.append(q)
    return qs


def git_commit(path: Path) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def read_raw(path: Path) -> dict:
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["id"]] = r
    return out


def run_questions(client, qs, raw_path: Path, timeout_s: int):
    done = {i for i, r in read_raw(raw_path).items() if r.get("finished") and not r.get("error")}
    todo = [q for q in qs if q["id"] not in done]
    print(f"{len(qs)} questions in total, {len(qs) - len(todo)} done, {len(todo)} to run")
    for n, q in enumerate(todo, 1):
        print(f"[{n}/{len(todo)}] {q['id']} ...", flush=True)
        rec = {"id": q["id"], "domain": q["domain"], "query": q["query"], "use_memory": False, "plan_mode": False,
               "start_time": datetime.now().isoformat(timespec="seconds")}
        try:
            res = client.chat(q["domain"], q["query"], use_memory=False, plan_mode=False, timeout_s=timeout_s)
            rec.update(res)
            if res["finished"]:
                rec["state"] = client.get_state(res["chat_id"])
                rec["e2e_script"] = client.get_e2e_script(res["chat_id"])
        except Exception as e:  # record the error; it will be retried on resume
            rec.update({"finished": False, "error": f"{type(e).__name__}: {e}"})
        with open(raw_path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        u = rec.get("usage", {})
        print(f"    finished={rec.get('finished')} {rec.get('elapsed_s')}s in={u.get('input_tokens')} out={u.get('output_tokens')}"
              f"{' ERROR ' + rec['error'] if rec.get('error') else ''}", flush=True)


def score_all(qs, run_dir: Path, client=None):
    raw = read_raw(run_dir / "raw.jsonl")
    rows, verified = [], []
    for q in qs:
        r = raw.get(q["id"])
        if not r:
            continue
        text = r.get("assistant_text", "") if r.get("finished") and not r.get("error") else ""
        sc = score_item(q, text) if text else {"extracted": None, "correct": False, "metrics": {}, "extract_usage": {}}
        st = (r.get("state") or {}).get("state") or {}
        T = set(st.get("T", {}).keys())  # target tables named by the agent, used only to record the count
        src, unknown = source_tables((r.get("state") or {}).get("prov_steps"),
                                     dataset_tables_cached(client, run_dir, q["domain"]), q["domain"])
        retrieved = set(((r.get("state") or {}).get("retrieved_tables") or {}).keys())
        gold = q["data_sources"]
        u = r.get("usage", {})
        rows.append({
            "id": q["id"], "domain": q["domain"], "answer_type": q["answer_type"], "finished": r.get("finished"),
            "correct": sc["correct"], "target": q["answer"], "extracted": sc["extracted"],
            "metrics": json.dumps(sc["metrics"], ensure_ascii=False),
            "t_recall": round(recall_precision(gold, src)[0], 4), "t_precision": round(recall_precision(gold, src)[1], 4),
            "retrieved_recall": round(recall_precision(gold, retrieved)[0], 4),
            "n_T": len(T), "n_source": len(src), "n_gold": len(gold), "source_tables": json.dumps(sorted(src)), "unknown_prov_steps": len(unknown),
            "elapsed_s": r.get("elapsed_s"), "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
            "error": r.get("error", ""),
        })
        if sc["correct"] and st:
            verified.append({"id": q["id"], "domain": q["domain"], "query": q["query"], "answer": q["answer"],
                             "T": st.get("T"), "S": st.get("S"), "source_tables": sorted(src),
                             "prov_steps": (r.get("state") or {}).get("prov_steps"), "is_S_executed": st.get("is_S_executed"),
                             "e2e_script": r.get("e2e_script")})
    if rows:
        with open(run_dir / "scores.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    with open(run_dir / "verified_states.jsonl", "w") as f:
        for v in verified:
            f.write(json.dumps(v, ensure_ascii=False) + "\n")
    write_summary(rows, run_dir)
    return rows


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float("nan")


def write_summary(rows, run_dir: Path):
    cfg = json.load(open(run_dir / "config.json"))
    L = [f"# {run_dir.name}", "",
         f"Single-turn baseline (use_memory=false, plan_mode=false). Model {cfg['env_switches'].get('LLM_PATH')}, "
         f"upstream commit `{cfg['upstream_commit'][:8]}`.", "",
         "## Accuracy and T recall (by domain)", "",
         "| Domain | Questions | Finished | Correct | Accuracy | T recall | T precision | Retrieval recall | Avg time (s) | Avg input tok | Avg output tok |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in sorted({r["domain"] for r in rows}) + ["ALL"]:
        rs = [r for r in rows if d == "ALL" or r["domain"] == d]
        n = len(rs)
        c = sum(bool(r["correct"]) for r in rs)
        L.append(f"| {d} | {n} | {sum(bool(r['finished']) for r in rs)} | {c} | {c / n:.1%} | {_mean([r['t_recall'] for r in rs]):.3f} | {_mean([r['t_precision'] for r in rs]):.3f} | "
                 f"{_mean([r['retrieved_recall'] for r in rs]):.3f} | {_mean([r['elapsed_s'] for r in rs]):.1f} | "
                 f"{_mean([r['input_tokens'] for r in rs]):.0f} | {_mean([r['output_tokens'] for r in rs]):.0f} |")
    tot_in = int(sum(r["input_tokens"] or 0 for r in rows))
    tot_out = int(sum(r["output_tokens"] or 0 for r in rows))
    L += ["", f"Agent token total (log OVERALL, Conductor+Materializer): input {tot_in:,}, output {tot_out:,}. "
          "Excludes answer extraction, judge calls, and calls outside the log (unverified); the OpenAI dashboard reconciliation is authoritative.", "",
          "## By answer_type", "", "| answer_type | Questions | Correct |", "|---|---|---|"]
    for t in sorted({r["answer_type"] for r in rows}):
        rs = [r for r in rows if r["answer_type"] == t]
        L.append(f"| {t} | {len(rs)} | {sum(bool(r['correct']) for r in rs)} |")
    L += ["", "## Per question", "", "| id | Correct? | Gold answer | Extracted answer | T recall | T precision | Time (s) |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['id']} | {'✅' if r['correct'] else '❌'} | {str(r['target'])[:40]} | {str(r['extracted'])[:40]} | {r['t_recall']} | {r['t_precision']} | {r['elapsed_s']} |")
    L += ["", "Note: T recall = fraction of data_sources hit by the lineage source tables of the final (T,S); T precision = fraction of lineage source tables that belong to data_sources (over-retrieval lowers it). Lineage is recovered from prov_steps by harness/lineage.py (the keys of state.T are target tables named by the agent itself and cannot be compared directly); table names are normalized by the upstream rules, and `*` is a prefix match. Retrieval recall = fraction of data_sources that appear in retrieved_tables. "
          "Not compared with the paper's numbers (the paper uses o3, we use o4-mini; whether the paper reports single-turn numbers (unverified))."]
    (run_dir / "summary.md").write_text("\n".join(L) + "\n")


def resummary(run_dir: Path):
    """Regenerate summary.md from the existing scores.csv + config.json (no LLM / backend calls)."""
    def num(v):
        return float(v) if v not in (None, "") else None
    rows = []
    with open(run_dir / "scores.csv", newline="") as f:
        for r in csv.DictReader(f):
            r["correct"] = r["correct"] == "True"
            r["finished"] = r["finished"] == "True"
            for k in ("t_recall", "t_precision", "retrieved_recall", "elapsed_s", "input_tokens", "output_tokens"):
                r[k] = num(r[k])
            rows.append(r)
    write_summary(rows, run_dir)
    print(f"Regenerated {run_dir / 'summary.md'} from {len(rows)} rows")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", nargs="+", default=["legal", "environment", "wildfire"])
    ap.add_argument("--limit", type=int, help="take only the first N questions per domain")
    ap.add_argument("--ids", nargs="+", help="run only the given question ids")
    ap.add_argument("--run-id")
    ap.add_argument("--rescore", action="store_true")
    ap.add_argument("--resummary", action="store_true", help="regenerate summary.md from existing scores.csv + config.json (no LLM / backend calls)")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()

    if a.resummary:
        if not a.run_id:
            ap.error("--resummary requires --run-id")
        resummary(ROOT / "results" / a.run_id)
        return

    qs = []
    for d in a.domains:
        dq = load_questions([d])
        qs += dq[: a.limit] if a.limit else dq
    if a.ids:
        qs = [q for q in qs if q["id"] in a.ids]

    run_id = a.run_id or f"{datetime.now():%Y%m%d-%H%M%S}_single_turn_{'-'.join(a.domains)}"
    run_dir = ROOT / "results" / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    if not (run_dir / "config.json").exists():
        env = {k: v for k, v in _read_env().items() if SAFE_KEY.match(k)}
        json.dump({"run_id": run_id, "kind": "single_turn", "time": datetime.now().isoformat(timespec="seconds"),
                   "upstream_commit": git_commit(UPSTREAM), "env_switches": env,
                   "use_memory": False, "plan_mode": False, "domains": a.domains, "limit": a.limit, "ids": a.ids,
                   "extract_model": EXTRACT_MODEL, "judge_model": JUDGE_MODEL, "numeric_approx_rel_tol": NUMERIC_APPROX_REL_TOL,
                   "note": "env_switches only contains the non-sensitive switches explicitly set in .env; unset items use the upstream code defaults (e.g. MAX_CONDUCTOR_STEPS=10)"},
                  open(run_dir / "config.json", "w"), indent=2, ensure_ascii=False)

    if not a.rescore:
        run_questions(PneumaClient(), qs, run_dir / "raw.jsonl", a.timeout)
    rows = score_all(qs, run_dir, PneumaClient())
    print(f"\nDone. Results directory: {run_dir}\nScored {len(rows)} questions, {sum(bool(r['correct']) for r in rows)} correct")


if __name__ == "__main__":
    main()
