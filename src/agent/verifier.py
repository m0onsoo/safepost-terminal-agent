from __future__ import annotations

from src.sandbox.executor import ExecutionResult


def verification_passed(result: ExecutionResult) -> bool:
    return not result.timed_out and result.exit_code == 0


def observation(result: ExecutionResult) -> str:
    return (
        f"exit_code={result.exit_code} timed_out={result.timed_out}\n"
        f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )[-24000:]
