from backend.grounded_response import execution_output, guard_response

OUTPUT = " total_samples exceeding_samples exceedance_pct\n15388 738.0 4.796"


def test_wrong_final_counts_use_actual_output():
    answer = guard_response("Total: 2,985; exceeding: 135; rate: 4.525%", OUTPUT, "Massachusetts in 2013")
    assert "15388" in answer and "4.796" in answer
    assert "2,985" not in answer and "4.525" not in answer


def test_supported_numbers_keep_answer():
    answer = "In 2013: 15,388 samples, 738.0 violations, 4.796%."
    assert guard_response(answer, OUTPUT, "in 2013") == answer


def test_no_execution_does_not_claim_result():
    assert guard_response("Please clarify the season.", None, "") == "Please clarify the season."


def test_execution_error_invalidates_prior_output():
    messages = [{"role": "user", "content": "Executed S, which resulted in this output: " + OUTPUT},
                {"role": "user", "content": "Error during script (S) execution: failed"}]
    assert execution_output(messages) is None


def test_planned_numbers_are_not_evidence():
    assert execution_output([{"role": "assistant", "content": "Total 2985"}]) is None
