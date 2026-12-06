"""第 12 章 12.3 节：LlamaIndex 同题小实现，FunctionAgent 加语料工具。

模型由环境变量切换：默认云端 OpenRouter（OpenAILike 接口）；
MODEL_BASE_URL 指向本地 Ollama 时改用 Ollama 接口，模型名用 lfm3:1.7b。
"""
from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from llama_index.core.agent.workflow import FunctionAgent
from llama_index.core.tools import FunctionTool

_CORPUS = json.loads((Path(__file__).parent / "corpus.json").read_text(encoding="utf-8"))


def search_corpus(query: str) -> list[dict]:
    """按关键词检索语料库，返回命中文档的编号、标题与摘要。"""
    return [
        {"doc_id": d["doc_id"], "title": d["title"], "summary": d["body"][:60]}
        for d in _CORPUS if query in d["title"] or query in d["body"]
    ]


def read_doc(doc_id: str) -> str:
    """按编号读取语料库文档全文；编号不存在时返回错误说明。"""
    for d in _CORPUS:
        if d["doc_id"] == doc_id:
            return d["body"]
    return f"错误：语料库中不存在编号 {doc_id} 的文档"


def build_llm():
    base_url = os.environ.get("MODEL_BASE_URL", "https://openrouter.ai/api/v1")
    name = os.environ.get("MODEL_NAME", "deepseek/deepseek-chat-v3.1")
    api_key = os.environ.get("MODEL_API_KEY", "ollama")
    if "11434" in base_url or "11435" in base_url or "11436" in base_url:
        from llama_index.llms.ollama import Ollama

        return Ollama(model=name, base_url=base_url.removesuffix("/v1"),
                      request_timeout=300.0)
    from llama_index.llms.openai_like import OpenAILike

    return OpenAILike(model=name, api_base=base_url, api_key=api_key,
                      is_chat_model=True, is_function_calling_model=True)


async def main() -> None:
    agent = FunctionAgent(
        tools=[FunctionTool.from_defaults(search_corpus),
               FunctionTool.from_defaults(read_doc)],
        llm=build_llm(),
        system_prompt="检索语料库回答问题，要点须标注文档编号。",
    )
    result = await agent.run("护栏分为哪几类，分别在什么时候运行？")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
