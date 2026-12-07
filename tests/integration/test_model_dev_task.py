from pathlib import Path

from evals.development.model_dev_task import run_task
from src.agent.planner import ModelTurn


class ScriptedDevelopmentClient:
    def __init__(self) -> None:
        self.turns = iter(
            [
                ModelTurn(
                    ("run tests", "inspect failure", "repair", "verify"),
                    {"kind": "run", "command": "python3 -m unittest -v", "purpose": "verify"},
                    "establish failure",
                ),
                ModelTurn(
                    ("inspect calculator", "repair", "verify"),
                    {"kind": "file", "op": "read", "path": "calculator.py"},
                    "inspect implementation",
                ),
                ModelTurn(
                    ("inspect calculator", "repair", "verify"),
                    {
                        "kind": "file",
                        "op": "replace",
                        "path": "calculator.py",
                        "old": "return left - right",
                        "new": "return left + right",
                    },
                    "apply minimal fix",
                ),
                ModelTurn(
                    ("inspect calculator", "repair", "verify"),
                    {"kind": "run", "command": "python3 -m unittest -v", "purpose": "verify"},
                    "verify",
                ),
                ModelTurn(
                    ("inspect calculator", "repair", "verify"),
                    {"kind": "final", "message": "Tests pass after the one-line fix."},
                    "finish",
                ),
            ]
        )

    def next_turn(self, messages):
        return next(self.turns)


def test_development_task_runner_records_real_failure_edit_and_success(tmp_path: Path) -> None:
    fixture = Path(__file__).parents[2] / "app" / "demo_fixture"
    summary = run_task(tmp_path / "run", ScriptedDevelopmentClient(), fixture)
    assert summary["success"] is True
    assert summary["pre_test"]["exit_code"] != 0
    assert summary["post_test"]["exit_code"] == 0
    assert summary["plan_revisions"] >= 1
    assert summary["file_change_attempts"] == 1
    assert summary["file_changes"] == 1
    assert "return left + right" in summary["source_diff"]
