"""SiliconFlow / OpenAI-compatible image generation client (standalone copy)."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import httpx


class ImageGenError(RuntimeError):
    """A generation request failed with a user-presentable message."""


_STATUS_MESSAGES = {
    400: "请求参数有误，请检查提示词与参数。",
    401: "鉴权失败：请检查图片 API Key 配置或 IMAGE_API_KEY 环境变量。",
    403: "无权访问该资源，当前 API Key 可能没有对应模型权限。",
    404: "接口不存在，请检查 base_url 配置。",
    429: "请求过于频繁（限流），请稍后重试。",
    503: "服务暂时不可用，上游模型可能过载。",
    504: "上游模型超时，可尝试减少步数或降低分辨率。",
}

_OPTIONAL_FIELDS = (
    "negative_prompt", "image_size", "size", "batch_size", "seed",
    "num_inference_steps", "guidance_scale", "cfg", "image", "image2", "image3",
)


def _extract_detail(response: httpx.Response) -> str:
    try:
        body = response.json()
    except Exception:
        return response.text[:500]
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return str(err.get("message") or json.dumps(err, ensure_ascii=False))
        if "message" in body:
            return str(body["message"])
        return json.dumps(body, ensure_ascii=False)
    return str(body)


class ImageClient:
    def __init__(self, api_key: str, base_url: str, model: str,
                 timeout: float = 180.0):
        self.api_key = str(api_key or "").strip()
        self.base_url = str(base_url or "https://api.siliconflow.cn/v1").rstrip("/")
        self.model = str(model or "Kwai-Kolors/Kolors")
        self.timeout = float(timeout or 180.0)

    def _uses_size_field(self, model: str = "") -> bool:
        name = str(model or self.model or "").lower()
        base = str(self.base_url or "").lower()
        return ("seedream" in name or "volces.com" in base or "ark.cn-beijing" in base)

    def generate(self, prompt: str, model: Optional[str] = None,
                 **overrides: Any) -> Dict[str, Any]:
        if not self.api_key:
            raise ImageGenError("未配置图片模型 API Key：请在 config.yaml 的 autodraw.api_key 中填写，或设置 IMAGE_API_KEY。")
        if not str(prompt or "").strip():
            raise ImageGenError("prompt 不能为空。")

        target_model = str(model or self.model)
        payload: Dict[str, Any] = {"model": target_model, "prompt": prompt}
        pending = dict(overrides)
        if self._uses_size_field(target_model):
            requested = pending.get("size") or pending.get("image_size")
            pending.pop("image_size", None)
            if requested is not None:
                pending["size"] = requested
        for key in _OPTIONAL_FIELDS:
            value = pending.get(key)
            if value is not None:
                payload[key] = value

        url = f"{self.base_url}/images/generations"
        headers = {"Authorization": f"Bearer {self.api_key}",
                   "Content-Type": "application/json"}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise ImageGenError(
                f"请求超时（>{self.timeout:.0f}s），可尝试减少 num_inference_steps "
                f"或使用更小的 image_size。"
            ) from exc
        except httpx.RequestError as exc:
            raise ImageGenError(f"网络连接失败：{exc}") from exc

        if resp.status_code >= 400:
            detail = _extract_detail(resp)
            message = _STATUS_MESSAGES.get(resp.status_code,
                                           f"HTTP {resp.status_code} 错误。")
            if detail:
                message = f"{message}\n详情: {detail}"
            raise ImageGenError(message)
        try:
            data = resp.json()
        except Exception as exc:
            raise ImageGenError("接口返回了无法解析的 JSON。") from exc
        if not isinstance(data, dict):
            raise ImageGenError("接口返回格式异常。")
        return data

    def list_models(self) -> List[Dict[str, Any]]:
        if not self.api_key:
            raise ImageGenError("未配置图片模型 API Key。")
        url = f"{self.base_url}/models"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url, headers=headers)
        except httpx.RequestError as exc:
            raise ImageGenError(f"网络连接失败：{exc}") from exc
        if resp.status_code >= 400:
            raise ImageGenError(f"HTTP {resp.status_code}: {_extract_detail(resp)}")
        try:
            data = resp.json()
        except Exception as exc:
            raise ImageGenError("接口返回了无法解析的 JSON。") from exc
        raw: Any = data
        if isinstance(data, dict):
            raw = data.get("data") if data.get("data") is not None else data.get("models")
        models: List[Dict[str, Any]] = []
        for item in raw or []:
            if isinstance(item, dict):
                models.append(item)
            elif isinstance(item, str):
                models.append({"id": item})
        return models
