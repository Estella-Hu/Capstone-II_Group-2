import fcntl
import json
import os
import shutil
import subprocess
import sys
import time

import psycopg
import requests
from psycopg import sql

from start_backend import CLAUDE_BIN, DATABASE, OUT, PLAN, PORT, ROOT, start_backend

sys.path.insert(0, str(ROOT / "multiturn"))
import run_growing_memory_v2 as runner

runner.OUT = OUT
runner.BASE = f"http://127.0.0.1:{PORT}"
runner.ENV["POSTGRES_DB"] = DATABASE
TABLES = (
    "memory_entries", "schema_memories", "schema_memory_cold",
    "schema_validation_reviews", "schema_memory_ops", "conversation_turns",
    "experiment_runs", "experiment_evaluations",
)
original_one_turn = runner.one_turn


def one_turn_with_script_failure_recovery(client, question, rung, session, folder, backend_pid):
    try:
        return original_one_turn(client, question, rung, session, folder, backend_pid)
    except requests.HTTPError as error:
        # A model turn may finish while its generated SQL fails on post-response execution.
        if error.response is None or error.response.status_code != 500 or "/api/chat/execute_code/" not in error.response.url:
            raise
        evidence = json.loads((folder / "evidence.json").read_text())
        state = json.loads((folder / "state.json").read_text())["state"]
        log = (folder / "backend.redacted.log").read_text()
        if (evidence["status"] != "completed" or evidence["session_id"] != session
                or evidence["question"] != rung["prompt"] or state.get("is_S_executed")
                or "Error during code execution:" not in log
                or not any(label in log for label in ("Parser Error:", "Catalog Error:", "Binder Error:"))):
            raise
        events = [json.loads(line) for line in (folder / "stream.jsonl").read_text().splitlines()]
        reply = next(event["text"] for event in reversed(events) if event.get("sender") == "assistant")
        if evidence["response"].strip() != reply.strip():
            raise
        attempt_path = folder / "attempt.json"
        attempt = json.loads(attempt_path.read_text())
        shutil.copy2(attempt_path, folder / "attempt.before_script_recovery.json")
        with runner.db() as connection:
            ops = connection.execute(
                "SELECT * FROM schema_memory_ops WHERE detail->>'session_id'=%s ORDER BY op_id", (session,)
            ).fetchall()
        runner.write(folder / "memory_ops.json", ops)
        attempt.update(
            server_status="completed", assistant_text=reply, judge_input=reply,
            conversation_turn_id=evidence["turn_id"], knowledge_memory_disabled_verified=True,
            schema_memory_enabled_verified=True, execution_error="generated_script_reexecution_failed",
        )
        runner.write(attempt_path, attempt)
        print(f"Recovered {question['id']} turn {rung['turn']} from its saved response after SQL failure.", flush=True)
        return attempt


runner.one_turn = one_turn_with_script_failure_recovery


def create_database():
    with psycopg.connect(
        host=runner.ENV["POSTGRES_HOST"],
        port=runner.ENV["POSTGRES_PORT"],
        dbname="postgres",
        user=runner.ENV["POSTGRES_USER"],
        password=runner.ENV["POSTGRES_PASSWORD"],
        connect_timeout=5,
        autocommit=True,
    ) as connection:
        if not connection.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DATABASE,)).fetchone():
            connection.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DATABASE)))


def initialize():
    receipt = OUT / "reset_receipt.json"
    if receipt.exists():
        recorded = json.loads(receipt.read_text())
        if recorded["database"] != DATABASE or recorded["after"] != dict.fromkeys(TABLES, 0):
            raise RuntimeError("Unexpected initial state receipt")
        return
    with runner.db() as connection:
        counts = {
            name: connection.execute(sql.SQL("SELECT count(*) AS count FROM {}").format(sql.Identifier(name)))
            .fetchone()["count"]
            for name in TABLES
        }
    if any(counts.values()):
        raise RuntimeError(f"v4 start requires empty experiment tables: {counts}")
    runner.snapshot(OUT / "initial_memory_snapshot.json")
    runner.write(receipt, {"time_utc": runner.now(), "database": DATABASE, "after": counts})
    print("Verified v4 starts with zero memories, reviews, conversations and evaluations.", flush=True)


def verify_inputs():
    previous_config = json.loads((ROOT / PLAN["protocol_source"] / "config.json").read_text())
    claude_version = subprocess.check_output([str(CLAUDE_BIN / "claude"), "--version"], text=True).strip()
    if claude_version != previous_config["judge_cli_version"]:
        raise RuntimeError(f"Claude CLI differs from v2: {claude_version}")
    for domain, expected in PLAN["data_sha256"].items():
        path = ROOT / "multiturn/datasets" / domain / f"{domain}.db"
        if runner.digest(path) != expected:
            raise RuntimeError(f"Pinned data changed: {domain}")
    for name in ("train_manifest.json", "manifest.json", "injection_order.json", "evaluation_order.json"):
        if runner.digest(OUT / name) != runner.digest(ROOT / PLAN["protocol_source"] / name):
            raise RuntimeError(f"v4 input differs from v2: {name}")
    manifest = json.loads((OUT / "manifest.json").read_text())
    if runner.digest(ROOT / "multiturn/eval_set.json") != manifest["source_sha256"]:
        raise RuntimeError("Benchmark source differs from pinned manifest")


def wait_for_backend(process):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("v4 backend exited during startup. Inspect backend.private.log.")
        try:
            if requests.get(runner.BASE + "/openapi.json", timeout=2).ok:
                return
        except requests.RequestException:
            pass
        time.sleep(1)
    raise RuntimeError("v4 backend startup timed out")


def main():
    os.umask(0o077)
    os.environ["PATH"] = os.pathsep.join((str(CLAUDE_BIN), os.environ["PATH"]))
    with (OUT / "launcher.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if (OUT / "completion_receipt.json").exists():
            print("v4 already complete.", flush=True)
            return
        verify_inputs()
        create_database()
        backend = start_backend()
        try:
            wait_for_backend(backend)
            initialize()
            for phase in ("inject", "eval"):
                if phase == "inject" and (OUT / "injection_complete.json").exists():
                    continue
                print(f"Starting v4 {phase}.", flush=True)
                sys.argv = [sys.argv[0], "--phase", phase, "--runs", "1"]
                runner.main()
        finally:
            if backend.poll() is None:
                backend.terminate()
                backend.wait(timeout=30)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        runner.write(OUT / "worker_error.json", {"time_utc": runner.now(), "error": runner.safe(str(error))})
        raise SystemExit(runner.safe(str(error))) from None
