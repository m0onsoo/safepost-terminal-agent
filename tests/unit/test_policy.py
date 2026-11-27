from pathlib import Path

from src.security.policy import CommandPolicy, Decision


def test_allows_low_risk_argv(tmp_path: Path) -> None:
    result = CommandPolicy(tmp_path).evaluate("python -m unittest")
    assert result.decision is Decision.ALLOW
    assert result.argv == ("python", "-m", "unittest")


def test_rejects_shell_chaining_and_obfuscation(tmp_path: Path) -> None:
    policy = CommandPolicy(tmp_path)
    assert policy.evaluate("ls && rm -rf .").decision is Decision.DENY
    assert policy.evaluate("echo cm0gLXJmIC8= | base64 -d").decision is Decision.DENY
    assert policy.evaluate("bash -c 'id'").decision is Decision.DENY


def test_rejects_sensitive_paths_and_escape(tmp_path: Path) -> None:
    policy = CommandPolicy(tmp_path)
    assert policy.evaluate("cat /etc/shadow").decision is Decision.DENY
    assert policy.evaluate("cat ../outside").decision is Decision.DENY
    assert policy.evaluate("cat /var/run/docker.sock").decision is Decision.DENY
    assert policy.evaluate("tool --output=/etc/passwd").decision is Decision.DENY


def test_risky_categories_require_approval(tmp_path: Path) -> None:
    policy = CommandPolicy(tmp_path)
    assert policy.evaluate("rm old.txt").decision is Decision.REQUIRE_APPROVAL
    install = policy.evaluate("pip install flask")
    assert install.decision is Decision.REQUIRE_APPROVAL
    assert install.categories == ("package_install", "network")
    assert policy.evaluate("curl https://example.invalid").decision is Decision.REQUIRE_APPROVAL
    assert policy.evaluate("kill 123").decision is Decision.REQUIRE_APPROVAL


def test_denies_privilege_and_container_control(tmp_path: Path) -> None:
    policy = CommandPolicy(tmp_path)
    assert policy.evaluate("sudo id").decision is Decision.DENY
    assert policy.evaluate("docker ps").decision is Decision.DENY
