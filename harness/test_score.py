"""score.py unit tests: hand-written (reply, gold answer) examples; the extractor and judge are both mocked, no API calls.
Run: python -m pytest harness/test_score.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from score import score_item, expected_type  # noqa: E402


def mk(**kw):
    return lambda q, r, t: (kw["ans"], {"input": 0, "output": 0})


def item(at, ans):
    return {"id": "t", "query": "q", "answer": ans, "answer_type": at}


def run(at, target, extracted, judge_verdict=True):
    return score_item(item(at, target), "reply", mk(ans=extracted),
                      lambda a, b: (judge_verdict, {"input": 0, "output": 0}))


# --- 5 core examples (CLAUDE.md Step 2 completion criteria)
def test_numeric_exact_correct():
    assert run("numeric_exact", 52, 52)["correct"]


def test_numeric_exact_wrong():  # real error from the smoke test: 758 vs 52
    assert not run("numeric_exact", 52, 758)["correct"]


def test_numeric_exact_float_rounding_within_1e4():  # official tolerance: within one part in 10,000 counts as correct
    assert run("numeric_exact", 8577.5298, 8577.53)["correct"]
    assert not run("numeric_exact", 8577.5298, 8600)["correct"]


def test_string_exact_case_whitespace():
    assert run("string_exact", "São Paulo", "  são paulo ")["correct"]
    assert not run("string_exact", "São Paulo", "Rio")["correct"]


def test_list_exact_order_and_case_insensitive():
    assert run("list_exact", ["Arizona", "Ohio"], ["ohio", "ARIZONA"])["correct"]
    r = run("list_exact", ["Arizona", "Ohio"], ["Arizona"])
    assert not r["correct"] and r["metrics"]["recall"] == 0.5 and r["metrics"]["precision"] == 1.0


def test_numeric_approximate_1pct_threshold():
    r = run("numeric_approximate", 13.1628, 13.2)
    assert r["correct"] and 0.99 < r["metrics"]["rae_score"] <= 1
    assert not run("numeric_approximate", 13.1628, 14.0)["correct"]


def test_string_approximate_uses_judge():
    assert run("string_approximate", "District of Columbia", "Washington, D.C.", True)["correct"]
    assert not run("string_approximate", "District of Columbia", "Ohio", False)["correct"]
    assert not run("string_approximate", "x", "y", None)["correct"]  # judge inconclusive -> not counted as correct


def test_no_answer_extracted_is_wrong():
    assert not run("numeric_exact", 52, None)["correct"]


def test_percent_string_follows_official_convention():
    # The official try_convert_to_number strips % first, so "38.42%" equals the number 38.42, not 0.3842
    assert run("numeric_exact", 38.42, "38.42%")["correct"]
    assert not run("numeric_exact", 0.3842, "38.42%")["correct"]


def test_expected_type_rules():
    assert expected_type(item("string_exact", ["a"])) == "list"
    assert expected_type(item("numeric_exact", 3)) == "number"
    assert expected_type(item("string_exact", "x")) == "string"
