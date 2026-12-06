"""第 10 章 10.5 节：SQLiteSession 保存跨轮历史，同一会话内第二问承接第一问。

本地与云端均可运行，模型由环境变量决定（见 model.py）。
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from agents import Agent, Runner, SQLiteSession, function_tool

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


agent = Agent(
    name="带会话的研究助理",
    instructions="检索语料库回答问题；用户用代词指代上一轮内容时，结合会话历史理解。",
    tools=[search, read_doc],
    model=build_model(),
)


async def main() -> None:
    db = Path(__file__).parent / "demo_sessions.db"
    session = SQLiteSession("research-001", db)
    await session.clear_session()
    r1 = await Runner.run(agent, "ReAct 范式适合什么样的任务？", session=session)
    print("[第一轮]", r1.final_output)
    r2 = await Runner.run(agent, "它在步数变长时有什么问题？", session=session)
    print("[第二轮]", r2.final_output)
    items = await session.get_items()
    print("会话内保存条目数：", len(items))


if __name__ == "__main__":
    asyncio.run(main())
