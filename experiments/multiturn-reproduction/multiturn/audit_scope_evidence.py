"""Audit saved scope and retrieval evidence. Reads artifacts and writes JSON to stdout."""

import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "Capstone-II_Group-2" / "results"
SMOKE = RESULTS / "schema_memory_c2_diagnostic_v1" / "smoke_02"


def read(path):
    return json.loads(path.read_text())


def inspect_turn(folder, evidence, known_records):
    records = evidence["memory_snapshot"]["schema_memories"]
    execution = evidence["execution_evidence"]
    # Search authored text only. The system prompt itself repeats all supplied IDs.
    authored = [evidence.get("response") or ""]
    for transcript in execution.get("planning_transcripts", []):
        authored.extend(
            json.dumps(message.get("content"), ensure_ascii=False)
            for message in transcript
            if message.get("role") == "assistant"
        )
    authored_text = "\n".join(authored)
    references = {
        memory_id: source_session
        for memory_id, source_session in known_records.items()
        if memory_id in authored_text or (source_session and source_session in authored_text)
    }
    ops_file = folder / "memory_ops.json"
    operations = None
    if ops_file.is_file():
        # The export includes all earlier operations in the session.
        started = datetime.fromisoformat(evidence["started_at"])
        ended = datetime.fromisoformat(evidence["ended_at"])
        operations = Counter(
            (op["memory_id"], op["detail"].get("score"))
            for op in read(ops_file)
            if op["op"] == "retrieve"
            and op["detail"].get("session_id") == evidence["session_id"]
            and started <= datetime.fromisoformat(op["created_at"]) <= ended
        )
    judge_file = folder / "judge.json"
    return {
        "turn": str(folder.relative_to(RESULTS)),
        "records": [
            {key: record[key] for key in ("memory_id", "source_session", "rank", "score", "fallback")}
            for record in records
        ],
        "retrieval_ops_agree": (
            operations == Counter((record["memory_id"], record["score"]) for record in records)
            if operations is not None
            else None
        ),
        "nonempty_used_memory_entries": bool(
            (execution.get("final_state") or {}).get("used_memory_entries")
        ),
        "authored_id_references": references,
        "judge_correct": read(judge_file)["correct"] if judge_file.is_file() else None,
    }


def inspect_session(folders):
    known_records = {}
    turns = []
    for folder in folders:
        evidence = read(folder / "evidence.json")
        records = evidence["memory_snapshot"]["schema_memories"]
        known_records.update(
            (record["memory_id"], record["source_session"]) for record in records
        )
        turns.append(inspect_turn(folder, evidence, known_records))
    return turns


def summarize(turns):
    records = [record for turn in turns for record in turn["records"]]
    return {
        "turns": len(turns),
        "turns_with_records": sum(bool(turn["records"]) for turn in turns),
        "retrieved_record_occurrences": len(records),
        "scored_record_occurrences": sum(type(record["score"]) in (float, int) for record in records),
        "fallback_record_occurrences": sum(record["fallback"] for record in records),
        "turns_with_retrieval_ops": sum(turn["retrieval_ops_agree"] is not None for turn in turns),
        "turns_where_retrieval_ops_disagree": sum(turn["retrieval_ops_agree"] is False for turn in turns),
        "turns_with_nonempty_used_memory_entries": sum(turn["nonempty_used_memory_entries"] for turn in turns),
        "turns_with_authored_id_references": sum(bool(turn["authored_id_references"]) for turn in turns),
        "turns_with_judge_correctness": sum(turn["judge_correct"] is not None for turn in turns),
    }


def inspect_repetition(repetition):
    runs = []
    for result_file in sorted((repetition / "evaluation").glob("run_*/*/result.json")):
        result = read(result_file)
        folders = sorted(path.parent for path in result_file.parent.glob("turn_*/evidence.json"))
        turns = inspect_session(folders)
        runs.append({
            "question_id": result["question_id"],
            "converged": not result["censored"],
            "turns": turns,
        })
    turns = [turn for run in runs for turn in run["turns"]]
    return {
        "question_runs": len(runs),
        "converged": sum(run["converged"] for run in runs),
        "runs_with_retrieval": sum(any(turn["records"] for turn in run["turns"]) for run in runs),
        "last_turn_correct": sum(run["turns"][-1]["judge_correct"] is True for run in runs),
        **summarize(turns),
    }, runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="Include every turn's record IDs and scores.")
    args = parser.parse_args()
    report = {}
    for condition, versions in (("growing_memory", (2, 3, 4)), ("no_memory", (1, 2, 3))):
        for version in versions:
            name = f"o3_{condition}_multiturn_v{version}"
            summary, runs = inspect_repetition(RESULTS / name)
            report[name] = summary
            if args.details:
                summary["runs"] = runs

    smoke_turns = [
        turn
        for condition in ("A", "C", "C2")
        for turn in inspect_session([SMOKE / condition / f"turn_{number}" for number in (1, 2)])
    ]
    report["marine_smoke"] = {
        **summarize(smoke_turns),
        "turns_with_records_detail": [turn for turn in smoke_turns if turn["records"]],
        "scope_check": read(SMOKE / "independent_scope_check.json"),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
