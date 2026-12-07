"""Verify the completed v3 run, then run and verify v4."""
import csv
import fcntl
import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
V3 = OUT.parent / "o3_growing_memory_multiturn_v3"


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    temporary.replace(path)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def inspect_run(folder):
    completion = read(folder / "completion_receipt.json")
    status = read(folder / "status.json")
    injection = read(folder / "injection_complete.json")
    train_ids = read(folder / "injection_order.json")[0]["questions"]
    eval_ids = read(folder / "evaluation_order.json")[0]["questions"]
    require(status["phase"] == "complete" and completion["processed"] == 20, "Incomplete EVAL")
    require(injection["train_processed"] == 12 and len(train_ids) == 12, "Incomplete TRAIN")
    with (folder / "scores.csv").open(newline="") as stream:
        scores = {row["question_id"]: row for row in csv.DictReader(stream)}
    require(set(scores) == set(eval_ids) and len(scores) == 20, "EVAL scores differ from its manifest")
    expected = set()
    keys = set()
    for split, phase, questions in (("train", "injection", train_ids), ("eval", "evaluation", eval_ids)):
        for qid in questions:
            question = folder / phase / "run_01" / qid
            result = read(question / "result.json")
            require(result["question_id"] == qid and result["run"] == 1, f"Wrong result identity: {qid}")
            count = result["ladder_length"]
            if split == "eval":
                row = scores[qid]
                require(all(row[k] == str(result[k]) for k in row), f"Score differs from result: {qid}")
                if not result["censored"]:
                    count = result["turns_to_convergence"]
            for turn in range(1, count + 1):
                path = question / f"turn_{turn:02d}"
                expected.add(str(path.relative_to(folder)))
                keys.add((split, qid, turn))
                for filename in ("judge.json", "evaluation_record.json", "attempt.json", "memory_save.json"):
                    read(path / filename)
    audit = read(folder / "logging_audit.json")
    require(audit["phase"] == "complete", "Log audit is unfinished")
    require(audit["missing_files"] == 0 and all(not row["missing"] for row in audit["turns"]),
            "Log audit reports missing files")
    require({row["turn"] for row in audit["turns"]} == expected, "Log audit coverage differs from expected turns")
    with (folder / "pneuma_turns.jsonl").open() as stream:
        turns = Counter((row["split"], row["question"], row["turn"]) for row in map(json.loads, stream))
    require(set(turns) == keys and all(count == 1 for count in turns.values()), "Judged turn log coverage or duplicates")
    with (folder / "raw.jsonl").open() as stream:
        raw = {(row["question_id"], row["turn"]) for row in map(json.loads, stream)}
    require(raw == {(qid, turn) for _, qid, turn in keys}, "Raw request log coverage differs from expected turns")
    counts = []
    for filename in ("initial_memory_snapshot.json", "post_train_memory_snapshot.json", "final_memory_snapshot.json"):
        snapshot = read(folder / filename)
        count = snapshot["counts"]["schema_memories"]
        require(count == len(snapshot["schema_memories"]), f"Memory count differs from {filename}")
        counts.append(count)
    require(counts[0] == 0 < counts[1] <= counts[2], "Unexpected memory progression")
    require(counts[1] == injection["memory"]["schema_memories"] and
            counts[2] == completion["memory"]["schema_memories"], "Memory receipts differ from snapshots")
    require(sum(split == "train" for split, _, _ in keys) == 122, "TRAIN must cover 122 rungs")
    return {
        "phase": "passed", "train_questions": 12, "eval_questions": 20,
        "eval_correct": sum(row["censored"] == "False" for row in scores.values()),
        "eval_turns": sum(split == "eval" for split, _, _ in keys),
        "audited_turns": len(keys), "missing_log_files": 0,
        "schema_memories": dict(zip(("initial", "post_train", "final"), counts)),
    }


def main():
    os.umask(0o077)
    with (OUT / "handoff.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        stage = OUT / "handoff_status.json"
        save(stage, {"phase": "waiting_for_v3"})
        while not (V3 / "completion_receipt.json").exists():
            time.sleep(15)
        try:
            save(OUT / "v3_completion_audit.json", inspect_run(V3))
            save(stage, {"phase": "running_v4"})
            subprocess.run([sys.executable, "-B", "-u", str(OUT / "launch.py")], check=True)
            save(OUT / "completion_audit.json", inspect_run(OUT))
            save(stage, {"phase": "complete"})
        except Exception as error:
            save(stage, {"phase": "needs_attention", "error": str(error)})
            raise


if __name__ == "__main__":
    main()
