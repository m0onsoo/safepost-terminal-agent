from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from src.agent.planner import ModelTurn, parse_turn


class OpenAICompatibleClient:
    """Minimal OpenAI-compatible client with an exact-host remote trust boundary."""

    def __init__(
        self,
        endpoint: str,
        model: str,
        timeout: int = 120,
        max_tokens: int = 1024,
        allowed_remote_host: str | None = None,
        api_key_file: Path | None = None,
    ) -> None:
        parsed = urlsplit(endpoint)
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("model endpoint must not contain credentials, query, or fragment")
        host = (parsed.hostname or "").lower()
        is_local = parsed.scheme == "http" and host in {"127.0.0.1", "localhost", "model"}
        is_remote = (
            parsed.scheme == "https"
            and parsed.port in {None, 443}
            and bool(allowed_remote_host)
            and host == allowed_remote_host.lower().rstrip(".")
            and host.endswith(".endpoints.huggingface.cloud")
        )
        if not is_local and not is_remote:
            raise ValueError("model endpoint is not local or the exact approved HF Endpoint host")
        if parsed.path not in {"", "/"}:
            raise ValueError("model endpoint must be an origin without a path")

        self.headers = {"Content-Type": "application/json"}
        if is_remote:
            if api_key_file is None or not api_key_file.is_file():
                raise ValueError("remote model endpoint requires an API key file")
            token = api_key_file.read_text(encoding="utf-8").strip()
            if not token:
                raise ValueError("remote model API key file is empty")
            self.headers["Authorization"] = f"Bearer {token}"
        elif api_key_file is not None:
            raise ValueError("credentials must not be configured for a local model endpoint")

        self.url = endpoint.rstrip("/") + "/v1/chat/completions"
        self.model = model
        self.timeout = timeout
        self.max_tokens = max_tokens

    def next_turn(self, messages: list[dict[str, str]]) -> ModelTurn:
        body = json.dumps(
            {
                "model": self.model,
                "messages": messages,
                "temperature": 0,
                "max_tokens": self.max_tokens,
                "response_format": {"type": "json_object"},
            }
        ).encode()
        request = urllib.request.Request(
            self.url, data=body, headers=self.headers, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"model request failed: {type(exc).__name__}") from exc
        try:
            return parse_turn(payload["choices"][0]["message"]["content"], payload.get("usage"))
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid model response: {exc}") from exc
