"""第 9 章：最小查询与消息结构。

经 ClaudeSDKClient 流式接收消息，按消息类型统计，打印最终 ResultMessage 的
会话号、轮次与用量字段。连接配置（端点、钥、模型）全部来自环境变量，
见 run_env 说明：ANTHROPIC_BASE_URL / ANTHROPIC_AUTH_TOKEN / ANTHROPIC_MODEL。
"""
import anyio
from claude_agent_sdk import (
    AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient, ResultMessage,
    SystemMessage, TextBlock, UserMessage,
)


async def main():
    options = ClaudeAgentOptions(max_turns=3)
    counts = {}
    async with ClaudeSDKClient(options=options) as client:
        await client.query("用一句话说明什么是检查点（checkpoint），不要调用任何工具。")
        async for msg in client.receive_response():
            counts[type(msg).__name__] = counts.get(type(msg).__name__, 0) + 1
            if isinstance(msg, AssistantMessage):
                for block in msg.content:
                    if isinstance(block, TextBlock):
                        print("assistant:", block.text[:200])
            if isinstance(msg, ResultMessage):
                print("session:", msg.session_id, "turns:", msg.num_turns,
                      "subtype:", msg.subtype, "is_error:", msg.is_error)
                assert not msg.is_error
    print("message counts:", counts)
    assert counts.get("ResultMessage") == 1
    print("PASS basic_query")


if __name__ == "__main__":
    anyio.run(main)
