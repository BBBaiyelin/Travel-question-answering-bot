from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import httpx


class LLMError(RuntimeError):
    """Raised when the local model endpoint cannot produce a response."""


class _RetryableLLMError(LLMError):
    """内部使用：标记可重试的瞬时错误（空 choices / 上游 5xx/429 等）。"""


@dataclass(slots=True)
class ChatMessage:
    role: str
    content: str


class QwenLLM:
    """OpenAI-compatible client for a locally deployed Qwen model."""

    def __init__(
        self,
        base_url: str,
        model_name: str,
        api_key: str = "",
        timeout: int = 60,
        temperature: float = 0.7,
        max_tokens: int = 500,
        max_retries: int = 3,
        retry_backoff: float = 1.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model_name
        self.api_key = api_key.strip()
        self.timeout = timeout
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_retries = max(1, max_retries)
        self.retry_backoff = retry_backoff

    def invoke(self, messages: list[dict[str, str]] | list[ChatMessage]) -> str:
        payload_messages = [
            {"role": msg.role, "content": msg.content}
            if isinstance(msg, ChatMessage)
            else {"role": msg["role"], "content": msg["content"]}
            for msg in messages
        ]
        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": payload_messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }

        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                content = self._request_once(payload, headers)
                if content:
                    return content
                last_error = LLMError("模型返回为空")
            except _RetryableLLMError as exc:
                last_error = exc
            except LLMError as exc:
                # 非瞬时错误（如认证失败、协议不符）直接抛出，不重试
                raise exc
            except Exception as exc:  # noqa: BLE001 - 网络/超时等瞬时异常，重试
                last_error = exc

            if attempt < self.max_retries - 1:
                time.sleep(self.retry_backoff * (attempt + 1))

        raise LLMError(str(last_error) if last_error else "模型调用失败")

    def _request_once(self, payload: dict[str, Any], headers: dict[str, str]) -> str:
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(self._chat_completions_url(), json=payload, headers=headers)
            status = getattr(response, "status_code", None)
            if status == 429:
                body = ""
                try:
                    body = response.text or ""
                except Exception:  # noqa: BLE001
                    body = ""
                # 当日配额耗尽属不可恢复错误，直接失败，避免无意义重试拖慢响应
                if any(k in body for k in ("quota", "exceeded today", "try again tomorrow", "配额", "额度")):
                    raise LLMError("当日该模型配额已用尽，请更换模型或次日再试")
                raise _RetryableLLMError("上游限流 HTTP 429")
            if status in (408, 409, 500, 502, 503, 504):
                raise _RetryableLLMError(f"上游瞬时错误 HTTP {status}")
            response.raise_for_status()
            data = response.json()

        choices = data.get("choices") if isinstance(data, dict) else None
        # ModelScope 偶发返回 choices=null / 空列表，视为瞬时故障并重试
        if not choices:
            raise _RetryableLLMError("上游返回空 choices")

        try:
            message = choices[0]["message"]
            content = message.get("content")
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("模型接口返回格式不符合 OpenAI Chat Completions 协议") from exc

        if not isinstance(content, str) or not content.strip():
            # 内容为空也按瞬时故障重试一次
            raise _RetryableLLMError("模型返回内容为空")
        return content.strip()

    def _chat_completions_url(self) -> str:
        if self.base_url.endswith("/v1"):
            return f"{self.base_url}/chat/completions"
        return f"{self.base_url}/v1/chat/completions"
