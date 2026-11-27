import subprocess
import sys
from pathlib import Path


def test_demo_fixture_starts_with_a_real_failure() -> None:
    fixture = Path(__file__).parents[2] / "app" / "demo_fixture"
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "-v"],
        cwd=fixture,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    assert result.returncode != 0
    assert "FAIL" in result.stderr
