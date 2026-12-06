"""第 9 章：子代理与会话恢复。

第一段会话中定义一个 reviewer 子代理（AgentDefinition），主代理把一段文字
交给它审读；记录 ResultMessage 的 session_id。
第二段以 resume=<session_id> 恢复同一会话，追问上一段的结论，验证上下文延续。
"""
import os

import anyio
from claude_agent_sdk import (
    AgentDefinition, AssistantMessage, ClaudeAgentOptions, ClaudeSDKClient,
    ResultMessage, TextBlock,
)


async def ask(client, prompt):
    await client.query(prompt)
    texts, session = [], None
    async for msg in client.receive_response():
        if isinstance(msg, AssistantMessage):
            for block in msg.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    texts.append(block.text)
        if isinstance(msg, ResultMessage):
            assert not msg.is_error, msg
            session = msg.session_id
    return "\n".join(texts), session


async def main():
    agents = {
        "reviewer": AgentDefinition(
            description="审读一小段技术文字，指出其中一处最关键的问题",
            prompt="你是审读子代理。只输出一条最关键的问题，不要展开解释。",
            tools=[],
            model="inherit",
        )
    }
    options = ClaudeAgentOptions(agents=agents, allowed_tools=["Agent"], max_turns=6)
    async with ClaudeSDKClient(options=options) as client:
        text, session_id = await ask(
            client,
            "请调用 reviewer 子代理审读这句话：「检查点只在任务全部结束后保存一次，"
            "中途崩溃可以从最近的检查点恢复。」把子代理指出的问题原样转述给我。")
        print("first answer:", text[:300])
        print("session:", session_id)
    assert session_id

    options2 = ClaudeAgentOptions(resume=session_id, max_turns=3)
    async with ClaudeSDKClient(options=options2) as client:
        text2, _ = await ask(client, "刚才子代理指出的关键问题是什么？用一句话复述。")
        print("resumed answer:", text2[:300])
    assert text2.strip()
    print("PASS subagent_session")


if __name__ == "__main__":
    anyio.run(main)
