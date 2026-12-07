from pathlib import Path

import pytest

from src.tools.files import FileTool


def test_write_read_replace(tmp_path: Path) -> None:
    tool = FileTool(tmp_path)
    tool.apply({"op": "write", "path": "src/a.py", "content": "x = 1\n"})
    assert "x = 1" in tool.apply({"op": "read", "path": "src/a.py"})
    tool.apply({"op": "replace", "path": "src/a.py", "old": "1", "new": "2"})
    assert (tmp_path / "src/a.py").read_text() == "x = 2\n"
    outcome = tool.apply({"op": "replace", "path": "src/a.py", "old": "1", "new": "2"})
    assert "already applied" in outcome
    assert (tmp_path / "src/a.py").read_text() == "x = 2\n"


def test_replace_still_rejects_ambiguous_missing_old_text(tmp_path: Path) -> None:
    path = tmp_path / "a.py"
    path.write_text("value = 3\n")
    with pytest.raises(ValueError, match="exactly once"):
        FileTool(tmp_path).apply(
            {"op": "replace", "path": "a.py", "old": "value = 1", "new": "value = 2"}
        )


def test_denies_escape_and_symlink(tmp_path: Path) -> None:
    tool = FileTool(tmp_path)
    with pytest.raises(PermissionError):
        tool.apply({"op": "write", "path": "../outside", "content": "x"})
    target = tmp_path / "target"
    target.write_text("x")
    (tmp_path / "link").symlink_to(target)
    with pytest.raises(PermissionError):
        tool.apply({"op": "write", "path": "link", "content": "y"})
