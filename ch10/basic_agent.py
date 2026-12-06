"""第 10 章 10.2 节：单个 Agent、函数工具与结构化产出。

运行：
  本地  python basic_agent.py
  云端  MODEL_BASE_URL=https://openrouter.ai/api/v1 MODEL_NAME=deepseek/deepseek-chat-v3.1 \
        MODEL_API_KEY=<钥> python basic_agent.py
"""
from __future__ import annotations

import asyncio

from agents import Agent, ModelSettings, Runner, function_tool
from pydantic import BaseModel

from model import build_model
from research_tools import fetch_doc, search_corpus


@function_tool
def search(query: str) -> list[dict]:
    """在本地语料库中按关键词检索，返回命中文档的编号、标题与摘要。"""
    return search_corpus(query)


@function_tool
def read_doc(doc_id: str) -> str:
    """按编号读取语料库文档全文，编号形如 D1。"""
    return fetch_doc(doc_id)


class Brief(BaseModel):
    topic: str
    key_points: list[str]
    source_ids: list[str]


agent = Agent(
    name="研究助理",
    instructions=(
        "你负责就用户课题在语料库中检索资料并给出简报。"
        "先用 search 检索，再用 read_doc 读取命中的文档，"
        "要点只能来自读到的文档，source_ids 填写实际引用过的文档编号。"
    ),
    tools=[search, read_doc],
    model=build_model(),
    model_settings=ModelSettings(temperature=0.3),
    output_type=Brief,
)


async def main() -> None:
    result = await Runner.run(agent, "MCP 协议解决什么问题？")
    brief: Brief = result.final_output
    print("课题：", brief.topic)
    print("要点：")
    for point in brief.key_points:
        print(" -", point)
    print("来源：", brief.source_ids)
    print("执行 Agent：", result.last_agent.name)


if __name__ == "__main__":
    asyncio.run(main())
