"""
Driver for the Pneuma vs Pneuma-with-memory evaluation.

  python run_eval.py --phase inject --system pneuma_mem            # fill memory from TRAIN, then freeze it
  python run_eval.py --phase eval   --system pneuma     --runs 3   # baseline
  python run_eval.py --phase eval   --system pneuma_mem --runs 3   # with frozen memory
  python run_eval.py --phase eval   --system dry_run               # pipeline test, no agent or API needed
  python run_eval.py --phase eval   --system pneuma --domains legal wildfire   # subset of domains

Results are appended to results/<system>.csv (one row per question x run) and
results/<system>_turns.jsonl (full per-turn log).

You must implement the two adapters marked TODO below (PneumaAdapter, PneumaMemAdapter).
"""
import argparse, csv, json, os, random, time
from judge import build_extraction_prompt, parse_extraction, judge_turn, gold_value


# ============================================================ data lakes
KRAMABENCH = os.environ.get("KRAMABENCH_DIR", "Kramabench")
DATA_LAKES = {d: os.path.join(KRAMABENCH, "data", d, "input")
              for d in ["archeology", "astronomy", "biomedical", "environment", "legal", "wildfire"]}
# Note: KramaBench spells the archaeology domain "archeology".


# ============================================================ agent adapters
class AgentAdapter:
    """One conversation session with the system under test."""
    def new_session(self, domain):
        """Start a fresh session pointed at the FULL data lake for this domain
        (DATA_LAKES[domain]), not only the question's data_sources."""
        raise NotImplementedError

    def send(self, prompt):
        """Send one user turn; return the agent's reply as text. If the system produces a
        state/SQL rather than a stated answer, execute it and include the result in the text."""
        raise NotImplementedError

    def end_session(self):
        pass


class PneumaAdapter(AgentAdapter):
    # TODO: wire to your Pneuma-Seeker instance (memory layer absent or disabled).
    def new_session(self, domain): raise NotImplementedError("Connect PneumaAdapter to Pneuma-Seeker")
    def send(self, prompt): raise NotImplementedError


class PneumaMemAdapter(AgentAdapter):
    # TODO: wire to Pneuma-with-memory.
    #   inject phase: memory WRITES enabled.
    #   eval phase:   memory READ-ONLY (frozen), unless you deliberately run an 'online' condition.
    def __init__(self, memory_writable): self.memory_writable = memory_writable
    def new_session(self, domain): raise NotImplementedError("Connect PneumaMemAdapter to your system")
    def send(self, prompt): raise NotImplementedError
    def freeze_memory(self): raise NotImplementedError("Snapshot / lock the memory store here")


class DryRunAdapter(AgentAdapter):
    """Fake agent for testing the pipeline: answers with the gold at a random turn, before
    that gives a wrong number or asks a question."""
    def __init__(self, questions): self.q = {q["id"]: q for q in questions}
    def start(self, qid): self.cur, self.turn, self.hit = self.q[qid], 0, random.randint(1, len(self.q[qid]["rungs"]))
    def new_session(self, domain): pass
    def send(self, prompt):
        self.turn += 1
        if self.turn >= self.hit:
            return f"The answer is {json.dumps(gold_value(self.cur['acceptance']), ensure_ascii=False)}."
        return random.choice(["Could you clarify which dataset you mean?", "I think the answer is 123456789."])


# ============================================================ judge LLM
def make_judge(dry_run):
    if dry_run:
        def call(prompt):  # crude stand-in: pull the text after "The answer is"
            reply = prompt.split("<<<")[1].split(">>>")[0].strip()
            if reply.startswith("The answer is"):
                return json.dumps({"committed": True, "final_answer": json.loads(reply[14:-1]), "is_percent": False, "reason": "dry run"})
            if "123456789" in reply:
                return json.dumps({"committed": True, "final_answer": 123456789, "is_percent": False, "reason": "dry run"})
            return json.dumps({"committed": False, "final_answer": None, "is_percent": False, "reason": "dry run"})
        return call
    import anthropic  # pip install anthropic ; needs ANTHROPIC_API_KEY
    client = anthropic.Anthropic()
    model = os.environ.get("JUDGE_MODEL", "claude-sonnet-4-6")  # pin one model for ALL runs
    def call(prompt):
        r = client.messages.create(model=model, max_tokens=400, temperature=0,
                                   messages=[{"role": "user", "content": prompt}])
        return r.content[0].text
    return call


