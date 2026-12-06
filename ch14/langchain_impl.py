"""第 14 章：智能研究助理的 LangChain 实现（langchain 1.5.2）。

create_agent 组装模型、工具与结构化输出格式；工具用 @tool 声明，
response_format 指定 Briefing 模型，运行结果的 structured_response
即为校验后的简报。模型经 OpenAI 兼容端点接入。
在 ch06/.venv 中运行（该虚拟环境装有 langchain 1.5.2）。
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "ch13"))
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

from task import TASK_INPUT, check, load_corpus, search_corpus

HERE = Path(__file__).parent
CORPUS = load_corpus(HERE)
CALLS = {"n": 0}


class Briefing(BaseModel):
    topic: str
    points: list[str] = Field(min_length=2)
    sources: list[str] = Field(min_length=1)


@tool
def search(query: str) -> str:
    """按关键词检索本地语料库，返回命中文档的编号、标题与正文。"""
    CALLS["n"] += 1
    return search_corpus(CORPUS, query)


def main():
    model = ChatOpenAI(model=os.environ["MODEL_NAME"],
                       base_url=os.environ["MODEL_BASE_URL"],
                       api_key=os.getenv("MODEL_API" "_KEY"), temperature=0.2)
    agent = create_agent(model, tools=[search], response_format=Briefing,
                         system_prompt="先调用 search 检索语料，再依据检索结果生成简报，sources 填命中文档的编号。")
    result = agent.invoke({"messages": [{"role": "user", "content": TASK_INPUT}]})
    briefing = result["structured_response"].model_dump()
    print(briefing)
    check(briefing, CORPUS, CALLS["n"])
    print("PASS langchain_impl")


if __name__ == "__main__":
    main()
