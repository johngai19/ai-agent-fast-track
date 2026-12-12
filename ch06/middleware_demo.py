"""第 6 章：中间件。演示三件：
1. 自定义 wrap_tool_call 中间件记录每次工具调用；
2. ToolRetryMiddleware 对瞬时失败的工具自动重试；
3. ModelCallLimitMiddleware 给单次运行的模型调用次数设上限。
运行：python middleware_demo.py
"""
from langchain.agents import create_agent
from langchain.agents.middleware import (
    ModelCallLimitMiddleware, ToolRetryMiddleware, wrap_tool_call)
from langchain_core.tools import tool

from model import get_model, content_text
from tools import search_flights

CALLS = {"flaky_rate": 0, "tool_log": []}


@tool
def flaky_rate(target: str) -> dict:
    """查询人民币对目标货币的汇率。第一次调用会瞬时失败。"""
    CALLS["flaky_rate"] += 1
    if CALLS["flaky_rate"] == 1:
        raise ConnectionError("upstream temporarily unavailable")
    return {"target": target, "rate": 0.14}


@wrap_tool_call
def log_tool_call(request, handler):
    """记录工具名与执行结果，异常原样上抛给重试中间件。"""
    CALLS["tool_log"].append(request.tool_call["name"])
    return handler(request)


def main():
    agent = create_agent(
        get_model(),
        tools=[search_flights, flaky_rate],
        system_prompt="你是一个研究助理，使用工具完成任务并引用具体数据。",
        middleware=[
            log_tool_call,
            ToolRetryMiddleware(max_retries=2),
            ModelCallLimitMiddleware(run_limit=8, exit_behavior="end"),
        ],
    )
    result = agent.invoke({"messages": [
        {"role": "user", "content":
         "查 2026-12-10 深圳到上海、上午十点前起飞的航班，"
         "再用 flaky_rate 查美元汇率，把票价换算成美元。"}]})
    final = content_text(result["messages"][-1].content)
    print("tool calls seen:", CALLS["tool_log"])
    print("flaky_rate executions:", CALLS["flaky_rate"])
    print("final:", final[:300])
    assert CALLS["flaky_rate"] == 2, "瞬时失败后中间件未重试"
    assert "search_flights" in CALLS["tool_log"]
    assert "CA1234" in final
    print("MIDDLEWARE PASS")


if __name__ == "__main__":
    main()
