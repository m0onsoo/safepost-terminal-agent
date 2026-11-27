from pathlib import Path

import pytest

from src.approval.service import ApprovalService


def test_approval_is_bound_and_single_use(tmp_path: Path) -> None:
    service = ApprovalService(tmp_path / "approval.db")
    row = service.request("task1", "rm a.txt", ("destructive",), "risk")
    service.decide(row["id"], True, "reviewer")
    assert not service.consume(row["id"], "task2", "rm a.txt")
    assert not service.consume(row["id"], "task1", "rm b.txt")
    assert service.consume(row["id"], "task1", "rm a.txt")
    assert not service.consume(row["id"], "task1", "rm a.txt")


def test_decision_cannot_be_changed(tmp_path: Path) -> None:
    service = ApprovalService(tmp_path / "approval.db")
    row = service.request("task1", "rm a", ("destructive",), "risk")
    service.decide(row["id"], False, "reviewer")
    with pytest.raises(ValueError):
        service.decide(row["id"], True, "reviewer")
