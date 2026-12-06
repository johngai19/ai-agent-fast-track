"""第 11 章 11.2 节：不用框架，用 MCP 客户端库直接完成发现与调用。

流程对应协议的四个动作：连接、初始化、列出工具、调用工具。
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).parent


async def main() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(HERE / "research_server.py")],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("发现工具：", [t.name for t in tools.tools])
            for t in tools.tools:
                print(" -", t.name, "| 参数：", list(t.input_schema.get("properties", {})))
            result = await session.call_tool("search_corpus", {"query": "护栏"})
            print("调用 search_corpus 结果：", result.content[0].text)
            resources = await session.list_resources()
            print("发现资源：", [str(r.uri) for r in resources.resources])
            templates = await session.list_resource_templates()
            print("发现资源模板：", [t.uri_template for t in templates.resource_templates])
            doc = await session.read_resource("corpus://doc/D3")
            print("读取 corpus://doc/D3 前 40 字：", doc.contents[0].text[:40])
            prompts = await session.list_prompts()
            print("发现提示：", [p.name for p in prompts.prompts])


if __name__ == "__main__":
    asyncio.run(main())
