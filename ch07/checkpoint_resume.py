"""第 7 章：检查点与跨进程恢复。

用法：
  python checkpoint_resume.py start   <db> <thread>  # 执行到 report 节点前暂停并退出（模拟进程中断）
  python checkpoint_resume.py resume  <db> <thread>  # 新进程凭同一 thread_id 从检查点续跑到结束
  python checkpoint_resume.py inspect <db> <thread>  # 只读打印已保存状态
"""
import sys
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph


class TaskState(TypedDict):
    topic: str
    notes: list
    report: str


def collect(state: TaskState):
    return {"notes": state["notes"] + [f"已收集 {state['topic']} 的资料条目 3 条"]}


def analyze(state: TaskState):
    return {"notes": state["notes"] + ["已完成交叉核对，结论 2 条"]}


def report(state: TaskState):
    return {"report": " | ".join(state["notes"])}


def build(checkpointer):
    g = StateGraph(TaskState)
    g.add_node("collect", collect)
    g.add_node("analyze", analyze)
    g.add_node("report", report)
    g.add_edge(START, "collect")
    g.add_edge("collect", "analyze")
    g.add_edge("analyze", "report")
    g.add_edge("report", END)
    return g.compile(checkpointer=checkpointer, interrupt_before=["report"])


def main():
    phase, db_path, thread = sys.argv[1], sys.argv[2], sys.argv[3]
    config = {"configurable": {"thread_id": thread}}
    with SqliteSaver.from_conn_string(db_path) as saver:
        app = build(saver)
        if phase == "start":
            out = app.invoke({"topic": "langgraph", "notes": [], "report": ""}, config)
            snap = app.get_state(config)
            print("paused_at:", snap.next, "notes:", out["notes"])
            assert snap.next == ("report",), snap.next
            print("PASS phase=start (checkpoint saved, process exits now)")
        elif phase == "resume":
            snap = app.get_state(config)
            print("resumed_from:", snap.next, "notes_in_state:", snap.values["notes"])
            out = app.invoke(None, config)
            print("report:", out["report"])
            assert "交叉核对" in out["report"]
            print("PASS phase=resume (finished from checkpoint in a new process)")
        elif phase == "inspect":
            snap = app.get_state(config)
            print("next:", snap.next, "values:", snap.values)
        else:
            raise SystemExit(f"unknown phase {phase}")


if __name__ == "__main__":
    main()
