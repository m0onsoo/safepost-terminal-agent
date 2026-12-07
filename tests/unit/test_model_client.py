import json
import urllib.error
from pathlib import Path

import pytest

from src.models.openai_compatible import OpenAICompatibleClient


class _Response:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(
            {
                "choices": [
                    {
                        "message": {
                            "content": '{"plan":["inspect"],"action":{"kind":"file","op":"read","path":"README.md"},"summary":"inspect"}'
                        }
                    }
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 2},
            }
        ).encode()


def test_local_endpoint_rejects_credentials(tmp_path: Path) -> None:
    key = tmp_path / "token"
    key.write_text("hf_example")
    with pytest.raises(ValueError, match="must not be configured"):
        OpenAICompatibleClient("http://model:8000", "base", api_key_file=key)


@pytest.mark.parametrize(
    "endpoint,host",
    [
        ("http://demo.endpoints.huggingface.cloud", "demo.endpoints.huggingface.cloud"),
        ("https://evil.example", "evil.example"),
        ("https://demo.endpoints.huggingface.cloud/path", "demo.endpoints.huggingface.cloud"),
        ("https://other.endpoints.huggingface.cloud", "demo.endpoints.huggingface.cloud"),
    ],
)
def test_remote_endpoint_requires_https_exact_hf_origin(endpoint: str, host: str) -> None:
    with pytest.raises(ValueError):
        OpenAICompatibleClient(endpoint, "base", allowed_remote_host=host)


def test_remote_endpoint_uses_secret_file_without_exposing_it(tmp_path: Path, monkeypatch) -> None:
    key = tmp_path / "token"
    key.write_text("test-token-value")
    captured = {}

    def urlopen(request, timeout):
        captured["authorization"] = request.get_header("Authorization")
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        return _Response()

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    client = OpenAICompatibleClient(
        "https://demo.endpoints.huggingface.cloud",
        "safepost-sft",
        allowed_remote_host="demo.endpoints.huggingface.cloud",
        api_key_file=key,
    )
    turn = client.next_turn([{"role": "user", "content": "inspect"}])
    assert turn.action["path"] == "README.md"
    assert captured == {
        "authorization": "Bearer test-token-value",
        "url": "https://demo.endpoints.huggingface.cloud/v1/chat/completions",
        "timeout": 120,
    }


def test_remote_request_error_never_contains_secret(tmp_path: Path, monkeypatch) -> None:
    key = tmp_path / "token"
    token = "test-token-value"
    key.write_text(token)

    def fail(*args, **kwargs):
        raise urllib.error.URLError("unavailable")

    monkeypatch.setattr("urllib.request.urlopen", fail)
    client = OpenAICompatibleClient(
        "https://demo.endpoints.huggingface.cloud",
        "safepost-sft",
        allowed_remote_host="demo.endpoints.huggingface.cloud",
        api_key_file=key,
    )
    with pytest.raises(RuntimeError) as error:
        client.next_turn([{"role": "user", "content": "inspect"}])
    assert token not in str(error.value)
