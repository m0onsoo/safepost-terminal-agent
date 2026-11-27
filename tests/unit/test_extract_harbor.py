from evals.analysis.extract_harbor import extract_trial


def test_extract_harbor_trial() -> None:
    raw = {
        "task_name": "task-a",
        "trial_name": "task-a__1",
        "agent_result": {
            "n_input_tokens": 100,
            "n_output_tokens": 20,
            "cost_usd": 0,
            "metadata": {
                "model_turns": 3,
                "tool_calls": 2,
                "valid_tool_calls": 1,
                "invalid_model_turns": 1,
                "failed_actions": 1,
                "recoveries": 1,
            },
        },
        "verifier_result": {"rewards": {"reward": 1}},
        "agent_execution": {
            "started_at": "2026-01-01T00:00:00Z",
            "finished_at": "2026-01-01T00:00:05Z",
        },
    }
    row = extract_trial(raw, "base")
    assert row["success"] is True
    assert row["latency_seconds"] == 5
    assert row["tool_steps"] == 3
    assert row["recoveries"] == 1
