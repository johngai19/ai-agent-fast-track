"""第 11 章 11.4 节：Pydantic AI 经 MCPToolset 接入同一个 Server。

与 client_openai_agents.py 使用同一份 Server 代码与同一道题，
两个框架的接入代码可以逐行对照。
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset, StdioTransport
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

HERE = Path(__file__).parent


def build_model() -> OpenAIChatModel:
    base_url = os.environ.get("MODEL_BASE_URL", "http://localhost:11435/v1")
    name = os.environ.get("MODEL_NAME", "lfm3:1.7b")
    api_key = os.environ.get("MODEL_API_KEY", "ollama")
    provider = OpenAIProvider(base_url=base_url, api_key=api_key)
    return OpenAIChatModel(name, provider=provider)


async def main() -> None:
    toolset = MCPToolset(
        StdioTransport(sys.executable, [str(HERE / "research_server.py")])
    )
    agent = Agent(
        build_model(),
        toolsets=[toolset],
        system_prompt="用 MCP 工具检索语料库并回答问题，要点须标注文档编号。",
    )
    result = await agent.run("护栏分为哪几类，分别在什么时候运行？")
    print(result.output)


if __name__ == "__main__":
    asyncio.run(main())
