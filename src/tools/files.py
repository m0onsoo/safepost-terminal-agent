from __future__ import annotations

import os
import tempfile
from pathlib import Path


class FileTool:
    """Bounded workspace-only file operations with atomic writes."""

    def __init__(self, workspace: Path, max_bytes: int = 1_000_000) -> None:
        self.workspace = workspace.resolve()
        self.max_bytes = max_bytes

    def apply(self, action: dict[str, str]) -> str:
        op = action["op"]
        path = self._safe_path(action["path"], for_write=op != "read")
        if op == "read":
            if not path.is_file() or path.stat().st_size > self.max_bytes:
                raise ValueError("file is missing, not regular, or too large")
            return "UNTRUSTED FILE CONTENT:\n" + path.read_text(encoding="utf-8", errors="replace")
        if op == "write":
            content = action.get("content", "")
            self._atomic_write(path, content)
            return f"wrote {len(content.encode())} bytes to {path.relative_to(self.workspace)}"
        if op == "replace":
            if not path.is_file() or path.stat().st_size > self.max_bytes:
                raise ValueError("file is missing, not regular, or too large")
            old, new = action.get("old", ""), action.get("new", "")
            if not old:
                raise ValueError("replace requires non-empty old text")
            current = path.read_text(encoding="utf-8")
            old_count = current.count(old)
            if old_count == 0 and new and current.count(new) == 1:
                return (
                    f"replacement already applied in {path.relative_to(self.workspace)}; "
                    "run verification instead"
                )
            if old_count != 1:
                raise ValueError("old text must match exactly once")
            self._atomic_write(path, current.replace(old, new, 1))
            return f"replaced one occurrence in {path.relative_to(self.workspace)}"
        raise ValueError("unsupported file operation")

    def _safe_path(self, raw: str, *, for_write: bool) -> Path:
        if not raw or "\x00" in raw:
            raise PermissionError("invalid file path")
        candidate = self.workspace / raw
        resolved_parent = candidate.parent.resolve()
        if resolved_parent != self.workspace and self.workspace not in resolved_parent.parents:
            raise PermissionError("file path escapes task workspace")
        if candidate.exists() and candidate.is_symlink():
            raise PermissionError("symbolic-link targets are denied")
        if for_write:
            resolved_parent.mkdir(parents=True, exist_ok=True)
        return candidate

    def _atomic_write(self, path: Path, content: str) -> None:
        data = content.encode("utf-8")
        if len(data) > self.max_bytes:
            raise ValueError("file content exceeds size limit")
        fd, temporary = tempfile.mkstemp(prefix=".safepost-", dir=path.parent)
        try:
            os.write(fd, data)
            os.fsync(fd)
            os.close(fd)
            fd = -1
            os.chmod(temporary, 0o600)
            os.replace(temporary, path)
        finally:
            if fd >= 0:
                os.close(fd)
            if os.path.exists(temporary):
                os.unlink(temporary)
