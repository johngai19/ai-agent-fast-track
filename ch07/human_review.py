"""第 7 章：interrupt() 人审介入。

draft 节点生成草稿，review 节点调用 interrupt() 暂停，等待人工决定：
  resume="approve" -> publish 节点发布
  resume="revise:<意见>" -> draft 按意见重写后再次送审（第二次自动通过计数演示）
同一进程内用 MemorySaver 演示；跨进程人审把 checkpointer 换成 SqliteSaver 即可，
恢复方式相同（见 checkpoint_resume.py）。
"""
from typing import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class ReviewState(TypedDict):
    topic: str
    draft_text: str
    feedback: str
    revisions: int
    published: str


def draft(state: ReviewState):
    text = f"{state['topic']} 简报草稿 v{state['revisions'] + 1}"
    if state.get("feedback"):
        text += f"（已按意见修改：{state['feedback']}）"
    return {"draft_text": text, "revisions": state["revisions"] + 1}


def review(state: ReviewState):
    decision = interrupt({"action": "review", "draft": state["draft_text"]})
    if isinstance(decision, str) and decision.startswith("revise:"):
        return {"feedback": decision.split(":", 1)[1]}
    return {"feedback": ""}


def route(state: ReviewState):
    return "draft" if state.get("feedback") else "publish"


def publish(state: ReviewState):
    return {"published": state["draft_text"]}


def build():
    g = StateGraph(ReviewState)
    g.add_node("draft", draft)
    g.add_node("review", review)
    g.add_node("publish", publish)
    g.add_edge(START, "draft")
    g.add_edge("draft", "review")
    g.add_conditional_edges("review", route, {"draft": "draft", "publish": "publish"})
    g.add_edge("publish", END)
    return g.compile(checkpointer=MemorySaver())


def main():
    app = build()
    config = {"configurable": {"thread_id": "hr-1"}}
    init = {"topic": "langgraph", "draft_text": "", "feedback": "", "revisions": 0, "published": ""}
    out = app.invoke(init, config)
    print("interrupt payload:", out["__interrupt__"][0].value)
    assert out["__interrupt__"], "首次运行应停在 interrupt"

    out = app.invoke(Command(resume="revise:补上检查点一节"), config)
    print("second interrupt:", out["__interrupt__"][0].value)
    assert "已按意见修改" in out["__interrupt__"][0].value["draft"]

    out = app.invoke(Command(resume="approve"), config)
    print("published:", out["published"])
    assert out["published"].startswith("langgraph 简报草稿 v2")
    print("PASS human_review")


if __name__ == "__main__":
    main()
