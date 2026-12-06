"""第 10 章共用模型构造：按第 2 章统一接入层口径读环境变量。

MODEL_BASE_URL  本地 Ollama 默认 http://localhost:11435/v1
                云端改为 https://openrouter.ai/api/v1
MODEL_NAME      本地默认 lfm3:1.7b；云端示例 openai/gpt-4o-mini
MODEL_API_KEY   云端需要；本地 Ollama 任意非空字符串即可
"""
from __future__ import annotations

import os

from agents import OpenAIChatCompletionsModel, OpenAIResponsesModel
from openai import AsyncOpenAI


def _client() -> AsyncOpenAI:
    base_url = os.environ.get("MODEL_BASE_URL", "http://localhost:11435/v1")
    api_key = os.environ.get("MODEL_API_KEY", "ollama")
    return AsyncOpenAI(base_url=base_url, api_key=api_key)


def build_model() -> OpenAIChatCompletionsModel:
    name = os.environ.get("MODEL_NAME", "lfm3:1.7b")
    return OpenAIChatCompletionsModel(model=name, openai_client=_client())


def build_responses_model() -> OpenAIResponsesModel:
    """沙箱工具属于托管工具，只支持 Responses 形态的模型接口。"""
    name = os.environ.get("MODEL_NAME", "lfm3:1.7b")
    return OpenAIResponsesModel(model=name, openai_client=_client())
