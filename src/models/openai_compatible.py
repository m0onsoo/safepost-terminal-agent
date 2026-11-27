from __future__ import annotations

import json
import urllib.error
import urllib.request

from src.agent.planner import ModelTurn, parse_turn


class OpenAICompatibleClient:
    """Minimal local OpenAI-compatible client; no credential is accepted or sent."""

    def __init__(
        self, endpoint: str, model: str, timeout: int = 120, max_tokens: int = 1024
    ) -> None:
        if not endpoint.startswith(("http://127.0.0.1", "http://localhost", "http://model:")):
            raise ValueError("only local/internal model endpoints are allowed")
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
            self.url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.load(response)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"local model request failed: {type(exc).__name__}") from exc
        try:
            return parse_turn(payload["choices"][0]["message"]["content"], payload.get("usage"))
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ValueError(f"invalid model response: {exc}") from exc
