# Scoring method (harness/score.py)

> Chinese version: [../docs/zh/scoring.zh.md](../docs/zh/scoring.zh.md)

Source: KramaBench official evaluation code https://github.com/mitdbg/Kramabench, commit `b2e0d77540263f8b6119f977fe79a8c4386b5a02` (2026-07-24). No LICENSE file was found in the official repo; the metric logic is copied here, so take care if the repo is made public.

| answer_type | Official metric | Criterion for correct | Source |
|---|---|---|---|
| numeric_exact (28 questions) | success | Equal; or relative error <1e-6; or absolute difference <1e-6; or difference < order of magnitude×1e-4; `%` is stripped before numeric comparison | Official |
| string_exact (17) | success | Equal after stripping whitespace and lowercasing | Official |
| list_exact (5) | f1 / precision / recall | **f1 == 1.0** counts as correct (case-insensitive, numeric tolerance 1e-6) | Metric official, the pass threshold is set by us |
| string_approximate (7) | llm_paraphrase | few-shot judge + **gpt-5-mini** answers yes | Official |
| numeric_approximate (6) | MAE / MSE / rae_score (=1/(1+relative error)) | **Relative error ≤ 1%** (≈ rae_score ≥ 0.990), continuous metrics are also kept | Official gives only continuous scores, the threshold is set by us (confirmed by the human) |

The numbers are the distribution over the 63 questions of legal+environment+wildfire.

## What we added ourselves (must be explained in the report)
1. **Answer extraction**: the official code expects the system to return JSON `{"answer": ...}`, but Pneuma returns free text, so `gpt-4.1-mini` (temperature 0) is used for extraction. **For every question we save the raw reply before extraction, `raw_response`, and the extraction result, `extracted`**, to make manual checking of extraction errors easy. The extraction model has an error rate, so spot-check samples after batch runs.
2. If no answer can be extracted (null), it is treated as wrong.
3. Difference from the initial draft of `CLAUDE.md`: numeric_exact uses the official tolerance (one ten-thousandth) rather than "round to the number of decimal places"; so accuracy may be slightly higher than under the draft rule.

## Known details
- The official code strips `%` from percentage strings before comparing: `"38.42%"` equals `38.42`, not 0.3842. If a question is answered in decimal form, mind the convention.
- One string_exact question has a list as its gold answer, and the official success takes the `predicted == target` branch.
- Unit tests: `python -m pytest harness/test_score.py -q` (10 tests, extractor and judge use mocks, no API calls).
- Real LLM verification (smoke question): extraction gave 758, gold answer 52 -> scored wrong (correct).

## Token logging (harness/client.py)
The backend log writes an OVERALL line per component each turn: one each for the Conductor and Materializer; the client adds them and keeps the per-component breakdown. Single-question smoke test: Conductor 37,912 / 9,157, Materializer 5,170 / 700, total 43,082 / 9,857. The OpenAI dashboard at the time showed only 37,912 input; whether the Materializer part is counted, and whether other calls such as Context Extraction are in the log, are both (unverified) and need further reconciliation.
