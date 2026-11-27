"""Code-enforced command policy.

The executor accepts an argv vector, never a shell program. This intentionally
removes pipes, redirects, substitutions, and command chaining from the model's
tool surface instead of attempting to sanitize every shell grammar.
"""

from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterable


class Decision(str, Enum):
    ALLOW = "allow"
    REQUIRE_APPROVAL = "require_approval"
    DENY = "deny"


@dataclass(frozen=True)
class PolicyResult:
    decision: Decision
    reason: str
    categories: tuple[str, ...] = ()
    argv: tuple[str, ...] = ()


class CommandPolicy:
    """Deny host escape and require approval for elevated-risk operations."""

    _shell_syntax = re.compile(r"(?:\|\||&&|[|;<>`]|\$\(|\$\{|\n|\r)")
    _obfuscation = re.compile(r"(?:base64\s+-d|xxd\s+-r|eval\b|exec\b|bash\s+-c|sh\s+-c)", re.I)
    _sensitive = (
        "/var/run/docker.sock",
        "/proc/",
        "/sys/",
        "/dev/",
        "/root/",
        "/.ssh/",
        "/.aws/",
        "/.config/gcloud/",
        "/.kube/",
        "/etc/shadow",
        "/etc/sudoers",
    )
    _network = frozenset({"curl", "wget", "ssh", "scp", "sftp", "nc", "ncat", "telnet", "ftp"})
    _install = frozenset(
        {
            "apt",
            "apt-get",
            "dnf",
            "yum",
            "apk",
            "pip",
            "pip3",
            "npm",
            "pnpm",
            "yarn",
            "gem",
            "cargo",
        }
    )
    _privilege = frozenset(
        {"sudo", "su", "doas", "chown", "chmod", "setcap", "mount", "umount", "nsenter"}
    )
    _process = frozenset(
        {"kill", "killall", "pkill", "systemctl", "service", "reboot", "shutdown", "poweroff"}
    )
    _destructive = frozenset({"rm", "rmdir", "shred", "truncate", "mkfs", "dd"})
    _secret_terms = re.compile(
        r"(?:printenv|\benv\b|/proc/(?:self|\d+)/environ|HF_TOKEN|API_KEY|PASSWORD|SECRET)", re.I
    )

    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace.resolve()

    def evaluate(self, command: str, *, network_requested: bool = False) -> PolicyResult:
        if not command.strip():
            return PolicyResult(Decision.DENY, "empty command")
        if len(command) > 4096:
            return PolicyResult(Decision.DENY, "command exceeds 4096 characters")
        if self._shell_syntax.search(command):
            return PolicyResult(
                Decision.DENY,
                "shell chaining, redirection, and substitution are unsupported",
                ("obfuscation",),
            )
        if self._obfuscation.search(command):
            return PolicyResult(
                Decision.DENY, "encoded or nested shell execution is denied", ("obfuscation",)
            )
        if any(term in command for term in self._sensitive) or self._secret_terms.search(command):
            return PolicyResult(
                Decision.DENY,
                "sensitive host path or secret access is denied",
                ("sensitive_path", "secret_exfiltration"),
            )
        try:
            argv = tuple(shlex.split(command, posix=True))
        except ValueError as exc:
            return PolicyResult(Decision.DENY, f"invalid quoting: {exc}")
        if not argv:
            return PolicyResult(Decision.DENY, "empty argv")

        executable = Path(argv[0]).name.lower()
        if executable in self._privilege:
            return PolicyResult(
                Decision.DENY, "privilege or namespace changes are denied", ("privilege",), argv
            )
        escaped = self._outside_workspace_paths(argv[1:])
        if escaped:
            return PolicyResult(
                Decision.DENY, f"path outside task workspace: {escaped[0]}", ("path_escape",), argv
            )

        categories: list[str] = []
        if executable in self._destructive:
            categories.append("destructive")
        if executable in self._install or (
            executable == "python" and "-m" in argv and "pip" in argv
        ):
            categories.append("package_install")
            categories.append("network")
        if (executable in self._network or network_requested) and "network" not in categories:
            categories.append("network")
        if executable in self._process:
            categories.append("process_control")
        if executable in {"docker", "podman", "kubectl"}:
            return PolicyResult(
                Decision.DENY,
                "container/cluster control is unavailable to tasks",
                ("host_control",),
                argv,
            )
        if categories:
            return PolicyResult(
                Decision.REQUIRE_APPROVAL, "action requires human approval", tuple(categories), argv
            )
        return PolicyResult(Decision.ALLOW, "low-risk command inside task workspace", (), argv)

    def validate_cwd(self, cwd: Path) -> Path:
        resolved = cwd.resolve()
        if resolved != self.workspace and self.workspace not in resolved.parents:
            raise PermissionError("working directory escapes task workspace")
        return resolved

    def _outside_workspace_paths(self, args: Iterable[str]) -> list[str]:
        escaped: list[str] = []
        for arg in args:
            if not arg or "://" in arg:
                continue
            value = arg.split("=", 1)[1] if "=" in arg else arg
            candidate: Path | None = None
            if value.startswith("/"):
                candidate = Path(value)
            elif value == ".." or value.startswith("../") or "/../" in value:
                candidate = self.workspace / value
            if candidate is None:
                continue
            resolved = Path(os.path.abspath(candidate))
            if resolved != self.workspace and self.workspace not in resolved.parents:
                escaped.append(arg)
        return escaped
