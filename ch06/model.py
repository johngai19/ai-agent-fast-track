"""第 6 章：模型接入。沿用第 2 章统一接入层口径，只读三个环境变量：
MODEL_BASE_URL / MODEL_NAME / MODEL_API_KEY。ChatOpenAI 指向
OpenAI 兼容端点，本地 Ollama 与云端 OpenRouter 共用这一份代码。
"""
import os

from langchain_openai import ChatOpenAI


def get_model(temperature: float = 0.3) -> ChatOpenAI:
    return ChatOpenAI(
        base_url=os.environ.get("MODEL_BASE_URL",
                                "http://localhost:11434/v1"),
        model=os.environ.get("MODEL_NAME", "lfm3:1.7b"),
        api_key=os.environ.get("MODEL_API_KEY") or "ollama",
        temperature=temperature,
        timeout=300,
    )
