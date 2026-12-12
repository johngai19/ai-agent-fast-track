"""第 6 章：模型接入。沿用第 2 章统一接入层口径，只读三个环境变量：
MODEL_BASE_URL / MODEL_NAME / MODEL_API_KEY。ChatOpenAI 指向
OpenAI 兼容端点，本地 Ollama 与云端 OpenRouter 共用这一份代码。
"""
import os

from langchain_openai import ChatOpenAI


def get_model(temperature: float | None = None) -> ChatOpenAI:
    return ChatOpenAI(
        base_url=os.environ.get("MODEL_BASE_URL",
                                "http://localhost:11434/v1"),
        model=os.environ.get("MODEL_NAME", "lfm3:1.7b"),
        api_key=os.environ.get("MODEL_API_KEY") or "ollama",
        temperature=temperature,
        timeout=300,
    )

def content_text(content) -> str:
    """把消息正文取为纯文本。正文可能是字符串，也可能是内容块
    列表（现行云端推理模型经兼容端点返回 reasoning 与 text 块），
    后者只拼接其中的文本块。"""
    if isinstance(content, str):
        return content
    parts = []
    for block in content or []:
        if isinstance(block, dict):
            if block.get("type") == "text":
                parts.append(block.get("text", ""))
        elif getattr(block, "type", None) == "text":
            parts.append(getattr(block, "text", ""))
    return "".join(parts)
