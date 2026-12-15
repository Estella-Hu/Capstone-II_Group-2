# Pneuma memory-layer evaluation set

This set tests whether a memory layer lets Pneuma-Seeker reach a correct answer in fewer user turns. It covers all **six KramaBench domains**: archeology, astronomy, biomedical, environment, legal and wildfire.

Each question is a *ladder* of 10–11 prompts. Every prompt asks the full question, starting vague and getting more explicit. You count how many prompts each system needs before its answer is acceptable.

## Size

| Domain | Train | Eval | Notes |
|---|---|---|---|
| archeology | 5 | 7 | |
| astronomy | 5 | 7 | |
| biomedical | 4 | 5 | |
| environment | 7 | 13 | |
| legal | 12 | 18 | |
| wildfire | 7 | 11 | 3 questions excluded (data files missing) |
| **Total** | **40** | **61** | 101 questions, 1,016 prompts |

The excluded questions are wildfire-hard-17, hard-19 and hard-21. Their inputs (`noaa_wildfires_sylvia.csv`, `WeatherEvents_Jan2016-Dec2022.csv`, `ZHVI.csv`) are not in the KramaBench data lake, so they can't be answered. They are listed under `excluded` in `eval_set.json`.

Each evaluation question has a transfer label for how much memory should help:

| Label | Count | Meaning |
|---|---|---|
| High | 41 | Most memory-suppliable details apply. |
| Partial | 9 | Little transfers, often just the file format. |
| Control | 5 | Memory should neither help nor hurt. |
| Conflict | 6 | A remembered rule gives the WRONG answer here. |

The six Conflict questions are archeology-hard-5, environment-easy-4, environment-easy-6, legal-hard-16, wildfire-hard-10 and wildfire-hard-14.

Memory items are domain-scoped, with prefixes AM, AS, BM, EM, LM and WM (47 in total). The Memory_Items sheet lists what each one should capture and which questions teach, use or conflict with it.

## Files

| File | What it is |
|---|---|
| `eval_set.json` | Everything the harness needs: questions, split, ladders, gold answers, acceptance specs, memory items, excluded questions. |
| `pneuma_memory_eval_set.xlsx` | The same content for review. Includes per-question and per-domain best-case savings, acceptance rules, memory items and a results template. |
| `judge.py` | Stop condition: an LLM extraction prompt plus a deterministic answer matcher. `python judge.py` runs a self-test. |
| `run_eval.py` | Driver for memory injection and evaluation. You plug your two systems into it. |
| `analyze.py` | Paired comparison of the two systems, broken down by transfer label and by domain. |

## 1. Setup

```bash
# Data: KramaBench at the commit the set was built from
git clone https://github.com/mitdbg/Kramabench.git
cd Kramabench && git checkout b2e0d77540263f8b6119f977fe79a8c4386b5a02 && cd ..
export KRAMABENCH_DIR=$PWD/Kramabench    # run_eval.py uses this to find the data lakes

pip install anthropic pandas scipy        # anthropic is only needed for the judge LLM
export ANTHROPIC_API_KEY=...
export JUDGE_MODEL=claude-sonnet-4-6      # optional; pin ONE model for all runs

python judge.py                           # should print: self-test passed: 101 golds + 60 variant cases
```

The data lakes are in `Kramabench/data/<domain>/input/`. Astronomy is large (about 490 MB), and some of its questions need `skyfield`, `cdflib`, `statsmodels` or an NRLMSISE-00 implementation inside the agent's sandbox.

## 2. Multi-file questions: what the agent gets access to

Many questions need several files. Point both systems at the **whole data lake for the question's domain**, available as `DATA_LAKES[domain]` in `run_eval.py`. Don't give them only the files a question needs. Finding the right files is part of the task, and memory is supposed to help with it. Each question's `data_sources` list is for checking and debugging only.

## 3. Connect your systems

Implement the two adapters marked `TODO` in `run_eval.py`:

- **`PneumaAdapter`** is the baseline, with no memory.
- **`PneumaMemAdapter`** is your system. It takes `memory_writable` (True while injecting, False while evaluating) and needs a `freeze_memory()` method.

Each adapter needs three methods:

- `new_session(domain)` starts a fresh conversation on that domain's data lake.
- `send(prompt)` returns the agent's reply as text. If the system produces SQL or a state rather than an answer, execute it inside `send()` and include the result, because the judge can only grade what it can read.
- `end_session()` closes the conversation.

Check the plumbing first with a fake agent. This needs no API key:

```bash
python run_eval.py --phase inject --system dry_run
python run_eval.py --phase eval   --system dry_run
```

