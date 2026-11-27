from scripts.build_results_chart import render


def test_chart_contains_only_measured_values() -> None:
    data = {
        "n": 20,
        "metrics": {
            key: {"base_rate": base, "sft_rate": sft}
            for key, base, sft in [
                ("initial_valid", 0.25, 0.75),
                ("recovery_valid", 0.5, 0.8),
                ("changed_plan", 0.1, 0.6),
            ]
        },
    }
    svg = render(data)
    assert svg.startswith("<svg")
    assert "0.25" in svg and "0.75" in svg and "n=20" in svg
    assert "placeholder" not in svg.lower()
