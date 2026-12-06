"""第 13 章：智能研究助理的 Pydantic AI 实现（pydantic-ai 2.77.0）。

工具参数与简报结构都用类型声明：search 工具的参数经框架校验，
output_type 为 Briefing 模型，产出在交付前按模型校验；
output_validator 对来源编号做业务校验，不合格抛 ModelRetry 回喂模型。
模型经 OpenAI 兼容端点接入（环境变量 MODEL_BASE_URL / MODEL_NAME / MODEL_API_KEY）。
"""
import os
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from task import TASK_INPUT, check, load_corpus, search_corpus

HERE = Path(__file__).parent


@dataclass
class Deps:
    corpus: list = field(default_factory=lambda: load_corpus(HERE))
    tool_calls: int = 0


class Briefing(BaseModel):
    topic: str
    points: list[str] = Field(min_length=2)
    sources: list[str] = Field(min_length=1)


model = OpenAIChatModel(
    os.environ["MODEL_NAME"],
    provider=OpenAIProvider(base_url=os.environ["MODEL_BASE_URL"],
                            api_key=os.getenv("MODEL_API" "_KEY")),
)
agent = Agent(model, deps_type=Deps, output_type=Briefing,
              instructions="先调用 search 检索语料，再依据检索结果生成简报，sources 填命中文档的编号。")


@agent.tool
def search(ctx: RunContext[Deps], query: str) -> str:
    """按关键词检索本地语料库，返回命中文档的编号、标题与正文。"""
    ctx.deps.tool_calls += 1
    result = search_corpus(ctx.deps.corpus, query)
    if result == "[]":
        raise ModelRetry(f"语料中没有与 {query} 相关的文档，请换一个关键词。")
    return result


@agent.output_validator
def check_sources(ctx: RunContext[Deps], data: Briefing) -> Briefing:
    valid = {d["doc_id"] for d in ctx.deps.corpus}
    bad = [s for s in data.sources if s not in valid]
    if bad:
        raise ModelRetry(f"来源编号 {bad} 不存在于语料中，请只填写检索结果中出现的编号。")
    return data


def main():
    deps = Deps()
    result = agent.run_sync(TASK_INPUT, deps=deps)
    briefing = result.output.model_dump()
    print(briefing)
    check(briefing, deps.corpus, deps.tool_calls)
    print("PASS pydantic_ai_impl")


if __name__ == "__main__":
    main()
