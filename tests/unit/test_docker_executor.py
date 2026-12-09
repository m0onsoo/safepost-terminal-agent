from pathlib import Path
from types import SimpleNamespace

from src.approval.service import ApprovalService
from src.sandbox.executor import DockerExecutor


def test_docker_executor_is_locked_down_by_default(tmp_path: Path, monkeypatch) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    approvals = ApprovalService(tmp_path / "a.db")
    captured = {}

    def fake_run(argv, **kwargs):
        captured["argv"] = argv
        captured["env"] = kwargs["env"]
        return SimpleNamespace(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr("src.sandbox.executor.subprocess.run", fake_run)
    DockerExecutor(workspace, approvals, "python:pinned").execute("task", "ls", workspace)
    argv = captured["argv"]
    assert "--network=none" in argv and "--read-only" in argv and "--cap-drop=ALL" in argv
    assert "--security-opt=no-new-privileges" in argv and "--user=10001:10001" in argv
    assert f"--mount=type=bind,src={workspace.resolve()},dst=/workspace" in argv
    assert not any(part.endswith(",rw") for part in argv if part.startswith("--mount="))
    assert not any("docker.sock" in part for part in argv)
    assert set(captured["env"]) == {"PATH", "DOCKER_HOST"}


def test_approved_network_is_explicit_and_single_use(tmp_path: Path, monkeypatch) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    approvals = ApprovalService(tmp_path / "a.db")
    captured = {}
    monkeypatch.setattr(
        "src.sandbox.executor.subprocess.run",
        lambda argv, **kwargs: (
            captured.update(argv=argv) or SimpleNamespace(returncode=0, stdout="", stderr="")
        ),
    )
    row = approvals.request("task", "curl https://example.invalid", ("network",), "risk")
    approvals.decide(row["id"], True, "reviewer")
    DockerExecutor(workspace, approvals, "python:pinned").execute(
        "task", "curl https://example.invalid", workspace, row["id"]
    )
    assert "--network=bridge" in captured["argv"]
