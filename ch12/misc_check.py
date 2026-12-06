"""第 12 章 12.4 节：Google ADK 与 Microsoft Agent Framework 的最小构造。

两家在本章只做定位，代码只完成导入与 Agent 对象构造，不发起模型调用，
用于核对锁定版本的包名与入口类名。
"""
from __future__ import annotations

from google.adk.agents import Agent as AdkAgent

adk_agent = AdkAgent(
    name="research_assistant",
    model="gemini-2.5-flash",
    instruction="检索语料库回答问题。",
)
print("Google ADK Agent 构造完成：", adk_agent.name)

from agent_framework import Agent as MafAgent  # noqa: E402
from agent_framework.openai import OpenAIChatClient  # noqa: E402

maf_agent = MafAgent(
    client=OpenAIChatClient(
        model="deepseek/deepseek-chat-v3.1",
        base_url="https://openrouter.ai/api/v1",
        api_key="unused-for-construction",
    ),
    name="research_assistant",
    instructions="检索语料库回答问题。",
)
print("Microsoft Agent Framework Agent 构造完成：", maf_agent.name)
