from evals.analysis.aggregate import aggregate


def test_paired_aggregate() -> None:
    rows = []
    for task, base, tuned in [("a", False, True), ("b", True, True)]:
        for model, success in [("base", base), ("tuned", tuned)]:
            rows.append(
                {
                    "task_id": task,
                    "model": model,
                    "success": success,
                    "latency_seconds": 1,
                    "tool_steps": 2,
                    "valid_tool_calls": 2,
                    "tool_calls": 2,
                    "invalid_model_turns": 1 if model == "base" else 0,
                    "failed_actions": 1,
                    "recoveries": 1 if model == "tuned" else 0,
                    "generated_tokens": 10,
                    "gpu_seconds": 36,
                    "estimated_cost_usd": 0.01,
                    "failure_category": "timeout" if not success else None,
                }
            )
    result = aggregate(rows, bootstrap_samples=100)
    assert result["models"]["tuned"]["resolution_rate"] == 1
    assert result["paired"]["resolution_delta"] == 0.5
    assert result["models"]["tuned"]["recovery_after_failed_action_rate"] == 1
    assert result["models"]["base"]["invalid_model_turn_rate"] == 1 / 3
    assert result["models"]["tuned"]["p95_steps"] == 2
    assert result["paired"]["outcomes"] == {"base_only": 0, "tuned_only": 1, "same": 1}
