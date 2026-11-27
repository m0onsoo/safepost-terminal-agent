from evals.analysis.compare_behavior import compare, paired_interval


def row(key: str, initial: bool, recovery: bool, changed: bool) -> dict:
    return {
        "prompt_sha256": key,
        "initial": {"valid": initial},
        "recovery": {"valid": recovery},
        "changed_plan": changed,
    }


def run(label: str, rows: list[dict]) -> dict:
    return {
        "label": label,
        "rows": rows,
        "total_generated_tokens": 10,
        "mean_latency_seconds_per_turn": 1.0,
        "peak_vram_bytes": 100,
    }


def test_compare_reports_paired_improvement_and_regression() -> None:
    base = run("base", [row("a", False, True, False), row("b", True, False, False)])
    sft = run("sft", [row("a", True, True, True), row("b", False, True, False)])
    result = compare(base, sft)
    initial = result["metrics"]["initial_valid"]
    assert initial["delta"] == 0
    assert initial["outcomes"] == {"improved": 1, "regressed": 1, "both": 0, "neither": 0}
    assert result["metrics"]["recovery_valid"]["delta"] == 0.5


def test_paired_interval_is_deterministic() -> None:
    assert paired_interval([1, 1, 1], samples=100) == [1.0, 1.0]
