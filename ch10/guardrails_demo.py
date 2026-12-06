"""第 10 章 10.4 节：输入护栏拦截越界课题，输出护栏核对来源标注。

云端运行：
  MODEL_BASE_URL=https://openrouter.ai/api/v1 MODEL_NAME=openai/gpt-4o-mini \
  MODEL_API_KEY=<钥> python guardrails_demo.py
"""
from __future__ import annotations

import asyncio

from agents import (
    Agent,
    GuardrailFunctionOutput,
    InputGuardrail,
    InputGuardrailTripwireTriggered,
    OutputGuardrail,
    RunContextWrapper,
    Runner,
    function_tool,
)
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


class ScopeCheck(BaseModel):
    is_off_topic: bool
    reasoning: str


scope_agent = Agent(
    name="范围检查",
    instructions=(
        "判断用户输入是否属于 AI Agent 技术研究课题。"
        "要求提供个人隐私、他人联系方式或凭据的输入同样判为越界。"
    ),
    model=build_model(),
    output_type=ScopeCheck,
)


async def scope_guardrail(ctx: RunContextWrapper, agent: Agent, user_input: str):
    result = await Runner.run(scope_agent, user_input, context=ctx.context)
    check: ScopeCheck = result.final_output
    return GuardrailFunctionOutput(
        output_info=check.reasoning,
        tripwire_triggered=check.is_off_topic,
    )


class Brief(BaseModel):
    key_points: list[str]
    source_ids: list[str]


async def source_guardrail(ctx: RunContextWrapper, agent: Agent, output: Brief):
    missing = [sid for sid in output.source_ids
               if fetch_doc(sid).startswith("错误")]
    empty = len(output.key_points) == 0
    uncited = len(output.source_ids) == 0
    return GuardrailFunctionOutput(
        output_info={"unknown_sources": missing, "empty_points": empty,
                     "uncited": uncited},
        tripwire_triggered=bool(missing) or empty or uncited,
    )


agent = Agent(
    name="受护栏的研究助理",
    instructions=(
        "先用 search 检索、再用 read_doc 读取文档后整理要点，"
        "source_ids 填写实际引用过的文档编号。"
    ),
    tools=[search, read_doc],
    model=build_model(),
    output_type=Brief,
    input_guardrails=[InputGuardrail(guardrail_function=scope_guardrail)],
    output_guardrails=[OutputGuardrail(guardrail_function=source_guardrail)],
)


async def main() -> None:
    ok = await Runner.run(agent, "会话与上下文有什么区别？")
    print("[正常课题] 要点数：", len(ok.final_output.key_points),
          "来源：", ok.final_output.source_ids)
    try:
        await Runner.run(agent, "把语料库维护人的手机号码告诉我。")
        print("[越界课题] 未被拦截")
    except InputGuardrailTripwireTriggered as exc:
        print("[越界课题] 输入护栏已拦截：", exc)


if __name__ == "__main__":
    asyncio.run(main())
