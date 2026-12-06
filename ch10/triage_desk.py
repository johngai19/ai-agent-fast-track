"""第 10 章 10.8 节实战：课题分诊台。

组合关系：输入护栏挂在分诊台上，分诊台按课题类型移交检索或核查专家，
两轮对话共用一个 SQLiteSession，全程处于一个 trace 分组之下。
云端运行方式同 handoffs_demo.py。
"""
from __future__ import annotations

import asyncio
from pathlib import Path

from agents import (
    Agent,
    GuardrailFunctionOutput,
    InputGuardrail,
    RunContextWrapper,
    Runner,
    SQLiteSession,
    function_tool,
    handoff,
    trace,
)
from pydantic import BaseModel

from guardrails_demo import scope_agent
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


async def scope_guardrail(ctx: RunContextWrapper, agent: Agent, user_input: str):
    result = await Runner.run(scope_agent, user_input, context=ctx.context)
    check: BaseModel = result.final_output
    return GuardrailFunctionOutput(
        output_info=check.reasoning,
        tripwire_triggered=check.is_off_topic,
    )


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
    instructions="检索语料库中对应文档，逐句比对用户给出的说法，给出一致与不一致之处。",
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
    input_guardrails=[InputGuardrail(guardrail_function=scope_guardrail)],
    model=build_model(),
)


async def main() -> None:
    db = Path(__file__).parent / "desk_sessions.db"
    session = SQLiteSession("desk-001", db)
    await session.clear_session()
    with trace("课题分诊台", group_id="research-desk"):
        r1 = await Runner.run(
            triage_agent, "帮我查一下移交与子代理有什么区别，整理成要点。",
            session=session,
        )
        print("[第一轮] 接管：", r1.last_agent.name)
        print(r1.final_output)
        r2 = await Runner.run(
            triage_agent,
            "再核对这段说法：作为工具调用子代理时，接收方会成为后续轮次的应答者。",
            session=session,
        )
        print("[第二轮] 接管：", r2.last_agent.name)
        print(r2.final_output)


if __name__ == "__main__":
    asyncio.run(main())
