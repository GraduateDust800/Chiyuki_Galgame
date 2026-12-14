"""Direct OpenAI-compatible chat client for the standalone game.

No host framework is required: point ``config.yaml`` at any endpoint that
implements ``POST /chat/completions`` (DeepSeek, SiliconFlow, OpenAI, local
vLLM / Ollama gateways, ...). Streaming is used first and transparently falls
back to a blocking response when a gateway ignores ``stream``.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, List, Optional, Tuple

import httpx


@dataclass
class ModelConfig:
    api_key: str = ""
    base_url: str = "https://api.deepseek.com/v1"
    model: str = "deepseek-chat"
    params: Dict[str, Any] = field(default_factory=dict)
    timeout: Any = 120.0
    max_retries: int = 2

    @classmethod
    def from_any(cls, value: Any) -> "ModelConfig":
        if isinstance(value, ModelConfig):
            return value
        if isinstance(value, dict):
            params = value.get("params") if isinstance(value.get("params"), dict) else {}
            timeout = value.get("timeout") or 120.0
            retries = value.get("max_retries")
            return cls(
                api_key=str(value.get("api_key") or ""),
                base_url=str(value.get("base_url") or "").rstrip("/"),
                model=str(value.get("model") or ""),
                params=dict(params),
                timeout=timeout,
                max_retries=int(retries) if retries is not None else 2,
            )
        return cls(
            api_key=str(getattr(value, "api_key", "") or ""),
            base_url=str(getattr(value, "base_url", "") or "").rstrip("/"),
            model=str(getattr(value, "model", "") or ""),
            params=dict(getattr(value, "params", None) or {}),
            timeout=getattr(value, "timeout", 120.0),
            max_retries=int(getattr(value, "max_retries", 2) or 0),
        )


class ModelError(RuntimeError):
    """A chat completion request failed with a readable message."""


class MainModelClient:
    """Minimal streaming chat-completions client (OpenAI wire format)."""

    def __init__(self, config: ModelConfig):
        self.api_key = str(config.api_key or "").strip()
        self.base_url = str(config.base_url or "").rstrip("/")
        self.model = str(config.model or "").strip()
        self.params = dict(config.params or {})
        self.timeout = self._normalise_timeout(config.timeout)
        self.max_retries = max(0, int(config.max_retries or 0))

    @staticmethod
    def _normalise_timeout(value: Any) -> Tuple[float, float]:
        """Return a ``(connect, read)`` pair; lists/tuples map to read/connect."""
        if isinstance(value, (list, tuple)) and value:
            if len(value) >= 2:
                return (float(value[0]), float(value[1]))
            number = float(value[0])
            return (min(10.0, number), number)
        try:
            number = float(value or 120.0)
        except (TypeError, ValueError):
            number = 120.0
        if number <= 0:
            number = 120.0
        return (min(10.0, number), number)

    def _payload(self, messages: List[Dict[str, Any]], stream: bool) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
        }
        for key, value in self.params.items():
            if key in ("model", "messages", "stream"):
                continue
            if value is not None:
                payload[key] = value
        return payload

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _endpoint(self) -> str:
        if not self.base_url:
            raise ModelError("未配置文本模型的 base_url")
        if not self.model:
            raise ModelError("未配置文本模型的 model")
        if self.base_url.endswith("/chat/completions"):
            return self.base_url
        return f"{self.base_url}/chat/completions"

    @staticmethod
    def _error_text(response: httpx.Response) -> str:
        try:
            body = response.json()
        except Exception:
            return (response.text or "")[:400]
        if isinstance(body, dict):
            error = body.get("error")
            if isinstance(error, dict):
                return str(error.get("message") or json.dumps(error, ensure_ascii=False))
            if error:
                return str(error)
            return str(body.get("message") or body.get("msg") or body)[:400]
        return str(body)[:400]

    def stream_chat(self, messages: List[Dict[str, Any]]) -> Iterator[Dict[str, Any]]:
        url = self._endpoint()
        last_error: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                yield from self._stream_once(url, messages)
                return
            except ModelError as exc:
                last_error = exc
                if attempt >= self.max_retries:
                    break
                time.sleep(min(4.0, 0.8 * (attempt + 1)))
            except (httpx.TimeoutException, httpx.RequestError) as exc:
                last_error = ModelError(f"网络请求失败：{exc}")
                if attempt >= self.max_retries:
                    break
                time.sleep(min(4.0, 0.8 * (attempt + 1)))
        raise last_error or ModelError("文本模型请求失败")

    def _stream_once(self, url: str, messages: List[Dict[str, Any]]) -> Iterator[Dict[str, Any]]:
        timeout = httpx.Timeout(connect=self.timeout[0], read=self.timeout[1],
                                write=self.timeout[1], pool=self.timeout[0])
        with httpx.Client(timeout=timeout, follow_redirects=True) as client:
            with client.stream("POST", url, headers=self._headers(),
                               json=self._payload(messages, stream=True)) as response:
                if response.status_code >= 400:
                    response.read()
                    raise ModelError(
                        f"HTTP {response.status_code}: {self._error_text(response)}".strip()
                    )
                content_type = str(response.headers.get("content-type") or "").lower()
                if "text/event-stream" not in content_type and "json" in content_type:
                    # Gateway ignored ``stream`` and answered with one JSON doc.
                    body = response.read()
                    try:
                        data = json.loads(body.decode("utf-8", "ignore"))
                    except Exception as exc:
                        raise ModelError("模型返回了无法解析的 JSON") from exc
                    if isinstance(data, dict):
                        if data.get("error"):
                            raise ModelError(str(data.get("error")))
                        yield data
                    return
                for raw_line in response.iter_lines():
                    line = raw_line.strip() if isinstance(raw_line, str) else raw_line.decode(
                        "utf-8", "ignore").strip()
                    if not line or line.startswith(":"):
                        continue
                    if line.startswith("data:"):
                        line = line[5:].strip()
                    if line == "[DONE]":
                        break
                    try:
                        chunk = json.loads(line)
                    except Exception:
                        continue
                    if isinstance(chunk, dict):
                        if chunk.get("error"):
                            error = chunk["error"]
                            if isinstance(error, dict):
                                error = error.get("message") or error
                            raise ModelError(str(error))
                        yield chunk
