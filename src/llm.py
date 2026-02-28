from __future__ import annotations
import os
import requests
from dataclasses import dataclass
from typing import Any, Dict, Optional

from .utils import env


@dataclass
class LLMConfig:
    provider: str
    model: str
    temperature: float = 0.3
    max_tokens: int = 4000


class LLMClient:
    """
    统一封装 DeepSeek / Qwen 的最小可用 Chat API 调用。
    注意：不同网关字段可能略有差异，你可按实际返回微调。
    """

    def __init__(self, cfg: LLMConfig):
        self.cfg = cfg

    def chat(self, system: str, user: str) -> str:
        if self.cfg.provider.lower() == "deepseek":
            return self._chat_deepseek(system, user)
        if self.cfg.provider.lower() == "qwen":
            return self._chat_qwen(system, user)
        raise ValueError(f"Unsupported provider: {self.cfg.provider}")

    def _chat_deepseek(self, system: str, user: str) -> str:
        api_key = env("DEEPSEEK_API_KEY")
        base_url = env("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        if not api_key:
            raise RuntimeError("Missing DEEPSEEK_API_KEY in environment")

        url = base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.cfg.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": self.cfg.temperature,
            "max_tokens": self.cfg.max_tokens,
        }
        r = requests.post(url, headers={"Authorization": f"Bearer {api_key}"}, json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]

    def _chat_qwen(self, system: str, user: str) -> str:
        api_key = env("QWEN_API_KEY")
        base_url = env("QWEN_BASE_URL", "https://dashscope.aliyuncs.com")
        if not api_key:
            raise RuntimeError("Missing QWEN_API_KEY in environment")

        # DashScope OpenAI兼容接口在不同环境可能不同；这里用常见的 OpenAI 兼容路径
        # 如果你用的不是该路径，把这里 url 改成你实际的网关地址。
        url = base_url.rstrip("/") + "/compatible-mode/v1/chat/completions"
        payload = {
            "model": self.cfg.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": self.cfg.temperature,
            "max_tokens": self.cfg.max_tokens,
        }
        r = requests.post(url, headers={"Authorization": f"Bearer {api_key}"}, json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]