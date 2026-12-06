"""第 9 章：内置工具、自定义 MCP 工具与权限回调。

- 允许 Read / Write 在临时工作目录内操作文件；
- 通过 create_sdk_mcp_server 注册一个进程内 MCP 工具 word_count；
- can_use_tool 回调对 Bash 一律拒绝，演示权限决定发生在执行之前。
工作目录由环境变量 CH09_WORKDIR 指定（默认 /tmp/ch09-work）。
"""
import os
from pathlib import Path

import anyio
from claude_agent_sdk import (
    AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, PermissionResultAllow,
    PermissionResultDeny, ResultMessage, TextBlock, ToolUseBlock,
    create_sdk_mcp_server, tool,
)


@tool("word_count", "统计一段文本的字符数", {"text": str})
async def word_count(args):
    return {"content": [{"type": "text", "text": str(len(args["text"]))}]}


async def can_use_tool(tool_name, input_data, context):
    if tool_name == "Bash":
        return PermissionResultDeny(message="本示例禁用 Bash")
    return PermissionResultAllow(updated_input=input_data)


async def main():
    workdir = Path(os.environ.get("CH09_WORKDIR", "/tmp/ch09-work"))
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "note.txt").write_text("checkpoint saves state after each node", encoding="utf-8")
    server = create_sdk_mcp_server(name="texttools", version="1.0.0", tools=[word_count])
    options = ClaudeAgentOptions(
        cwd=str(workdir),
        allowed_tools=["Read", "mcp__texttools__word_count"],
        mcp_servers={"texttools": server},
        can_use_tool=can_use_tool,
        max_turns=12,
    )
    seen_tools = []
    async with ClaudeSDKClient(options=options) as client:
        await client.query(
            "读取 note.txt 的内容，然后用 word_count 工具统计它的字符数，最后用一句话报告字符数。")
        async for msg in client.receive_response():
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, ToolUseBlock):
                        seen_tools.append(block.name)
                    if isinstance(block, TextBlock) and block.text.strip():
                        print("assistant:", block.text[:300])
            if isinstance(msg, ResultMessage):
                print("result subtype:", msg.subtype, "turns:", msg.num_turns)
    print("tools used:", seen_tools)
    assert "Read" in seen_tools and "mcp__texttools__word_count" in seen_tools, seen_tools
    print("PASS tools_permissions")


if __name__ == "__main__":
    anyio.run(main)
