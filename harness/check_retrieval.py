"""Check retrieval quality of a prebuilt index: call /api/chat/retrieve_tables with the original question and see whether the gold tables are in the top-k.

Usage: python harness/check_retrieval.py <domain> [--n 5] [--top-k 10]
Credentials are read from pneuma-seeker/.env (ADMIN_EMAIL / ADMIN_PASSWORD); the token is never printed.
"""
import argparse, json, os, re, sys, time, uuid
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://localhost:8000"


def clean_name(name: str) -> str:  # same as upstream ingest_csv.py::clean_column_table_name
    name = name.strip().lower()
    name = name.replace("$", "usd").replace("%", "percentage").replace("#", "num")
    name = name.replace("-", "_").replace(" ", "_").replace("(", "_").replace(")", "_")
    name = re.sub(r"[^0-9a-z_]", "_", name)
    return re.sub(r"_+", "_", name).strip("_")


def gold_matches(source: str, returned: set[str]) -> bool:
    stem = source[:-4] if source.lower().endswith(".csv") else source
    if "*" in stem:  # wildcard: prefix-match a group of tables
        prefix = clean_name(stem.split("*")[0])
        return any(t.startswith(prefix) for t in returned)
    return clean_name(stem) in returned


def load_env() -> dict:
    env = {}
    for line in (ROOT / "pneuma-seeker" / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--top-k", type=int, default=10)
    a = ap.parse_args()

    env = load_env()
    tok = requests.post(f"{BASE}/api/auth/login", json={
        "email": env["ADMIN_EMAIL"], "password": env["ADMIN_PASSWORD"]}).json()["access_token"]
    h = {"Authorization": f"Bearer {tok}"}
    qs = json.load(open(ROOT / f"pneuma-seeker/data_src/{a.domain}/{a.domain}_tabular.json"))[: a.n]
    for q in qs:
        cid = f"retcheck-{uuid.uuid4().hex[:8]}"
        t0 = time.time()
        r = requests.get(f"{BASE}/api/chat/retrieve_tables/{cid}", headers=h, timeout=300, params={
            "query": q["query"], "dataset_name": a.domain, "top_k": a.top_k, "sample_only": True, "sample_size": 1})
        if r.status_code != 200:
            print(q["id"], "ERROR", r.status_code, r.text[:200]); continue
        got = [t["doc_id"] for t in r.json()["tables"]]
        names = {clean_name(Path(str(d).split("_SEP_")[0]).stem) for d in got}
        hits = [gold_matches(s, names) for s in q["data_sources"]]
        print(json.dumps({"id": q["id"], "gold": q["data_sources"], "hits": hits,
                          "recall": sum(hits) / len(hits), "returned": sorted(names),
                          "sec": round(time.time() - t0, 1)}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
