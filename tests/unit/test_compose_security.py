from pathlib import Path

import yaml


def test_compose_has_no_host_socket_or_credentials() -> None:
    compose = yaml.safe_load(Path("compose.yaml").read_text())
    app = compose["services"]["app"]
    serialized = Path("compose.yaml").read_text()
    assert "/var/run/docker.sock" not in serialized
    assert app["read_only"] is True
    assert "ALL" in app["cap_drop"]
    assert "no-new-privileges:true" in app["security_opt"]
    assert "HF_TOKEN" not in app["environment"]
    assert all(not str(value).startswith(("hf_", "sk-")) for value in app["environment"].values())
    assert compose["networks"]["control"]["internal"] is True
    assert compose["networks"]["model_net"]["internal"] is True


def test_endpoint_compose_scopes_secret_to_app_and_keeps_tasks_indirect() -> None:
    path = Path("compose.endpoint.yaml")
    compose = yaml.safe_load(path.read_text())
    app = compose["services"]["app"]
    daemon = compose["services"]["sandbox-daemon"]
    serialized = path.read_text()
    assert "model" not in compose["services"]
    assert "/var/run/docker.sock" not in serialized
    assert app["secrets"] == ["hf_endpoint_token"]
    assert "hf_endpoint_token" not in daemon.get("secrets", [])
    assert app["environment"]["SAFEPOST_MODEL_API_KEY_FILE"].startswith("/run/secrets/")
    assert "HF_TOKEN" not in app["environment"]
    assert all(not str(value).startswith(("hf_", "sk-")) for value in app["environment"].values())
    assert compose["networks"]["control"]["internal"] is True
    assert app["read_only"] is True
    assert "ALL" in app["cap_drop"]
