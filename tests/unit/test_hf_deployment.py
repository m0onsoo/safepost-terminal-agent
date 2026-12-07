from argparse import Namespace

import pytest

from scripts.manage_hf_endpoint import build_plan, deploy, require_paid_gate
from scripts.publish_hf_adapter import (
    EXPECTED_ADAPTER_SHA256,
    require_publication_gate,
    validate_package,
)


def _args(**overrides):
    values = {
        "endpoint_name": "safepost-demo",
        "namespace": "owner",
        "adapter_repo": "owner/safepost-adapter",
        "adapter_revision": "a" * 40,
        "region": "us-east-1",
        "max_hours": 2.0,
    }
    values.update(overrides)
    return Namespace(**values)


def test_upload_package_matches_frozen_adapter() -> None:
    evidence = validate_package(__import__("pathlib").Path("artifacts/hf-package"))
    assert evidence["adapter_sha256"] == EXPECTED_ADAPTER_SHA256


def test_publication_gate_requires_explicit_flag_and_token(monkeypatch) -> None:
    monkeypatch.delenv("ENABLE_HF_PUSH", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    with pytest.raises(RuntimeError, match="ENABLE_HF_PUSH"):
        require_publication_gate()
    monkeypatch.setenv("ENABLE_HF_PUSH", "1")
    with pytest.raises(RuntimeError, match="HF_TOKEN"):
        require_publication_gate()


def test_endpoint_plan_exposes_base_and_adapter_with_bounded_estimate() -> None:
    plan = build_plan(_args())
    assert plan.base_model == "Qwen/Qwen3-4B-Instruct-2507"
    assert plan.served_adapter_name == "safepost-sft"
    assert plan.projected_maximum_usd == 1.60


def test_endpoint_plan_requires_positive_hours_and_immutable_adapter() -> None:
    with pytest.raises(ValueError, match="max-hours"):
        build_plan(_args(max_hours=0))
    with pytest.raises(ValueError, match="commit SHA"):
        build_plan(_args(adapter_revision="main"))


def test_paid_gate_rejects_missing_or_insufficient_budget(monkeypatch) -> None:
    plan = build_plan(_args())
    monkeypatch.delenv("ALLOW_PAID_APIS", raising=False)
    with pytest.raises(RuntimeError, match="ALLOW_PAID_APIS"):
        require_paid_gate(plan)
    monkeypatch.setenv("ALLOW_PAID_APIS", "1")
    monkeypatch.setenv("MAX_PAID_API_USD", "1")
    monkeypatch.setenv("HF_TOKEN", "not-printed")
    with pytest.raises(RuntimeError, match="below projected"):
        require_paid_gate(plan)
    monkeypatch.setenv("MAX_PAID_API_USD", "nan")
    with pytest.raises(RuntimeError, match="positive finite"):
        require_paid_gate(plan)


def test_paid_gate_returns_management_token(monkeypatch) -> None:
    plan = build_plan(_args())
    monkeypatch.setenv("ALLOW_PAID_APIS", "1")
    monkeypatch.setenv("MAX_PAID_API_USD", "5")
    monkeypatch.setenv("HF_TOKEN", "management-token")
    assert require_paid_gate(plan) == "management-token"


def test_deploy_mounts_immutable_adapter_and_serves_base_plus_lora(monkeypatch) -> None:
    plan = build_plan(_args())
    monkeypatch.setenv("ALLOW_PAID_APIS", "1")
    monkeypatch.setenv("MAX_PAID_API_USD", "5")
    monkeypatch.setenv("HF_TOKEN", "management-token")
    captured = {}

    class Endpoint:
        name = "safepost-demo"
        status = "running"
        url = "https://demo.endpoints.huggingface.cloud"

        def wait(self, **kwargs):
            captured["wait"] = kwargs

    def create(name, **kwargs):
        captured["name"] = name
        captured.update(kwargs)
        return Endpoint()

    monkeypatch.setattr("huggingface_hub.create_inference_endpoint", create)
    result = deploy(plan)
    assert result["status"] == "running"
    assert captured["repository"] == "owner/safepost-adapter"
    assert captured["revision"] == "a" * 40
    assert "Qwen/Qwen3-4B-Instruct-2507" in captured["container_args"]
    assert "safepost-sft=/repository" in captured["container_args"]
    assert captured["type"] == "authenticated"
