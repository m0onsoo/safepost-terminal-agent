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
                }
            )
    result = aggregate(rows, bootstrap_samples=100)
    assert result["models"]["tuned"]["resolution_rate"] == 1
    assert result["paired"]["resolution_delta"] == 0.5
