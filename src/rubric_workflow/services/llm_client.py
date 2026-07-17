from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.request
from typing import Any

from rubric_workflow.schemas.config import LLMConfig


class LLMClientError(RuntimeError):
    pass


class OpenAICompatibleClient:
    def __init__(self, config: LLMConfig):
        self.config = config

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None = None,
    ) -> dict[str, Any]:
        return self.chat_json_messages(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )

    def chat_json_messages(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
    ) -> dict[str, Any]:
        if not self.config.is_configured:
            raise LLMClientError("LLM config is incomplete. Fill LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL in .env.")

        last_error: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            try:
                return self._request_json_messages(messages, temperature=temperature)
            except (
                json.JSONDecodeError,
                KeyError,
                urllib.error.URLError,
                TimeoutError,
                ConnectionError,
                http.client.HTTPException,
                LLMClientError,
            ) as exc:
                last_error = exc
                if attempt >= self.config.max_retries:
                    break
                time.sleep(min(2**attempt, 4))
        raise LLMClientError(f"LLM request failed after retries: {last_error}") from last_error

    def _request_json_messages(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
    ) -> dict[str, Any]:
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        print(f"calling {self.config.model} at {self.config.base_url}...")
        payload = {
            "model": self.config.model,
            "temperature": self.config.temperature if temperature is None else temperature,
            "response_format": {"type": "json_object"},
            "messages": messages,
            "extra_body": {"enable_thinking": True, "thinking_budget": 81920},
        }
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.api_key}",
                "Accept": "application/json",
                "Connection": "close",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.config.timeout) as response:
            response_text = self._read_response_text(response)
        response_data = self._parse_response_json(response_text)

        content = response_data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        if not isinstance(parsed, dict):
            raise LLMClientError("LLM response JSON must be an object.")
        return parsed

    def _read_response_text(self, response) -> str:
        try:
            body = response.read()
        except http.client.IncompleteRead as exc:
            if not exc.partial:
                raise
            body = exc.partial
        return body.decode("utf-8")

    def _parse_response_json(self, response_text: str) -> dict[str, Any]:
        try:
            response_data = json.loads(response_text)
        except json.JSONDecodeError as exc:
            preview = response_text[:500].strip()
            message = "Failed to decode LLM HTTP response as JSON."
            if preview:
                message += f" Response preview: {preview}"
            raise LLMClientError(message) from exc

        if not isinstance(response_data, dict):
            raise LLMClientError("LLM HTTP response JSON must be an object.")

        if "error" in response_data:
            raise LLMClientError(f"LLM API returned error payload: {response_data['error']}")

        return response_data
