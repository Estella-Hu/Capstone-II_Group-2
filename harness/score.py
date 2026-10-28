"""Score Pneuma's replies using KramaBench's official rules.

Source: https://github.com/mitdbg/Kramabench  commit b2e0d77540263f8b6119f977fe79a8c4386b5a02
  - benchmark/metrics.py            : Success / F1 / Precision / Recall / RAEScore / MAE / MSE (logic copied as-is, only dropping unrelated dependencies and type annotations)
  - benchmark/fixtures/answer_type_fixtures.json : mapping from answer_type to metrics
  - benchmark/llm_tools/prompts.py  : paraphrase judge prompt for string_approximate (see kramabench_paraphrase_prompt.json)
  - official judge model: gpt-5-mini

Parts we added ourselves (not in the official code; all must be stated in the report):
  1. extract_answer: the official code expects the system to return JSON {"answer": ...}, but Pneuma returns free text, so one LLM call is used to extract it.
  2. numeric_approximate correct/incorrect: the official code only gives a continuous score; here we take relative error <= 1% (equivalent to rae_score >= 0.990), while keeping the raw continuous metrics.
  3. list_exact / list correct/incorrect: f1 == 1.0.
"""
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
# Support the existing `python harness/run_single_turn.py` entrypoint.
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))
EXTRACT_MODEL = "gpt-4.1-mini"  # answer-extraction model (cheap, different from the agent's o4-mini)
JUDGE_MODEL = "gpt-5-mini"  # official judge model
NUMERIC_APPROX_REL_TOL = 0.01  # our own numeric_approximate threshold (confirmed by a human)


# ---------------------------------------------------------------- Official metrics (copied as-is)
def str_to_float(num_string: str) -> float:
    if num_string.endswith("%"):
        return float(num_string.strip("%")) / 100
    return float(num_string)


def try_convert_to_number(value):
    """Try to convert string to number, return original if not possible"""
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            cleaned_value = value.strip()
            if cleaned_value.endswith("%"):
                cleaned_value = cleaned_value[:-1].strip()
            return str_to_float(cleaned_value)
        except (ValueError, TypeError):
            return value
    return value


def metric_success(predicted, target) -> float:
    if predicted is None:
        return 0
    try:
        predicted_num = try_convert_to_number(predicted)
        target_num = try_convert_to_number(target)
        if isinstance(predicted_num, (int, float)) and isinstance(target_num, (int, float)):
            if predicted_num == target_num:
                return 1
            if isinstance(target_num, float) or isinstance(predicted_num, float):
                if target_num == 0:
                    return int(abs(predicted_num) < 1e-6)
                rea = abs(predicted_num - target_num) / abs(target_num)
                abs_diff = abs(predicted_num - target_num)
                larger_magnitude = max(abs(predicted_num), abs(target_num))
                is_approx_equal = (
                    rea < 1e-6
                    or abs_diff < 1e-6
                    or (abs_diff < larger_magnitude * 1e-4)
                )
                return int(is_approx_equal)
            else:
                return 0
        elif isinstance(target, str) and isinstance(predicted, str):
            return int(predicted.strip().lower() == target.strip().lower())
        elif isinstance(target, str) and isinstance(predicted, (float, int)):
            raise ValueError("TypeError: Success Metric: unsupported argument types!")
        else:
            return int(predicted == target)
    except Exception as e:
        logging.warning(f"Success Metric defaults to 0 because of following exception: {e}")
    return 0


def _norm_list(predicted, target):
    if isinstance(predicted, list) and isinstance(target, str):
        target = json.loads(target)
    return predicted, target


def _tp(predicted, target):
    normalize = lambda s: s.strip().lower()
    true_positives = set()
    target_set = set(target)
    for p in predicted:
        if isinstance(p, str):
            p = normalize(p)
            for t in target_set:
                if isinstance(t, str) and p == normalize(t):
                    true_positives.add(p)
                    break
        elif isinstance(p, (float, int)):
            for t in target_set:
                if isinstance(t, (float, int)) and abs(p - t) / abs(t) < 0.000001:
                    true_positives.add(p)
                    break
    return true_positives, target_set


def metric_precision(predicted, target) -> float:
    predicted, target = _norm_list(predicted, target)
    if isinstance(predicted, list) and isinstance(target, list):
        tp, _ = _tp(predicted, target)
        return len(tp) / len(predicted) if predicted else 0.0
    return 0.0


