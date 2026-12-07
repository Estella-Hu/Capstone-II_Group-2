# Pneuma memory-layer evaluation set

This set tests whether a memory layer lets Pneuma-Seeker reach a correct answer in fewer user turns. It uses the KramaBench **archaeology** (12) and **environment** (20) questions, the same workload as the Pneuma CIDR '26 evaluation. Each question is a *ladder* of 10–11 prompts. Every prompt asks the full question, starting vague and getting more explicit. You count how many prompts each system needs before its answer is acceptable.

## Files

| File | What it is |
|---|---|
| `eval_set.json` | Everything the harness needs: questions, split, ladders, gold answers, acceptance specs, memory items. |
| `pneuma_memory_eval_set.xlsx` | The same content for reading and review. It also has the per-question floors (best-case savings) and a results template. |
| `judge.py` | Stop condition: an LLM extraction prompt plus a deterministic answer matcher. `python judge.py` runs a self-test. |
| `run_eval.py` | Driver for the memory-injection and evaluation runs. You plug your two systems into it. |
| `analyze.py` | Paired comparison of the two systems' results. |

## 1. Setup

```bash
# Data: KramaBench at the commit the set was built from
git clone https://github.com/mitdbg/Kramabench.git
cd Kramabench && git checkout b2e0d77540263f8b6119f977fe79a8c4386b5a02 && cd ..

pip install anthropic pandas scipy      # anthropic is only needed for the judge LLM
export ANTHROPIC_API_KEY=...             # for the judge
export JUDGE_MODEL=claude-sonnet-4-6     # optional; pin ONE model for all runs

python judge.py                          # should print: self-test passed
```

The data lakes are `Kramabench/data/archeology/input/` (5 files) and `Kramabench/data/environment/input/` (37 files).

## 2. Multi-file questions: what the agent gets access to

Many questions need several files. For example, environment-hard-14 joins yearly testing files with four rainfall files, and environment-hard-10 joins the EJ file, the 2023 testing file and a beach datasheet. Each question lists the files it needs in `data_sources`.

Do not give the agent only those files. Point both systems at the **whole data lake for the question's domain**, as Pneuma's paper does. Finding the right files is part of the task, and it is one of the things memory is supposed to help with. The `data_sources` list is for checking and debugging only.

## 3. Connect your systems

Open `run_eval.py` and implement the two adapters marked `TODO`:

- **`PneumaAdapter`** is the baseline: Pneuma-Seeker with no memory.
- **`PneumaMemAdapter`** is your system. It takes `memory_writable`, which is True during injection and False (frozen) during evaluation. It also needs a `freeze_memory()` method.

Each adapter needs three methods:

- `new_session(domain)` starts a fresh conversation on that domain's data lake.
- `send(prompt)` returns the agent's reply as text.
- `end_session()` closes the conversation.

If a turn produces a state or SQL rather than a stated answer, **execute it inside `send()`** and include the result in the returned text. The judge can only grade what it can read.

Test the plumbing first. This runs everything with a fake agent and needs no API key:

```bash
python run_eval.py --phase inject --system dry_run
python run_eval.py --phase eval   --system dry_run
```

## 4. Run the experiment

```bash
# (a) Inject memory: plays all 12 TRAIN ladders to the end, then freezes memory
python run_eval.py --phase inject --system pneuma_mem

# (b) Evaluate both systems on the 20 EVAL questions, 3 runs each (LLM outputs vary)
python run_eval.py --phase eval --system pneuma     --runs 3
python run_eval.py --phase eval --system pneuma_mem --runs 3

# (c) Compare
python analyze.py
```

Use `--only <question-id> ...` to run a subset, for example while debugging one ladder.

**What happens per evaluation question:**

1. A new session starts.
2. Prompts are sent one at a time, in the same session.
3. After each reply, the judge (a) extracts the single answer the agent committed to, then (b) matches it against the acceptance spec.
4. The run stops at the first committed and correct answer. That prompt number is `turns_to_convergence`.
5. If no prompt succeeds, the result is censored and recorded as ladder length + 1.

A reply that asks a clarifying question counts as not converged, and the next, clearer prompt is sent.

**Outputs:**

- `results/<system>.csv` has one row per question per run: turns, whether it was censored, wrong commits, and ladder length.
- `results/<system>_turns.jsonl` is the full per-turn log: prompts, replies, extracted answers, timing.

## 5. Controls worth running

1. **Empty memory.** Run `pneuma_mem` with memory cleared, and save its results under a different name. It should match `pneuma`. If it doesn't, the memory machinery itself is changing behaviour.
2. **Cross-domain.** Inject only archaeology TRAIN, evaluate environment EVAL (and the reverse). Savings should shrink.
3. **Online memory (optional).** Let memory keep writing during evaluation. Report this separately, because then question order matters.

## 6. Reading the results

`analyze.py` prints per-question turns for each system, the saving (baseline minus memory), the averages by transfer label, and a paired Wilcoxon signed-rank test.

The transfer labels:

| Label | Questions | What to expect |
|---|---|---|
| High | 13 | Clear savings. |
| Partial | 2 | Small savings. |
| Control | 2 | About zero; memory should neither help nor hurt. |
| Conflict | 3 | Possible *losses*. Here a remembered rule is wrong for the new question. |

For the Conflict questions, `wrong_commits` shows whether memory misled the agent.

The Split sheet in the workbook gives each question's theoretical best-case saving (2.5 turns on average, 3 for High), which you can compare against. With 20 questions statistical power is limited, so report per-question results and effect sizes alongside the p-value.

## 7. Known issues: fix before reporting

- **Two gold answers don't reproduce.** For **archeology-hard-1** (train) and **archeology-hard-2** (eval), the KramaBench reference scripts give different values on the current data:
  - hard-1: 8615.3619 vs 8577.5298
  - hard-2: 37.95 vs 38.42

  For now the matcher accepts both. Re-derive the correct value and edit `acceptance.value` in `eval_set.json`.
- **Some question wording disagrees with the reference solutions.** Examples are the `< 104` vs `<= 104` threshold, hard-5's Malta filter, hard-9's tie rule, and hard-19's True/False polarity. The ladders follow the reference solutions, since those produced the golds. Each case is noted in the `notes` field.
- **The ladder prompts are hand-written.** Have someone who knows the domain read a sample, especially the Conflict questions, before you rely on them in a paper.
