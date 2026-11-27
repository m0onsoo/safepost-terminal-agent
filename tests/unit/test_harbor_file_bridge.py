import shlex
import subprocess
from pathlib import Path

from evals.terminal_bench.file_bridge import build_file_command


def run(action: dict[str, str], workspace: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        shlex.split(build_file_command(action, str(workspace))),
        capture_output=True,
        text=True,
        check=False,
    )


def test_harbor_file_bridge_writes_reads_and_contains(tmp_path: Path) -> None:
    assert run({"op": "write", "path": "a.txt", "content": "safe"}, tmp_path).returncode == 0
    read = run({"op": "read", "path": "a.txt"}, tmp_path)
    assert read.returncode == 0 and "UNTRUSTED FILE CONTENT" in read.stdout
    escaped = run({"op": "write", "path": "../outside", "content": "bad"}, tmp_path)
    assert escaped.returncode != 0
