from evals.analysis.model_behavior_eval import summarize


def test_summarize_behavior_turns() -> None:
    rows = [
        {
            "initial": {"latency_seconds": 1.0, "generated_tokens": 10},
            "recovery": {"latency_seconds": 3.0, "generated_tokens": 20},
        },
        {
            "initial": {"latency_seconds": 2.0, "generated_tokens": 30},
            "recovery": {"latency_seconds": 4.0, "generated_tokens": 40},
        },
    ]
    result = summarize(rows)
    assert result["mean_latency_seconds_per_turn"] == 2.5
    assert result["p95_latency_seconds_per_turn"] == 4.0
    assert result["mean_generated_tokens_per_turn"] == 25.0
    assert result["total_generated_tokens"] == 100.0
