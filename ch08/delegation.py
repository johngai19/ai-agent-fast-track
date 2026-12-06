"""第 8 章：委派与图。

上半：主 Agent 把「核查」子任务委派给一个专用子 Agent（子 Agent 作为工具被调用，
自带独立的 instructions 与输出类型）。
下半：用 pydantic-graph 把同样的两段处理写成显式状态机，与 Agent 循环对照。
"""
import asyncio
from dataclasses import dataclass, field

from pydantic import BaseModel
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart
from pydantic_graph import End, GraphBuilder, GraphRunContext


class Verdict(BaseModel):
    claim: str
    supported: bool
    evidence: str


checker = Agent(output_type=Verdict, instructions="核查一条断言，只依据给定语料给出结论。")


@dataclass
class Deps:
    corpus: str = "LangGraph 的检查点在每个节点执行后保存。Pydantic AI 的输出按类型校验。"


main_agent = Agent(deps_type=Deps, output_type=str, instructions="遇到需要核查的断言时调用 check_claim。")


@main_agent.tool
async def check_claim(ctx: RunContext[Deps], claim: str) -> Verdict:
    """把断言交给核查子 Agent，返回结构化结论。"""
    r = await checker.run(f"语料：{ctx.deps.corpus}\n断言：{claim}",
                          model=FunctionModel(checker_script))
    return r.output


def checker_script(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    return ModelResponse(parts=[ToolCallPart("final_result", {
        "claim": "检查点在每个节点执行后保存",
        "supported": True,
        "evidence": "语料第一句",
    })])


def main_script(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    last = messages[-1]
    kinds = [type(p).__name__ for p in last.parts]
    if "ToolReturnPart" in kinds or "RetryPromptPart" in kinds:
        return ModelResponse(parts=[TextPart("核查结论已回收：断言成立。")])
    return ModelResponse(parts=[ToolCallPart("check_claim", {"claim": "检查点在每个节点执行后保存"})])


# ---- pydantic-graph 对照实现 ----

@dataclass
class GState:
    claim: str
    verdict: str = ""


builder = GraphBuilder(state_type=GState, output_type=str)


@builder.step
async def check(ctx: GraphRunContext[GState]) -> None:
    ctx.state.verdict = "成立" if "检查点" in ctx.state.claim else "不成立"


@builder.step
async def write(ctx: GraphRunContext[GState]) -> End[str]:
    return End(f"断言「{ctx.state.claim}」核查结果：{ctx.state.verdict}")


builder.add_edge(builder.start_node, check)
builder.add_edge(check, write)
builder.add_edge(write, builder.end_node)


async def main():
    r = await main_agent.run("请核查这条断言", model=FunctionModel(main_script), deps=Deps())
    print("delegated output:", r.output)
    assert "成立" in r.output
    print("PASS delegation (agent as tool)")

    graph = builder.build()
    gr = await graph.run(state=GState(claim="检查点在每个节点执行后保存"))
    print("graph output:", gr.data)
    assert "成立" in gr.data
    print("PASS delegation (pydantic-graph)")


if __name__ == "__main__":
    asyncio.run(main())
