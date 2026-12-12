"""第 2 章原型：统一接入层（最小可运行版）。

定盘 2.4 立规：所有示例只通过环境变量切换运行环境，同一份代码不改：
  MODEL_BASE_URL  本地 Ollama 默认 http://localhost:11434/v1
                  云端改为云端兼容接口的 OpenAI 兼容端点
  MODEL_NAME      本地主演示默认 lfm3-1.7b（定盘主演示 LFM3-1.7B；
                  Ollama 实际拉取标签以第 2 章实测为准，本原型不写死可用性）
  MODEL_API_KEY   可选，仅云端网关需要时由环境注入；禁止写进代码或仓库

接口：chat(messages, **opts) -> str，走 OpenAI 兼容的
POST {MODEL_BASE_URL}/chat/completions。只用标准库，无第三方依赖。
演示标签约定（定盘 2.4）：每个示例标注「本地可跑／建议云端／必须云端」，
本原型属「本地可跑」。
"""
from __future__ import annotations

import json
import os
import urllib.request

DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "lfm3-1.7b"


class AccessLayer:
    """统一接入层：构造时从环境读配置，chat() 为全书示例的唯一模型入口。"""

    def __init__(self, base_url: str | None = None,
                 model: str | None = None, api_key: str | None = None,
                 timeout: float = 30.0):
        self.base_url = (base_url or os.environ.get("MODEL_BASE_URL")
                         or DEFAULT_BASE_URL).rstrip("/")
        self.model = model or os.environ.get("MODEL_NAME") or DEFAULT_MODEL
        self.api_key = api_key or os.environ.get("MODEL_API_KEY") or ""
        self.timeout = timeout

    def chat(self, messages: list, temperature: float | None = None) -> str:
        body = {
            "model": self.model,
            "messages": messages,
        }
        if temperature is not None:
            body["temperature"] = temperature
        payload = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     **({"Authorization": f"Bearer {self.api_key}"}
                        if self.api_key else {})},
            method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]


def chat(messages: list, **opts) -> str:
    """便捷函数：按当前环境变量构造接入层并调用一次。"""
    return AccessLayer().chat(messages, **opts)