# ============================================================ run one question
def run_question(q, agent, judge_llm, stop_early=True):
    spec, final_q, log = q["acceptance"], q["rungs"][-1]["prompt"], []
    if isinstance(agent, DryRunAdapter): agent.start(q["id"])
    agent.new_session(q["domain"])
    converged_at = None
    try:
        for r in q["rungs"]:
            t0 = time.time()
            reply = agent.send(r["prompt"])
            ext = parse_extraction(judge_llm(build_extraction_prompt(final_q, reply, spec)))
            stop, correct, committed = judge_turn(ext, spec)
            log.append({"turn": r["turn"], "prompt": r["prompt"], "reply": reply, "committed": committed,
                        "correct": correct, "extracted": ext.get("final_answer"), "seconds": round(time.time() - t0, 2)})
            if stop and converged_at is None:
                converged_at = r["turn"]
                if stop_early: break
    finally:
        agent.end_session()
    n = len(q["rungs"])
    return {"turns": converged_at or n + 1, "censored": converged_at is None,
            "wrong_commits": sum(1 for x in log if x["committed"] and not x["correct"]),
            "final_correct": int(log[-1]["correct"]) if len(log) == n else "", "log": log}


# ============================================================ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["inject", "eval"], required=True)
    ap.add_argument("--system", choices=["pneuma", "pneuma_mem", "dry_run"], required=True)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--only", nargs="*", help="question ids to run (default: whole split)")
    ap.add_argument("--domains", nargs="*", choices=sorted(DATA_LAKES), help="restrict to these domains (default: all six)")
    ap.add_argument("--data", default="eval_set.json")
    a = ap.parse_args()

    qs = json.load(open(a.data))["questions"]
    split = "train" if a.phase == "inject" else "eval"
    qs = [q for q in qs if q["split"] == split and (not a.only or q["id"] in a.only)
          and (not a.domains or q["domain"] in a.domains)]

    dry = a.system == "dry_run"
    agent = {"pneuma": lambda: PneumaAdapter(),
             "pneuma_mem": lambda: PneumaMemAdapter(memory_writable=(a.phase == "inject")),
             "dry_run": lambda: DryRunAdapter(qs)}[a.system]()
    judge_llm = make_judge(dry)

    if a.phase == "inject":
        if a.system != "pneuma_mem" and not dry:
            raise SystemExit("inject phase is only for pneuma_mem")
        for q in qs:   # play every TRAIN ladder to the END so memory sees every clarification
            res = run_question(q, agent, judge_llm, stop_early=False)
            print(f"[inject] {q['id']}: first correct at turn {res['turns']}")
        if not dry: agent.freeze_memory()
        print("Memory injected from", len(qs), "train questions and frozen.")
        return

    os.makedirs("results", exist_ok=True)
    csv_path, log_path = f"results/{a.system}.csv", f"results/{a.system}_turns.jsonl"
    new = not os.path.exists(csv_path)
    with open(csv_path, "a", newline="") as f, open(log_path, "a") as lf:
        w = csv.writer(f)
        if new:
            w.writerow(["question_id", "domain", "transfer", "run", "turns_to_convergence", "censored", "wrong_commits", "ladder_length"])
        for run in range(1, a.runs + 1):
            for q in qs:
                res = run_question(q, agent, judge_llm, stop_early=True)
                w.writerow([q["id"], q["domain"], q["transfer"], run, res["turns"], res["censored"], res["wrong_commits"], len(q["rungs"])])
                lf.write(json.dumps({"system": a.system, "run": run, "id": q["id"], **res}, ensure_ascii=False) + "\n")
                print(f"[eval/{a.system}] run {run} {q['id']}: turns={res['turns']}{' (censored)' if res['censored'] else ''}")


if __name__ == "__main__":
    main()
