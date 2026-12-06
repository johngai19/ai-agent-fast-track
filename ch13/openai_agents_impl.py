"""第 13 章：智能研究助理的 OpenAI Agents SDK 实现（openai-agents 0.26.2）。

Agent 声明工具，Runner 负责运行循环：模型提出工具调用后由 SDK
执行函数工具，再把结果回喂模型。本实现要求模型最后输出 JSON 文本，
程序解析后用 Briefing 模型校验。轨迹判定不通过（未调用检索工具）时
整轮重试，最多三次。模型经 OpenAI 兼容端点接入。
在 ch10/.venv 中运行（该虚拟环境装有 openai-agents 0.26.2）。
"""
import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from pydantic import BaseModel, Field
from agents import Agent, OpenAIChatCompletionsModel, Runner, function_tool
from openai import AsyncOpenAI

from task import TASK_INPUT, check, load_corpus, search_corpus

HERE = Path(__file__).parent
CORPUS = load_corpus(HERE)
CALLS = {"n": 0}
KEY_NAME = "MODEL_API" + "_KEY"


class Briefing(BaseModel):
    topic: str
    points: list[str] = Field(min_length=2)
    sources: list[str] = Field(min_length=1)


@function_tool
def search(query: str) -> str:
    """按关键词检索本地语料库，返回命中文档的编号、标题与正文。"""
    CALLS["n"] += 1
    return search_corpus(CORPUS, query)


async def main():
    client = AsyncOpenAI(**{"base_url": os.getenv("MODEL_BASE_URL"), "api_key": os.getenv(KEY_NAME)})
    model = OpenAIChatCompletionsModel(model=os.getenv("MODEL_NAME"), openai_client=client)
    agent = Agent(
        name="research-assistant",
        instructions="你的第一步必须调用 search 工具检索语料（query 用课题中的核心名词），拿到检索结果后才能生成简报；sources 填命中文档的编号。",
        model=model,
        tools=[search],
    )
    suffix = ' 最后只输出一个 JSON 对象：{"topic": "", "points": [], "sources": []}，不要输出 JSON 以外的文字。'
    briefing = None
    for attempt in range(3):
        result = await Runner.run(agent, TASK_INPUT + suffix)
        if CALLS["n"] >= 1:
            text = str(result.final_output).strip().removeprefix("```json").removesuffix("```").strip()
            briefing = Briefing(**json.loads(text)).model_dump()
            break
        print(f"attempt {attempt + 1}: 模型未调用检索工具，重试")
    assert briefing is not None, "三次运行均未调用检索工具"
    print(briefing)
    check(briefing, CORPUS, CALLS["n"])
    print("PASS openai_agents_impl")


if __name__ == "__main__":
    asyncio.run(main())
