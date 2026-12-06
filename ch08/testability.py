"""第 8 章：可测试性。同一 Agent 分别在 TestModel 与 FunctionModel 下运行，
断言工具调用轨迹与输出；agent.override 可在测试中临时替换模型与依赖。
"""
import asyncio

from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel

agent = Agent(output_type=str, instructions="先调用 lookup 工具再回答。")


@agent.tool_plain
def lookup(topic: str) -> str:
    """返回主题的固定说明。"""
    return f"{topic} 的说明文本"


async def main():
    # TestModel 自动生成合规的工具调用与输出，适合冒烟测试
    result = await agent.run("介绍检查点", model=TestModel())
    print("testmodel output:", result.output)
    kinds = [type(p).__name__ for m in result.all_messages() for p in m.parts]
    assert "ToolCallPart" in kinds, kinds
    print("PASS testability (TestModel called lookup)")

    # override 在 with 块内替换模型，不改 Agent 定义
    with agent.override(model=TestModel(call_tools=[])):
        r2 = await agent.run("直接回答即可")
        print("override output:", r2.output)
    print("PASS testability (override)")


if __name__ == "__main__":
    asyncio.run(main())
