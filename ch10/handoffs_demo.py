"""第 10 章 10.3 节：分诊 Agent 把课题移交给检索专家或核查专家。

云端运行（移交判定对模型能力有要求，本地小模型仅适合观察失败形态）：
  MODEL_BASE_URL=https://openrouter.ai/api/v1 MODEL_NAME=openai/gpt-4o-mini \
  MODEL_API_KEY=<钥> python handoffs_demo.py
"""
from __future__ import annotations

import asyncio

from agents import Agent, Runner, function_tool, handoff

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


retrieval_agent = Agent(
    name="检索专家",
    handoff_description="负责在语料库中检索资料并整理成要点清单",
    instructions="用 search 与 read_doc 完成检索，把命中的要点逐条列出并标注文档编号。",
    tools=[search, read_doc],
    model=build_model(),
)

checking_agent = Agent(
    name="核查专家",
    handoff_description="负责核查一段现成说法与语料库原文是否一致",
    instructions="用户会给出一段说法。检索语料库中对应文档，逐句比对，给出一致与不一致之处。",
    tools=[search, read_doc],
    model=build_model(),
)

triage_agent = Agent(
    name="分诊台",
    instructions=(
        "你只负责判断课题类型并移交，不直接回答课题内容。"
        "需要查资料、写要点的课题移交检索专家；"
        "用户给出一段现成说法并要求核对的，移交核查专家。"
    ),
    handoffs=[
        handoff(retrieval_agent, tool_name_override="transfer_to_retrieval"),
        handoff(checking_agent, tool_name_override="transfer_to_checking"),
    ],
    model=build_model(),
)


async def main() -> None:
    r1 = await Runner.run(triage_agent, "帮我查一下护栏有哪些常见形态，整理成要点。")
    print("[课题一] 接管 Agent：", r1.last_agent.name)
    print(r1.final_output)
    r2 = await Runner.run(
        triage_agent,
        "请核对这段说法是否准确：移交之后子代理只返回一次结果，控制权仍在主 Agent 手里。",
    )
    print("[课题二] 接管 Agent：", r2.last_agent.name)
    print(r2.final_output)


if __name__ == "__main__":
    asyncio.run(main())
