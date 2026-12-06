"""第 11 章：自写 MCP Server，把第 10 章的语料检索工具按 MCP 暴露。

工具与数据与第 10 章相同（corpus.json 六篇短文档），实现改为 MCP 协议：
工具 search_corpus / read_doc、资源 corpus://catalog、提示模板 brief。

运行：
  stdio 模式（默认）  python research_server.py
  HTTP 模式           python research_server.py --http   # 监听 127.0.0.1:8765/mcp
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer

_CORPUS = json.loads((Path(__file__).parent / "corpus.json").read_text(encoding="utf-8"))

server = MCPServer(
    "research-corpus",
    instructions="提供 AI Agent 技术语料的检索与全文读取，文档编号形如 D1。",
)


@server.tool()
def search_corpus(query: str) -> list[dict]:
    """按关键词检索语料库，返回命中文档的编号、标题与摘要。"""
    return [
        {"doc_id": d["doc_id"], "title": d["title"], "summary": d["body"][:60]}
        for d in _CORPUS
        if query in d["title"] or query in d["body"]
    ]


@server.tool()
def read_doc(doc_id: str) -> str:
    """按编号读取语料库文档全文；编号不存在时返回错误说明。"""
    for d in _CORPUS:
        if d["doc_id"] == doc_id:
            return d["body"]
    return f"错误：语料库中不存在编号 {doc_id} 的文档"


@server.resource("corpus://catalog")
def catalog() -> str:
    """返回语料库目录（编号与标题），不含正文。"""
    return "\n".join(f"{d['doc_id']} {d['title']}" for d in _CORPUS)


@server.resource("corpus://doc/{doc_id}")
def doc_resource(doc_id: str) -> str:
    """按编号返回单篇文档全文，编号由资源 URI 的参数给出。"""
    for d in _CORPUS:
        if d["doc_id"] == doc_id:
            return d["body"]
    return f"错误：语料库中不存在编号 {doc_id} 的文档"


@server.prompt()
def brief(topic: str) -> str:
    """生成一份检索简报的任务提示。"""
    return (
        f"就课题「{topic}」先用 search_corpus 检索，再用 read_doc 读取命中文档，"
        "最后给出要点清单并标注每条要点的文档编号。"
    )


if __name__ == "__main__":
    if "--http" in sys.argv:
        server.run(transport="streamable-http", host="127.0.0.1", port=8765)
    else:
        server.run(transport="stdio")
