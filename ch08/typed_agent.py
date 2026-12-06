"""第 8 章主线：类型化 Agent。

- 工具参数与返回值用普通类型标注声明，框架按标注生成参数 Schema 并在调用前校验；
- output_type 为 Pydantic 模型 Briefing，输出在交付前按模型校验；
- output_validator 对来源条数做业务校验，不合格时抛 ModelRetry 把原因回喂模型；
- deps_type 为 Corpus 依赖对象，经 RunContext 注入工具，Agent 本身不持有全局状态。
先用 FunctionModel 做确定性运行，再在本机 Ollama 可用时用真实小模型跑同一题。
"""
import os
import asyncio
from dataclasses import dataclass, field

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.models.function import AgentInfo, FunctionModel
from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart, ToolCallPart


@dataclass
class Corpus:
    docs: dict = field(default_factory=lambda: {
        "检查点": "检查点在每个节点执行后保存状态快照，凭 thread_id 恢复。",
        "人审": "interrupt() 在节点内暂停执行，恢复时传入人工决定。",
        "类型校验": "Pydantic AI 在工具调用前按类型标注校验参数，输出按 output_type 校验。",
    })
    hits: list = field(default_factory=list)


class Briefing(BaseModel):
    topic: str
    points: list[str] = Field(min_length=2)
    sources: list[str] = Field(min_length=2)


agent = Agent(deps_type=Corpus, output_type=Briefing,
              instructions="调用 search 工具检索语料后，按检索结果生成简报，来源填语料键名。")


@agent.tool
def search(ctx: RunContext[Corpus], keyword: str) -> str:
    """按关键词检索本地语料，返回命中的条目原文。"""
    found = [f"{k}：{v}" for k, v in ctx.deps.docs.items() if keyword in k or keyword in v]
    ctx.deps.hits.extend(found)
    if not found:
        raise ModelRetry(f"语料中没有与 {keyword} 相关的条目，请换一个关键词。")
    return "\n".join(found)


@agent.output_validator
def check_sources(data: Briefing) -> Briefing:
    if len(set(data.sources)) < 2:
        raise ModelRetry("sources 至少要给出两个不同的语料键名。")
    return data


def scripted_model(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
    """确定性脚本模型：第一轮调用 search，第二轮交出结构化输出。"""
    last = messages[-1]
    kinds = [type(p).__name__ for p in last.parts]
    if "ToolReturnPart" in kinds or "RetryPromptPart" in kinds:
        return ModelResponse(parts=[ToolCallPart("final_result", {
            "topic": "pydantic-ai",
            "points": ["检查点在节点后保存快照", "interrupt() 暂停等待人工决定"],
            "sources": ["检查点", "人审"],
        })])
    return ModelResponse(parts=[ToolCallPart("search", {"keyword": "检查点"})])


async def run_function_model():
    corpus = Corpus()
    result = await agent.run("整理一份关于检查点与人审的简报", model=FunctionModel(scripted_model), deps=corpus)
    print("output:", result.output)
    assert result.output.sources == ["检查点", "人审"]
    assert corpus.hits, "工具未被调用"
    print("PASS typed_agent (FunctionModel)")


async def run_real_model():
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider
    import os
    base = os.environ.get("MODEL_BASE_URL", "http://127.0.0.1:11435/v1")
    name = os.environ.get("MODEL_NAME", "lfm3:1.7b")
    model = OpenAIChatModel(name, provider=OpenAIProvider(base_url=base, api_key="ollama"))
    corpus = Corpus()
    result = await agent.run("整理一份关于检查点与人审的简报", model=model, deps=corpus)
    print("real output:", result.output)
    print("PASS typed_agent (real model)")


if __name__ == "__main__":
    asyncio.run(run_function_model())
    if os.environ.get("RUN_REAL") == "1":
        import os
        asyncio.run(run_real_model())
