from __future__ import annotations

import os
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from src.approval.service import ApprovalService
from src.security.policy import CommandPolicy, Decision


@dataclass(frozen=True)
class ExecutionResult:
    argv: tuple[str, ...]
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


class Executor(Protocol):
    def execute(
        self, task_id: str, command: str, cwd: Path, approval_id: str | None = None
    ) -> ExecutionResult: ...


class _PolicyExecutor:
    def __init__(self, workspace: Path, approvals: ApprovalService, timeout: int = 60) -> None:
        self.workspace = workspace.resolve()
        self.policy = CommandPolicy(self.workspace)
        self.approvals = approvals
        self.timeout = timeout

    def _authorize(
        self, task_id: str, command: str, cwd: Path, approval_id: str | None
    ) -> tuple[tuple[str, ...], Path, bool]:
        result = self.policy.evaluate(command)
        if result.decision is Decision.DENY:
            raise PermissionError(result.reason)
        if result.decision is Decision.REQUIRE_APPROVAL:
            if not approval_id or not self.approvals.consume(approval_id, task_id, command):
                raise PermissionError("valid unconsumed approval required")
        return result.argv, self.policy.validate_cwd(cwd), "network" in result.categories


class LocalTestExecutor(_PolicyExecutor):
    """Host subprocess adapter for tests only; production wiring refuses it."""

    def execute(
        self, task_id: str, command: str, cwd: Path, approval_id: str | None = None
    ) -> ExecutionResult:
        argv, safe_cwd, _ = self._authorize(task_id, command, cwd, approval_id)
        started = time.monotonic()
        try:
            completed = subprocess.run(
                argv,
                cwd=safe_cwd,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                env={"PATH": "/usr/bin:/bin"},
            )
            return ExecutionResult(
                argv,
                completed.returncode,
                completed.stdout[-20000:],
                completed.stderr[-20000:],
                time.monotonic() - started,
            )
        except subprocess.TimeoutExpired as exc:
            return ExecutionResult(
                argv,
                124,
                (exc.stdout or "")[-20000:],
                (exc.stderr or "")[-20000:],
                time.monotonic() - started,
                True,
            )


class DockerExecutor(_PolicyExecutor):
    """Run one command in an ephemeral locked-down container.

    The workspace is the sole writable mount. Production connects to an
    internal Docker-in-Docker broker; neither app nor task gets the host socket.
    """

    def __init__(
        self, workspace: Path, approvals: ApprovalService, image: str, timeout: int = 120
    ) -> None:
        super().__init__(workspace, approvals, timeout)
        self.image = image

    def execute(
        self, task_id: str, command: str, cwd: Path, approval_id: str | None = None
    ) -> ExecutionResult:
        argv, safe_cwd, network_allowed = self._authorize(task_id, command, cwd, approval_id)
        relative = safe_cwd.relative_to(self.workspace)
        container_cwd = Path("/workspace") / relative
        container_name = f"safepost-{task_id[:20]}-{uuid.uuid4().hex[:8]}"
        docker_argv = (
            "docker",
            "run",
            "--rm",
            "--name",
            container_name,
            f"--network={'bridge' if network_allowed else 'none'}",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=128",
            "--memory=1g",
            "--cpus=1.0",
            "--user=10001:10001",
            "--tmpfs=/tmp:rw,noexec,nosuid,size=64m",
            # Docker's --mount long syntax is writable by default. A bare `rw`
            # field is invalid because long-syntax fields must be key=value.
            f"--mount=type=bind,src={self.workspace},dst=/workspace",
            "--workdir",
            str(container_cwd),
            self.image,
            *argv,
        )
        started = time.monotonic()
        try:
            docker_env = {
                "PATH": "/usr/bin:/bin",
                "DOCKER_HOST": os.environ.get("DOCKER_HOST", "unix:///var/run/docker.sock"),
            }
            completed = subprocess.run(
                docker_argv, capture_output=True, text=True, timeout=self.timeout, env=docker_env
            )
            return ExecutionResult(
                argv,
                completed.returncode,
                completed.stdout[-20000:],
                completed.stderr[-20000:],
                time.monotonic() - started,
            )
        except subprocess.TimeoutExpired as exc:
            subprocess.run(
                ("docker", "rm", "-f", container_name),
                capture_output=True,
                timeout=10,
                env=docker_env,
                check=False,
            )
            return ExecutionResult(
                argv,
                124,
                (exc.stdout or "")[-20000:],
                (exc.stderr or "")[-20000:],
                time.monotonic() - started,
                True,
            )
