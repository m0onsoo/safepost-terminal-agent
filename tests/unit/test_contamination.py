from pathlib import Path

from scripts.check_contamination import scan


def test_contamination_scanner(tmp_path: Path) -> None:
    (tmp_path / "clean.jsonl").write_text('{"messages":[]}\n')
    assert scan(tmp_path) == []
    (tmp_path / "bad.txt").write_text("Terminal-Bench task")
    assert scan(tmp_path)[0]["path"].endswith("bad.txt")
