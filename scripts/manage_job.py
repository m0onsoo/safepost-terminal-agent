"""Detached job wrapper with durable status, heartbeat, logs and disk guard."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_status(path: Path, **values) -> None:
    current = {}
    if path.exists():
        current = json.loads(path.read_text())
    current.update(values)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(current, indent=2) + "\n")
    os.replace(temporary, path)


def worker(run_dir: Path, command: list[str], min_free_gb: float) -> int:
    status = run_dir / "status.json"
    stdout = (run_dir / "stdout.log").open("ab", buffering=0)
    stderr = (run_dir / "stderr.log").open("ab", buffering=0)
    process = subprocess.Popen(command, stdout=stdout, stderr=stderr, start_new_session=True)
    write_status(
        status,
        state="running",
        pid=process.pid,
        manager_pid=os.getpid(),
        started_at=now(),
        heartbeat=now(),
        command=command,
        last_checkpoint=None,
    )
    reason = None
    code = None
    while code is None:
        free = shutil.disk_usage(run_dir).free / (1024**3)
        write_status(status, heartbeat=now(), free_disk_gb=round(free, 2))
        if free < min_free_gb:
            reason = f"free disk below {min_free_gb} GiB"
            os.killpg(process.pid, signal.SIGTERM)
            try:
                code = process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                code = 137
            break
        try:
            code = process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass
    state = "completed" if code == 0 and not reason else "failed"
    write_status(
        status, state=state, return_code=code, ended_at=now(), heartbeat=now(), reason=reason
    )
    stdout.close()
    stderr.close()
    return code


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--min-free-gb", type=float, default=20)
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if args.audit:
        status_path = args.run_dir / "status.json"
        status = json.loads(status_path.read_text())
        pid = status.get("manager_pid")
        alive = False
        if pid:
            try:
                os.kill(int(pid), 0)
                alive = True
            except (ProcessLookupError, PermissionError):
                pass
        if status.get("state") in {"starting", "running"} and not alive:
            write_status(
                status_path,
                state="failed",
                ended_at=now(),
                reason="stale manager PID detected by audit",
            )
        print(status_path.read_text(), end="")
        return
    if not command:
        raise SystemExit("command required after --")
    if args.worker:
        raise SystemExit(worker(args.run_dir, command, args.min_free_gb))
    if args.run_dir.exists():
        raise SystemExit(
            "run directory already exists; resume into it explicitly instead of overwriting"
        )
    args.run_dir.mkdir(parents=True)
    (args.run_dir / "command.json").write_text(json.dumps(command, indent=2) + "\n")
    manager_log = (args.run_dir / "manager.log").open("ab", buffering=0)
    child = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--worker",
        "--run-dir",
        str(args.run_dir),
        "--min-free-gb",
        str(args.min_free_gb),
        "--",
        *command,
    ]
    process = subprocess.Popen(
        child, stdout=manager_log, stderr=manager_log, start_new_session=True, close_fds=True
    )
    write_status(
        args.run_dir / "status.json",
        state="starting",
        manager_pid=process.pid,
        created_at=now(),
        command=command,
    )
    print(
        json.dumps(
            {
                "manager_pid": process.pid,
                "run_dir": str(args.run_dir),
                "monitor": f"cat {args.run_dir/'status.json'}",
            }
        )
    )


if __name__ == "__main__":
    main()
