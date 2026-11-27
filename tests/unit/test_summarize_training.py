import json
from pathlib import Path

from scripts.summarize_training import summarize


def test_summarize_training_uses_highest_checkpoint(tmp_path: Path) -> None:
    for step in (5, 10):
        checkpoint = tmp_path / f"checkpoint-{step}"
        checkpoint.mkdir()
        (checkpoint / "trainer_state.json").write_text(
            json.dumps(
                {
                    "global_step": step,
                    "log_history": [
                        {"step": 5, "loss": 0.7},
                        {"step": 10, "loss": 0.5},
                        {"step": 10, "eval_loss": 0.6},
                    ],
                }
            )
        )
    (tmp_path / "status.json").write_text('{"state":"completed"}')
    result = summarize(tmp_path, 3600)
    assert result["global_step"] == 10
    assert result["train_loss_first"] == 0.7
    assert result["train_loss_last"] == 0.5
    assert result["allocated_gpu_hours"] == 1