def metric_recall(predicted, target) -> float:
    predicted, target = _norm_list(predicted, target)
    if isinstance(predicted, list) and isinstance(target, list):
        tp, target_set = _tp(predicted, target)
        return len(tp) / len(target_set) if predicted else 0.0
    return 0.0


def metric_f1(predicted, target) -> float:
    try:
        if isinstance(predicted, list) and isinstance(target, str):
            target = json.loads(target)
        if isinstance(predicted, str) and isinstance(target, list):
            try:
                predicted = json.loads(predicted)
            except json.JSONDecodeError:
                try:
                    predicted = eval(predicted)  # the official implementation does this; the input is text we extracted ourselves
                except Exception:
                    predicted = [i.strip() for i in predicted.split(",") if i.strip()]
        if isinstance(predicted, str) and isinstance(target, str):
            return 1.0 if predicted.strip().lower() == target.strip().lower() else 0.0
        if len(target) == 0:
            return float(len(predicted) == 0)
        matched_predicted: set = set()
        recall_cnt = 0
        for t in target:
            found = False
            for j, p in enumerate(predicted):
                if isinstance(t, str):
                    if t.strip().lower() == str(p).strip().lower():
                        found = True
                        matched_predicted.add(j)
                        break
                elif isinstance(t, (float, int)):
                    if isinstance(p, (float, int)):
                        pp = p
                    elif isinstance(p, str):
                        try:
                            pp = str_to_float(p)
                        except Exception:
                            continue
                    else:
                        continue
                    denom = max(abs(t), 1e-12)
                    if abs(pp - t) / denom < 1e-6:
                        found = True
                        matched_predicted.add(j)
                        break
                else:
                    if p == t:
                        found = True
                        matched_predicted.add(j)
                        break
            if found:
                recall_cnt += 1
        recall = recall_cnt / len(target)
        precision = (len(matched_predicted) / len(predicted)) if predicted else 0.0
        if precision + recall == 0:
            return 0.0
        return 2 * precision * recall / (precision + recall)
    except Exception as e:
        logging.error(f"F1 Metric defaults to 0 because of following error: {e}")
        return 0.0


def _to_float(x):
    return str_to_float(x) if isinstance(x, str) else x


def metric_rae_score(predicted, target):
    try:
        p, t = _to_float(predicted), _to_float(target)
        return 1 / (1 + abs(p - t) / abs(t))
    except Exception:
        return 0.0


def metric_mae(predicted, target):
    try:
        return abs(_to_float(predicted) - _to_float(target))
    except Exception:
        return None


def metric_mse(predicted, target):
    try:
        d = _to_float(predicted) - _to_float(target)
        return d * d
    except Exception:
        return None


# ---------------------------------------------------------------- LLM part (injectable, for easy unit testing)
def _scoring_setting(name, default=None):
    """Research settings never come from the normal application's .env."""
    from dotenv import dotenv_values
    path = Path(os.getenv("RESEARCH_ENV_FILE", str(HERE.parent / "research" / ".env")))
    values = dotenv_values(path) if path.exists() else {}
    return os.getenv(name, values.get(name) or default)


def _scoring_provider():
    provider = _scoring_setting("SCORING_PROVIDER", "openai_api")
    if provider not in {"openai_api", "codex_cli", "claude_cli"}:
        raise ValueError(f"Unsupported SCORING_PROVIDER: {provider}")
    return provider


def _client():
    import openai

    key = None
    for line in (HERE.parent / "pneuma-seeker" / ".env").read_text().splitlines():
        if line.startswith("OPENAI_API_KEY="):
            key = line.split("=", 1)[1].strip()
    return openai.OpenAI(api_key=key)


_EXTRACT_SYS = (
    "You extract the final answer from an assistant's reply to a data question. "
    "Return ONLY JSON of the form {\"answer\": <value>}. "
    "Rules: copy the value stated in the reply; never compute or correct it. "
    "If the expected type is number, answer is a JSON number (strip units, thousands separators; "
    "a percentage like 38.42% -> 38.42 unless the question asks for a fraction). "
    "If string, answer is a short JSON string (just the entity/value, no sentence). "
    "If list, answer is a JSON array of items. "
    "If the reply gives no definite answer, use {\"answer\": null}."
)