## 4. Run the experiment

```bash
# (a) Inject memory: plays all 40 TRAIN ladders to the end, then freezes memory
python run_eval.py --phase inject --system pneuma_mem

# (b) Evaluate both systems on the 61 EVAL questions, 3 runs each
python run_eval.py --phase eval --system pneuma     --runs 3
python run_eval.py --phase eval --system pneuma_mem --runs 3

# (c) Compare
python analyze.py
```

Useful options:

- `--domains legal wildfire` runs a subset of domains.
- `--only <question-id> ...` runs individual questions.

**Per evaluation question:**

1. A new session starts.
2. Prompts are sent one at a time in the same session.
3. After each reply, the judge (a) extracts the single answer the agent committed to, then (b) matches it to the acceptance spec.
4. The run stops at the first committed and correct answer. That prompt number is `turns_to_convergence`.
5. If no prompt succeeds, the result is censored and recorded as ladder length + 1.

A reply that asks a clarifying question counts as not converged, and the next prompt is sent.

**Outputs:**

- `results/<system>.csv`: one row per question per run, with domain, transfer label, turns, censored flag, wrong commits and ladder length.
- `results/<system>_turns.jsonl`: the full per-turn log.

## 5. What counts as a correct answer

| Type | Accepted when |
|---|---|
| numeric | It rounds to the gold at the stated precision: decimals (`5.14`), significant figures (`7.95e-13`), or rounding to thousands (`91000`). Percent questions also accept the fraction form. |
| integer | Exact match. |
| string | Case-, accent- and punctuation-insensitive, plus listed aliases. For example, metro area names are accepted with or without the "Metropolitan Statistical Area" suffix. |
| list | Same items in any order, nothing extra and nothing missing. |
| boolean | True/False. The extractor maps "Yes/No" wording using each question's `meaning` field. |
| composite | Several parts in a fixed order, each checked by its own rule. Examples: `[variable, correlation]`, `[chi2, p-value]`, period plus two year lists, `[area, year]`, two yes/no findings. |

## 6. Controls worth running

1. **Empty memory.** Run `pneuma_mem` with memory cleared. It should match `pneuma`.
2. **Cross-domain.** Inject one domain's TRAIN questions and evaluate a different domain, for example `--phase inject --domains legal`, then `--phase eval --domains wildfire`. Memory items are domain-specific, so savings should mostly vanish.
3. **Online memory (optional).** Let memory keep writing during evaluation. Report it separately, because question order then matters.

## 7. Reading the results

`analyze.py` prints:

- per-question turns for each system,
- the saving (baseline minus memory),
- averages by transfer label and by domain,
- a paired Wilcoxon signed-rank test.

The Split sheet gives each question's best-case saving, implied by the prompt wording. It averages 2.3 turns overall: 2.9 for High, 1.4 for Partial, 0 for Control and 1.5 for Conflict. For Conflict questions, check `wrong_commits` to see whether memory misled the agent.

## 8. Known issues: fix before reporting

- **Golds not re-verified here (9 questions).** Either the reference solution gives a different value, or the reference script would not run in this environment:
  - archeology-hard-1 and hard-2
  - astronomy-hard-7 and hard-11
  - legal-hard-1, hard-2, hard-14 and hard-30
  - wildfire-hard-20

  They're marked "NO, re-derive" on the Acceptance sheet and `gold_verified: false` in the JSON. Re-derive these golds with your own pipeline.
- **Question wording vs reference solutions.** Where the original text and the reference solution disagree, the ladders follow the reference, since it produced the gold. Each case is noted in `notes`. Examples:
  - the 104 Enterococcus threshold
  - astronomy-easy-3's altitude band: 400–450 km, not the 450–500 km the original text gives
  - biomedical-easy-6's age cut-off: ≥ 70
  - hard-9's tie rule
  - hard-19's True/False polarity
- **Session dependence.** In the astronomy, biomedical, legal and wildfire ladders, later prompts sometimes refer back to earlier ones ("that file", "those rows"). They are meant to be sent in one session, which is the main protocol. The archeology and environment ladders are standalone at every prompt. If you want to run the fresh-session-per-prompt variant on the new domains, those prompts need rewriting first.
- **Open-ended golds.** wildfire-hard-18 (a causal conclusion) and wildfire-hard-12 (a fuzzy "has it shifted" judgment) are kept in TRAIN, so their fuzziness doesn't affect when evaluation stops.
- **Hand-written prompts.** Have a domain expert read a sample, especially the Conflict and astronomy ladders, before relying on them in a paper.
