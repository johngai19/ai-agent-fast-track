"""第 11 章 11.5 节：以 Streamable HTTP 传输连接远程方式部署的同一 Server。

先以 HTTP 模式启动 Server：python research_server.py --http
再运行本文件。Server 代码与 stdio 模式完全相同，变化只在传输。
"""
from __future__ import annotations

import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

URL = "http://127.0.0.1:8765/mcp"


async def main() -> None:
    async with streamable_http_client(URL) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("HTTP 模式发现工具：", [t.name for t in tools.tools])
            result = await session.call_tool("read_doc", {"doc_id": "D2"})
            print("read_doc(D2) 前 80 字：", result.content[0].text[:80])


if __name__ == "__main__":
    asyncio.run(main())