def extract_answer(question: str, response_text: str, expected_type: str) -> tuple[Any, dict]:
    """Use one LLM call to turn a free-text reply into the official expected {"answer": ...}. Returns (answer, token usage)."""
    if _scoring_provider() != "openai_api":
        from backend.cli_llm import complete
        text, usage = complete(_scoring_provider(), [
            {"role": "system", "content": _EXTRACT_SYS},
            {"role": "user", "content": f"Question: {question}\nExpected type: {expected_type}\n\nReply:\n{response_text}"},
        ], model=_scoring_setting("SCORING_CLI_MODEL") or None, json_mode=True)
        return json.loads(text).get("answer"), usage
    r = _client().chat.completions.create(
        model=EXTRACT_MODEL,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _EXTRACT_SYS},
            {"role": "user", "content": f"Question: {question}\nExpected type: {expected_type}\n\nReply:\n{response_text}"},
        ],
    )
    usage = {"input": r.usage.prompt_tokens, "output": r.usage.completion_tokens}
    try:
        return json.loads(r.choices[0].message.content).get("answer"), usage
    except Exception:
        return None, usage


def judge_paraphrase(system_answer: str, reference: str) -> tuple[bool | None, dict]:
    """Official llm_paraphrase: the official few-shot prompt + gpt-5-mini, judging whether the meanings are the same."""
    shots = json.loads((HERE / "kramabench_paraphrase_prompt.json").read_text())
    messages = [{"role": m["role"], "content": m["content"]} for m in shots]
    messages.append({"role": "user", "content": f'A:"{system_answer}"; B:"{reference}"'})
    if _scoring_provider() != "openai_api":
        from backend.cli_llm import complete
        ans, usage = complete(_scoring_provider(), messages,
                              model=_scoring_setting("SCORING_CLI_MODEL") or None)
        normalized = ans.strip().lower().rstrip(".")
        return ({"yes": True, "no": False}.get(normalized), usage)
    r = _client().chat.completions.create(model=JUDGE_MODEL, messages=messages)
    usage = {"input": r.usage.prompt_tokens, "output": r.usage.completion_tokens}
    ans = r.choices[0].message.content or ""
    if "yes" in ans or "Yes" in ans or "YES" in ans:  # the official parsing method
        return True, usage
    if "no" in ans or "No" in ans or "NO" in ans:
        return False, usage
    return None, usage


# ---------------------------------------------------------------- Scoring entry point
def expected_type(item: dict) -> str:
    a = item["answer"]
    return "list" if isinstance(a, list) or item["answer_type"].startswith("list") else (
        "number" if isinstance(a, (int, float)) and not isinstance(a, bool) else "string")


def score_item(
    item: dict,
    response_text: str,
    extractor: Callable[[str, str, str], tuple[Any, dict]] = extract_answer,
    judge: Callable[[str, str], tuple[bool | None, dict]] = judge_paraphrase,
) -> dict:
    """item is a KramaBench question dict (id/query/answer/answer_type). Returns a dict containing correct and the raw metrics.

    Saves the raw reply before extraction (response_text) and the extraction result (extracted), so extraction errors can be checked manually.
    """
    at, target = item["answer_type"], item["answer"]
    extracted, ex_usage = extractor(item["query"], response_text, expected_type(item))
    out = {"id": item["id"], "answer_type": at, "target": target, "extracted": extracted,
           "raw_response": response_text, "metrics": {}, "extract_usage": ex_usage}
    if extracted is None:
        out["correct"] = False
        return out
    m = out["metrics"]
    if at in ("numeric_exact", "string_exact"):
        m["success"] = metric_success(extracted, target)
        out["correct"] = m["success"] == 1
    elif at == "list_exact":
        m["f1"] = metric_f1(extracted, target)
        m["precision"] = metric_precision(extracted, target)
        m["recall"] = metric_recall(extracted, target)
        out["correct"] = m["f1"] == 1.0
    elif at == "numeric_approximate":
        m["mean_absolute_error"] = metric_mae(extracted, target)
        m["mean_squared_error"] = metric_mse(extracted, target)
        m["rae_score"] = metric_rae_score(extracted, target)
        try:
            rel = abs(_to_float(extracted) - _to_float(target)) / max(abs(_to_float(target)), 1e-12)
            m["relative_error"] = rel
            out["correct"] = rel <= NUMERIC_APPROX_REL_TOL
        except Exception:
            out["correct"] = False
    elif at == "string_approximate":
        verdict, j_usage = judge(str(extracted), str(target))
        out["judge_usage"] = j_usage
        m["llm_paraphrase"] = None if verdict is None else int(verdict)
        out["correct"] = verdict is True
    else:
        raise ValueError(f"Unknown answer_type: {at}")
    return out
