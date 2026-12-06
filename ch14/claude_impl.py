"""第 14 章：智能研究助理的 Claude Agent SDK 实现（claude-agent-sdk 0.2.189）。

检索工具以进程内 MCP 服务的形式注册（create_sdk_mcp_server），
ClaudeSDKClient 在会话中调用该工具后成稿；成稿要求输出 JSON，
本文件解析后按全书统一判定项校验。连接配置来自环境变量
ANTHROPIC_BASE_URL / ANTHROPIC_AUTH_TOKEN / ANTHROPIC_MODEL。
"""
import json
import re
from pathlib import Path

import anyio
from claude_agent_sdk import (
    AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, ResultMessage,
    TextBlock, create_sdk_mcp_server, tool,
)

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "ch13"))
sys.path.insert(0, str(Path(__file__).parent))
from task import TASK_INPUT, check, load_corpus, search_corpus

HERE = Path(__file__).parent
CORPUS = load_corpus(HERE)
CALLS = {"n": 0}


@tool("search_corpus", "按关键词检索本地语料库，返回命中文档的编号、标题与正文。", {"query": str})
async def search_tool(args):
    CALLS["n"] += 1
    return {"content": [{"type": "text", "text": search_corpus(CORPUS, args.get("query") or "护栏")}]}


async def main():
    server = create_sdk_mcp_server(name="corpus", version="1.0.0", tools=[search_tool])
    options = ClaudeAgentOptions(
        mcp_servers={"corpus": server},
        allowed_tools=["mcp__corpus__search_corpus"],
        max_turns=6,
    )
    texts = []
    async with ClaudeSDKClient(options=options) as client:
        await client.query(
            TASK_INPUT + "先调用 search_corpus 工具检索，最后只输出一个 JSON 对象："
            "{\"topic\": \"主题\", \"points\": [\"要点1\", \"要点2\"], \"sources\": [\"文档编号\"]}，不要输出 JSON 以外的文字。")
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, TextBlock):
                        texts.append(block.text)
            if isinstance(msg, ResultMessage):
                assert not msg.is_error, msg
    joined = "\n".join(texts)
    match = re.search(r"\{.*\}", joined, re.S)
    assert match, f"未找到 JSON 产出：{joined[:300]}"
    briefing = json.loads(match.group(0))
    print(briefing)
    check(briefing, CORPUS, CALLS["n"])
    print("PASS claude_impl")


if __name__ == "__main__":
    anyio.run(main)
