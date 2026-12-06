"""第 11 章 11.4 节：OpenAI Agents SDK 经 MCPServerStdio 接入自写 Server。

模型口径同第 10 章 model.py：环境变量在本地 Ollama 与云端之间切换。
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from agents import Agent, Runner
from agents.mcp import MCPServerStdio

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "ch10"))
from model import build_model  # noqa: E402  第 10 章的模型构造


async def main() -> None:
    async with MCPServerStdio(
        name="research-corpus",
        params={
            "command": sys.executable,
            "args": [str(HERE / "research_server.py")],
        },
        cache_tools_list=True,
    ) as server:
        agent = Agent(
            name="MCP 研究助理",
            instructions=(
                "用 MCP 工具检索语料库并回答问题，要点须标注文档编号。"
            ),
            mcp_servers=[server],
            model=build_model(),
        )
        result = await Runner.run(agent, "护栏分为哪几类，分别在什么时候运行？")
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
