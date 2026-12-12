"""第 6 章：记忆。checkpointer 按 thread_id 保存会话状态，
同一 thread 的第二轮调用能读到第一轮留下的事实；
换 thread 则互不可见。运行：python memory_demo.py
"""
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from model import get_model, content_text


def main():
    agent = create_agent(get_model(), tools=[],
                         system_prompt="你是一个研究助理，回答简洁。",
                         checkpointer=InMemorySaver())
    cfg_a = {"configurable": {"thread_id": "topic-a"}}
    agent.invoke({"messages": [
        {"role": "user", "content":
         "记住我的研究课题：低空经济政策，范围只看深圳与香港，"
         "截止时间 2026 年 6 月。只需确认。"}]}, config=cfg_a)
    r = agent.invoke({"messages": [
        {"role": "user", "content": "我的研究课题是什么？范围与截止时间？"}]},
        config=cfg_a)
    ans = content_text(r["messages"][-1].content)
    print("same thread:", ans[:300])
    assert "低空经济" in ans and "2026" in ans, "同 thread 未读到已存事实"

    cfg_b = {"configurable": {"thread_id": "topic-b"}}
    r2 = agent.invoke({"messages": [
        {"role": "user", "content": "我的研究课题是什么？"}]}, config=cfg_b)
    ans2 = content_text(r2["messages"][-1].content)
    print("other thread:", ans2[:200])
    assert "低空经济" not in ans2, "不同 thread 之间发生了串话"
    print("MEMORY PASS")


if __name__ == "__main__":
    main()
