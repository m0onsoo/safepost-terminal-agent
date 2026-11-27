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
    assert all("TOKEN" not in key and "KEY" not in key for key in app["environment"])
    assert compose["networks"]["control"]["internal"] is True
    assert compose["networks"]["model_net"]["internal"] is True
