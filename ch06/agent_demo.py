"""第 6 章：createAgent 最小形态。create_agent 组装模型、工具与
系统提示，invoke 一次完成多步工具循环（底层运行时为 LangGraph）。
运行：python agent_demo.py
"""
from langchain.agents import create_agent

from model import get_model, content_text
from tools import search_flights, convert_currency

SYSTEM = ("你是一个研究助理，使用工具完成任务。"
          "给出最终答复时引用工具返回的具体数据。")


def main():
    agent = create_agent(get_model(), tools=[search_flights,
                                               convert_currency],
                         system_prompt=SYSTEM)
    result = agent.invoke({"messages": [
        {"role": "user", "content":
         "查 2026-12-10 深圳到上海、上午十点前起飞的航班，"
         "并把票价换算成美元。"}]})
    for msg in result["messages"]:
        print(type(msg).__name__, str(msg.content)[:160].replace("\n", " "))
    final = content_text(result["messages"][-1].content)
    assert "CA1234" in final, "最终答复未引用 CA1234"
    print("AGENT PASS")


if __name__ == "__main__":
    main()
